## SEO Blog Skills

> Sparki SEO Blogger 是一个把 YouTube Shorts / TikTok / Instagram Reels 视频自动转成 SEO 博客文章，并发布到 Contentful CMS 的端到端 Agent。本文档面向在新设备上部署并运行这个 Agent 的开发者。

### Pre-flight: 鉴权 & 依赖（必做，否则全部 skill 跑不通）

#### 鉴权

| 凭证 | 用在哪里 | 怎么拿 | 是否必须 |
|------|----------|--------|----------|
| GCP 服务账号凭证 | video-downloader 步骤上传到 GCS；analyze-video 调 Gemini Vertex AI | 公司 GCP 项目 `sparki-op`，由公司内部提供 service account JSON 文件 | 必须 |
| Contentful Access Token | publish-contentful 步骤创建/更新 Entry | Contentful Space `gyre98gugxnb` → Settings → API keys → Content management tokens | 必须 |
| 代理（如果在内网/受限环境） | 所有 LLM / GCP / Contentful 出口流量 | 公司代理 `http://127.0.0.1:7897`（按需调整） | 视环境 |

GCP 凭证导出（在跑 skill 的终端里）：

```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
export GCP_PROJECT="sparki-op"
export GCP_LOCATION="global"
```

Contentful Token 导出：

```bash
export CONTENTFUL_ACCESS_TOKEN="CFPAT-..."
```

Contentful Space 配置（默认值，必要时改）：

```bash
export CONTENTFUL_SPACE_ID="gyre98gugxnb"
export CONTENTFUL_ENV="master"
export CONTENTFUL_TOKEN="$CONTENTFUL_ACCESS_TOKEN"  # 兼容 09 项目的别名
```

代理设置（受限网络环境必须）：

```bash
export HTTPS_PROXY="http://127.0.0.1:7897"
export HTTP_PROXY="http://127.0.0.1:7897"
```

#### 依赖安装

```bash
# 1. Python >= 3.10
python --version  # 应 >= 3.10

# 2. 系统工具
# ffmpeg（write-article 步骤抽帧用）
# yt-dlp（video-downloader 用，pip 装也行）

# macOS
brew install ffmpeg yt-dlp

# Ubuntu/Debian
sudo apt-get install -y ffmpeg && pip install -U yt-dlp

# Windows (scoop)
scoop install ffmpeg yt-dlp

# 3. Python 包
pip install -U yt-dlp google-cloud-storage google-genai google-cloud-aiplatform \
  flask waitress pillow
```

#### 验证 Pre-flight

```bash
# GCP 凭证
gcloud auth activate-service-account --key-file=$GOOGLE_APPLICATION_CREDENTIALS

# Gemini Vertex AI 可达
python -c "
import os
from google import genai
c = genai.Client(vertexai=True, project='sparki-op', location='global')
print(c.models.generate_content(model='gemini-3-flash-preview', contents=['ping']).text)
"

# Contentful 可达
curl -H "Authorization: Bearer $CONTENTFUL_ACCESS_TOKEN" \
  "https://api.contentful.com/spaces/$CONTENTFUL_SPACE_ID/environments/$CONTENTFUL_ENV"
```

### 整体 Pipeline 流程

8 个 skill 按以下顺序执行，前一步的输出是后一步的输入：

```
┌──────────────────────────────────────────────────────────────────────┐
│  User submits a video URL                                            │
└──────────────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│ 1. video-downloader             │  外部依赖: yt-dlp, GCS
│  下载视频 + 上传 GCS             │  输入: video_url, task_id
│  产物: local mp4, gs:// path     │  产物: {task_id}_result.json
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│ 2. scrape-metadata              │  外部依赖: yt-dlp
│  抓 title/creator/stats          │  输入: video_url, task_id
│  产物: {task_id}_meta.json       │  产物: metadata dict
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│ 3. analyze-video                │  外部依赖: Gemini Vertex AI, GCS
│  Gemini 多模态分析               │  输入: gcs_path, duration, handle
│  产物: {task_id}_analysis.json   │  产物: frame_timestamps, content
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│ 4. write-article                │  外部依赖: ffmpeg, Gemini
│  抽帧 + 写 SEO 文章              │  输入: metadata+analysis paths
│  产物: {task_id}_article.md      │  产物: markdown + frames/cover
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│ 5. qc-checker                   │  外部依赖: Gemini
│  5 维质量检查                     │  输入: article.md
│  产物: {task_id}_qc.json         │  产物: passed/score + issues
└─────────────────────────────────┘
        │
        ▼
   qc.passed?
        │  no
        ▼
┌─────────────────────────────────┐
│ 6. rewrite-article              │  外部依赖: Gemini
│  基于 QC issues 改写             │  输入: article.md + qc.json
│  产物: 更新 article.md            │  循环: 最多 2 次
└─────────────────────────────────┘
        │
        │  yes (或 rewrite 结束)
        ▼
┌─────────────────────────────────┐
│ 7. publish-contentful           │  外部依赖: Contentful API
│  上传图片 + 创建 Entry           │  输入: article.md
│  产物: Contentful entry_id        │  产物: draft URL
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│ 8. pipeline-orchestrator        │  上层：编排 1-7 + SSE/UI
│  (可选，独立 skill)              │  输入: video_url
│  产物: 完整 pipeline + 进度流     │  依赖: 1-7 全部
└─────────────────────────────────┘
```

### Skill 详细说明

> 每个 skill 都自包含在 `skills/sparki-seo-blogger-skill-<name>/` 下，可以独立调用。
> 依赖 指外部 依赖（API/CLI），不包括其他 skill。

#### video-downloader

- 能力: yt-dlp 下载视频到本地 + 上传到 GCS
- 目录: `skills/sparki-seo-blogger-skill-video-downloader/`
- 触发时机: 用户提交视频 URL 时第一步
- CLI 入口: `scripts/video_downloader.py`
- 外部依赖: yt-dlp, google-cloud-storage, GCS bucket `sparki-op-test`
- GCP 权限: `storage.objects.create` on `sparki-op-test` bucket

Input:

```python
class VideoDownloaderInput(TypedDict):
    video_url: str          # YouTube / TikTok / Instagram URL
    project_name: str       # 数据命名空间（如 "my_blog"）
    output_base_dir: str    # 默认 "data"
    task_id: str            # UUID 短串
```

Output:

```python
class VideoDownloaderOutput(TypedDict):
    success: bool
    local_video_path: str   # data/Sparki_SEO_Blog_Agent_V2/{project}/raw/{task_id}.mp4
    gcs_video_path: str     # gs://sparki-op-test/.../{task_id}.mp4
    error: str | None
```

CLI 调用:

```bash
python scripts/video_downloader.py \
  --video-url "https://youtube.com/shorts/XXXX" \
  --task-id "abc123" \
  --project-name "my_blog"
```

结果文件：`data/Sparki_SEO_Blog_Agent_V2/{project}/download_result/{task_id}_result.json`

#### scrape-metadata

- 能力: yt-dlp 抓 title/author/views/likes/followers
- 目录: `skills/sparki-seo-blogger-skill-scrape-metadata/`
- 触发时机: video-downloader 完成后
- CLI 入口: `scripts/metadata_scraper.py`
- 外部依赖: yt-dlp（无 GCS/AI）

Input:

```python
class MetadataScraperInput(TypedDict):
    video_url: str
    project_name: str
    output_base_dir: str
    task_id: str
```

Output:

```python
class MetadataScraperOutput(TypedDict):
    success: bool
    platform: str          # "youtube" | "tiktok" | "instagram"
    video_id: str
    author_name: str       # e.g. "Katie Feeney"
    author_handle: str     # e.g. "@KatieFeeney"
    followers: int         # 0 if unknown
    views: int
    likes: int
    comments: int
    error: str | None
```

CLI 调用:

```bash
python scripts/metadata_scraper.py \
  --video-url "https://youtube.com/shorts/XXXX" \
  --task-id "abc123" \
  --project-name "my_blog"
```

结果文件：`data/Sparki_SEO_Blog_Agent_V2/{project}/metadata_result/{task_id}_meta.json`

#### analyze-video

- 能力: Gemini Vertex AI 多模态分析，提取 frame timestamps + 内容洞察
- 目录: `skills/sparki-seo-blogger-skill-analyze-video/`
- 触发时机: scrape-metadata 完成后
- CLI 入口: `scripts/video_analyzer.py`
- 外部依赖: Gemini Vertex AI (`gemini-3-flash-preview`), GCS access
- GCP 权限: Vertex AI User

Input:

```python
class VideoAnalyzerInput(TypedDict):
    video_gcs_path: str    # gs://... 给 Gemini 用
    video_local_path: str  # 本地路径（备用）
    platform: str          # "youtube" | "tiktok" | "instagram"
    creator_handle: str    # "@xxx"
    duration: float        # 视频秒数
    project_name: str
    output_base_dir: str
    task_id: str
```

Output:

```python
class VideoAnalyzerOutput(TypedDict):
    success: bool
    analysis: dict         # hook/story/emotion/technical details
    frame_timestamps: list[float]        # 推荐 frame 的时间戳
    cover_image_timestamps: list[float]  # 封面图时间戳
    error: str | None
```

CLI 调用:

```bash
python scripts/video_analyzer.py \
  --video-gcs-path "gs://sparki-op-test/.../abc123.mp4" \
  --video-local-path "data/.../raw/abc123.mp4" \
  --platform youtube \
  --creator-handle "@KatieFeeney" \
  --duration 14 \
  --task-id "abc123" \
  --project-name "my_blog"
```

结果文件：`data/Sparki_SEO_Blog_Agent_V2/{project}/analysis_result/{task_id}_analysis.json`

#### write-article

- 能力: ffmpeg 抽帧（main + triplet + cover） + Gemini 写 SEO 文章
- 目录: `skills/sparki-seo-blogger-skill-write-article/`
- 触发时机: analyze-video 完成后
- CLI 入口: `scripts/frame_extractor.py`（抽帧） + `src/agents/nodes/article_writer.py`（写文章）
- 外部依赖: ffmpeg, Gemini Vertex AI

Input:

```python
class ArticleWriterInput(TypedDict):
    metadata_json_path: str
    analysis_json_path: str
    frame_timestamps: list[float]
    cover_image_timestamps: list[float]
    seo_keywords: list[str]
    project_name: str
    output_base_dir: str
    task_id: str
```

Output:

```python
class ArticleWriterOutput(TypedDict):
    success: bool
    article_markdown: str
    word_count: int
    frame_paths: list[str]
    error: str | None
```

两步 CLI 调用:

```bash
# Step 1: 抽帧 + cover
python scripts/frame_extractor.py \
  --video-local-path "data/.../raw/abc123.mp4" \
  --task-id "abc123" \
  --project-name "my_blog" \
  --frame-timestamps '[0.5, 3.5, 7.5, 10.0, 13.0]' \
  --cover-timestamps '[0.5, 3.5, 7.5, 10.0]'

# Step 2: 写文章（Python import）
python -c "
from src.agents.nodes.article_writer import write_article, ArticleWriterInput
write_article(ArticleWriterInput(
    metadata_json_path='data/.../metadata_result/abc123_meta.json',
    analysis_json_path='data/.../analysis_result/abc123_analysis.json',
    frame_timestamps=[0.5, 3.5, 7.5, 10.0, 13.0],
    cover_image_timestamps=[0.5, 3.5, 7.5, 10.0],
    seo_keywords=[],
    project_name='my_blog',
    output_base_dir='data',
    task_id='abc123',
))
"
```

结果文件:
- `data/.../articles/{task_id}_article.md`（markdown）
- `data/.../articles/{task_id}_article.json`（result metadata）
- `data/.../frames/{task_id}/*.jpg`（frames + cover）

#### qc-checker

- 能力: Gemini 5 维质量检查（factuality/SEO/fluency/structure/non-generic）
- 目录: `skills/sparki-seo-blogger-skill-qc-checker/`
- 触发时机: write-article 完成后
- CLI 入口: `scripts/qc_checker.py`
- 外部依赖: Gemini Vertex AI

Input:

```python
class QCCheckerInput(TypedDict):
    article_markdown: str   # markdown 文本或 .md 路径
    metadata_json_path: str
    analysis_json_path: str
    project_name: str
    task_id: str
```

Output:

```python
class QCCheckerOutput(TypedDict):
    success: bool
    qc_result: dict         # passed, overall_score, issues[], dimensions[]
    error: str | None
```

CLI 调用:

```bash
python scripts/qc_checker.py \
  --article-markdown "data/.../articles/abc123_article.md" \
  --metadata-json-path "data/.../metadata_result/abc123_meta.json" \
  --analysis-json-path "data/.../analysis_result/abc123_analysis.json" \
  --task-id "abc123" \
  --project-name "my_blog"
```

结果文件：`data/.../qc/{task_id}_qc.json`（含 `passed: bool`, `overall_score: float`）

#### rewrite-article

- 能力: 基于 QC issues 改写文章（factuality/SEO/fluency）
- 目录: `skills/sparki-seo-blogger-skill-rewrite-article/`
- 触发时机: qc-checker 返回 `passed=False` 时
- CLI 入口: `scripts/article_rewriter.py`
- 外部依赖: Gemini Vertex AI

Input:

```python
class ArticleRewriterInput(TypedDict):
    article_markdown: str
    qc_result: dict         # QC 输出（含 issues）
    project_name: str
    task_id: str
```

Output:

```python
class ArticleRewriterOutput(TypedDict):
    success: bool
    revised_article: str
    revisions_applied: list[str]  # 每个 issue 的修改说明
    error: str | None
```

CLI 调用:

```bash
python scripts/article_rewriter.py \
  --article-markdown "data/.../articles/abc123_article.md" \
  --qc-result-json "data/.../qc/abc123_qc.json" \
  --task-id "abc123" \
  --project-name "my_blog"
```

结果：覆盖 `data/.../articles/{task_id}_article.md`（同一文件）

#### publish-contentful

- 能力: 上传所有图片到 Contentful + 创建 Blog Post Entry（含 cover image link）
- 目录: `skills/sparki-seo-blogger-skill-publish-contentful/`
- 触发时机: qc-checker 通过后
- CLI 入口: `scripts/contentful_publisher.py`
- 外部依赖: Contentful Management API, `CONTENTFUL_ACCESS_TOKEN`

Input:

```python
class ContentfulPublisherInput(TypedDict):
    article_markdown_path: str   # .md 路径
    metadata: dict               # 可选，metadata dict
    project_name: str
    task_id: str
```

Output:

```python
class ContentfulPublisherOutput(TypedDict):
    success: bool
    entry_id: str                # Contentful Entry sys.id
    cms_draft_url: str           # https://app.contentful.com/...
    error: str | None
```

CLI 调用:

```bash
python scripts/contentful_publisher.py \
  --article-markdown "data/.../articles/abc123_article.md" \
  --metadata-json "data/.../metadata_result/abc123_meta.json" \
  --task-id "abc123" \
  --project-name "my_blog" \
  --contentful-space-id "$CONTENTFUL_SPACE_ID" \
  --contentful-token "$CONTENTFUL_ACCESS_TOKEN" \
  --contentful-env "master"
```

注：本 skill 也可以调用 `E:\2027_GET_A_JOB\Get_An_AI_Job\视界Sparki\09_ContentfulAuto\contentful_publish.py`（已自带 cover image link 支持）。

#### pipeline-orchestrator

- 能力: 编排 1-7 全流程 + SSE 实时进度 + 状态持久化
- 目录: `skills/sparki-seo-blogger-skill-pipeline-orchestrator/`
- 触发时机: 整条 pipeline 启动时
- CLI 入口: `scripts/pipeline_runner.py`
- 外部依赖: 1-7 全部

Input:

```python
class PipelineInput(TypedDict):
    video_url: str
    project_name: str
    seo_keywords: list[str]
```

Output:

```python
class PipelineOutput(TypedDict):
    task_id: str
    status: str             # "pending" | "running" | "done" | "failed"
    final_article_path: str
    cms_entry_id: str | None
    error: str | None
```

CLI 调用:

```bash
python scripts/pipeline_runner.py \
  --video-url "https://youtube.com/shorts/XXXX" \
  --project-name "my_blog" \
  --seo-keywords '["viral video", "content creation"]'
```

### 在 Claude Code 中安装 Skills

#### 用户级安装（所有项目可用）

```bash
# 把整个 skills/ 目录复制到 Claude Code 的 user skills 目录
# Windows
cp -r skills/* %USERPROFILE%/.claude/skills/

# macOS / Linux
cp -r skills/* ~/.claude/skills/
```

#### 项目级安装（仅当前项目）

```bash
# 软链接或复制到项目的 .claude/skills/
mkdir -p .claude/skills
cp -r skills/* .claude/skills/
```

#### 验证安装

新开 Claude Code 会话，问：

```
What skills are available?
```

应看到 8 个 `sparki-seo-blogger-skill-*` 出现在列表中。

#### Codex 安装

Codex 用 `~/.codex/skills/`（或项目级 `.codex/skills/`），结构相同：

```bash
mkdir -p ~/.codex/skills
cp -r skills/* ~/.codex/skills/
```

### 启动整个 Pipeline 的最简指令

#### 一次性跑完 7 步（手动）

在 Claude Code 会话中输入：

```
跑完整 pipeline，URL 是 https://youtube.com/shorts/XXXX

按以下顺序调用 skills：
1. sparki-seo-blogger-skill-video-downloader
2. sparki-seo-blogger-skill-scrape-metadata
3. sparki-seo-blogger-skill-analyze-video
4. sparki-seo-blogger-skill-write-article
5. sparki-seo-blogger-skill-qc-checker
6. 如果 qc.passed = false，跑 sparki-seo-blogger-skill-rewrite-article 然后再 qc-checker，最多 2 轮
7. qc 通过后跑 sparki-seo-blogger-skill-publish-contentful

project_name = "my_blog"
所有 CLI 调用都需要先 export：
  GOOGLE_APPLICATION_CREDENTIALS, CONTENTFUL_ACCESS_TOKEN, CONTENTFUL_SPACE_ID, HTTPS_PROXY

完成后给我 entry_id 和 cms_draft_url。
```

#### 用 orchestrator 一次跑完

```
跑 pipeline-orchestrator skill，URL 是 https://youtube.com/shorts/XXXX
project_name = "my_blog"
SSE 流式给我进度。
```

#### 通过对话 API 跑（用 Sparki V3 API server）

```bash
# 启动 server
$env:HTTPS_PROXY="http://127.0.0.1:7897"
$env:HTTP_PROXY="http://127.0.0.1:7897"
$env:GOOGLE_APPLICATION_CREDENTIALS="..."
$env:CONTENTFUL_ACCESS_TOKEN="..."
python -m src.agents.master.api_server
```

然后在 http://localhost:5555/ 聊天框输入：

```
帮我处理这个视频 https://youtube.com/shorts/XXXX
```

### Skill 之间的数据传递约定

每个 skill 写一个 JSON 结果文件到固定路径，下一个 skill 读这个文件：

```
project_name = "my_blog"
task_id = "abc123"

data/Sparki_SEO_Blog_Agent_V2/my_blog/
├── download_result/abc123_result.json     # 2. scrape-metadata 读
├── metadata_result/abc123_meta.json        # 3. analyze-video + 4. write-article 读
├── analysis_result/abc123_analysis.json    # 4. write-article 读
├── articles/abc123_article.md              # 5. qc-checker + 7. publish 读
├── articles/abc123_article.json
├── frames/abc123/                          # 7. publish 读 cover + triplets
│   ├── cover_abc123.jpg
│   ├── frame_*.jpg
│   └── triplet_*.jpg
├── qc/abc123_qc.json                       # 6. rewrite 读
└── (rewrite 覆盖 article.md)
```

### 已知问题 & 修复

详见 `docs/multi_claude_code_dev_guide.md` Blocker 表。汇总：

| 状态 | 问题 | 临时解决 |
|------|------|----------|
| open | ReactiveController 无 `get_status()`，SSE 进度流崩溃 | 手动串行调 skill（不依赖 orchestrator） |
| open | 09_ContentfulAuto parser 不支持 YAML list（`seoKeywords: [a, b]`） | 手动改 frontmatter 为 inline |
| resolved | chat_service 用了 Anthropic LLMClient | 已切到 Gemini |
| resolved | qc-checker prompt 路径 bug | 在 `scripts/assets/prompts/` 旁放副本 |
| resolved | frame_extractor cover unpack bug | 已修 |
| resolved | Contentful coverImage 没上传 | 已加 `coverImage` Link field |
