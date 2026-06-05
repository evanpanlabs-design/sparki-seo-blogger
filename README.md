# Sparki SEO Blogger

> An end-to-end AI agent that turns short-form videos (YouTube Shorts, TikTok, Instagram Reels) into SEO blog articles, and publishes them to Contentful CMS — built as 8 self-contained Claude Code skills.

## What it does

```
video URL  →  download  →  scrape metadata  →  Gemini analysis
                                                      ↓
                                          write article (Gemini + ffmpeg)
                                                      ↓
                                          QC check (5-dim)
                                                      ↓
                                       pass?  →  publish to Contentful
                                          ↑
                                       rewrite loop (max 2)
```

## Quick Start

### 1. Pre-flight: auth & dependencies

Required:

- **GCP service account** (project `sparki-op`, used for GCS + Gemini Vertex AI)
- **Contentful access token** (space `gyre98gugxnb`)
- **ffmpeg** + **yt-dlp** (system CLI tools)
- **Python 3.10+**

```bash
# System tools
brew install ffmpeg yt-dlp          # macOS
# sudo apt-get install -y ffmpeg && pip install -U yt-dlp   # Ubuntu
# scoop install ffmpeg yt-dlp      # Windows

# Python deps
pip install -r requirements.txt

# Export credentials (in your shell)
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/service-account.json"
export CONTENTFUL_ACCESS_TOKEN="CFPAT-..."
export CONTENTFUL_SPACE_ID="gyre98gugxnb"
export CONTENTFUL_ENV="master"

# If you're behind a proxy (optional)
export HTTPS_PROXY="http://127.0.0.1:7897"
export HTTP_PROXY="http://127.0.0.1:7897"
```

Verify:

```bash
python -c "
from google import genai
c = genai.Client(vertexai=True, project='sparki-op', location='global')
print(c.models.generate_content(model='gemini-3-flash-preview', contents=['ping']).text)
"
```

### 2. Run a full pipeline (manual, step-by-step)

```bash
PROJECT="my_blog"
TASK_ID="abc123"
URL="https://youtube.com/shorts/XXXX"

# 1. Download
python skills/sparki-seo-blogger-skill-video-downloader/scripts/video_downloader.py \
  --video-url "$URL" --task-id "$TASK_ID" --project-name "$PROJECT"

# 2. Scrape metadata
python skills/sparki-seo-blogger-skill-scrape-metadata/scripts/metadata_scraper.py \
  --video-url "$URL" --task-id "$TASK_ID" --project-name "$PROJECT"

# 3. Analyze (Gemini multimodal)
python skills/sparki-seo-blogger-skill-analyze-video/scripts/video_analyzer.py \
  --video-gcs-path "gs://sparki-op-test/.../${TASK_ID}.mp4" \
  --video-local-path "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/raw/${TASK_ID}.mp4" \
  --platform youtube --creator-handle "@handle" --duration 30 \
  --task-id "$TASK_ID" --project-name "$PROJECT"

# 4. Write article (frames + Gemini)
python skills/sparki-seo-blogger-skill-write-article/scripts/frame_extractor.py \
  --video-local-path "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/raw/${TASK_ID}.mp4" \
  --task-id "$TASK_ID" --project-name "$PROJECT" \
  --frame-timestamps '[0.5, 3.5, 7.5, 10.0, 13.0]' \
  --cover-timestamps '[0.5, 3.5, 7.5, 10.0]'

python -c "
from src.agents.nodes.article_writer import write_article, ArticleWriterInput
import json
a = json.load(open(f'data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/analysis_result/${TASK_ID}_analysis.json'))
write_article(ArticleWriterInput(
    metadata_json_path=f'data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/metadata_result/${TASK_ID}_meta.json',
    analysis_json_path=f'data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/analysis_result/${TASK_ID}_analysis.json',
    frame_timestamps=a.get('frame_timestamps', []),
    cover_image_timestamps=a.get('cover_image_timestamps', []),
    seo_keywords=[],
    project_name='${PROJECT}', output_base_dir='data', task_id='${TASK_ID}',
))
"

# 5. QC check
python skills/sparki-seo-blogger-skill-qc-checker/scripts/qc_checker.py \
  --article-markdown "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/articles/${TASK_ID}_article.md" \
  --metadata-json-path "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/metadata_result/${TASK_ID}_meta.json" \
  --analysis-json-path "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/analysis_result/${TASK_ID}_analysis.json" \
  --task-id "$TASK_ID" --project-name "$PROJECT"

# 6. Rewrite if QC failed (max 2 rounds)
python skills/sparki-seo-blogger-skill-rewrite-article/scripts/article_rewriter.py \
  --article-markdown "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/articles/${TASK_ID}_article.md" \
  --qc-result-json "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/qc/${TASK_ID}_qc.json" \
  --task-id "$TASK_ID" --project-name "$PROJECT"

# 7. Publish to Contentful
python skills/sparki-seo-blogger-skill-publish-contentful/scripts/contentful_publisher.py \
  --article-markdown "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/articles/${TASK_ID}_article.md" \
  --metadata-json "data/Sparki_SEO_Blog_Agent_V2/${PROJECT}/metadata_result/${TASK_ID}_meta.json" \
  --task-id "$TASK_ID" --project-name "$PROJECT" \
  --contentful-space-id "$CONTENTFUL_SPACE_ID" \
  --contentful-token "$CONTENTFUL_ACCESS_TOKEN" \
  --contentful-env "$CONTENTFUL_ENV"
```

## The 8 Skills

| # | Skill | Purpose | External deps |
|---|-------|---------|---------------|
| 1 | `video-downloader` | yt-dlp + GCS upload | yt-dlp, GCS |
| 2 | `scrape-metadata` | title/author/stats via yt-dlp | yt-dlp |
| 3 | `analyze-video` | Gemini multimodal analysis | Gemini Vertex AI |
| 4 | `write-article` | ffmpeg frames + Gemini article | ffmpeg, Gemini |
| 5 | `qc-checker` | 5-dim Gemini quality check | Gemini |
| 6 | `rewrite-article` | Gemini rewrite based on QC issues | Gemini |
| 7 | `publish-contentful` | upload images + create Entry | Contentful API |
| 8 | `pipeline-orchestrator` | orchestrate 1-7 + SSE progress | 1-7 |

Each skill is **self-contained** in `skills/sparki-seo-blogger-skill-<name>/` with:

- `SKILL.md` (frontmatter + schema + CLI usage)
- `scripts/` (argparse CLI + helper modules)
- `references/` (state schema, storage paths, design notes)
- `assets/prompts/` (LLM prompt templates, where applicable)

## Install skills in Claude Code / Codex

```bash
# Claude Code — user-level (all projects)
cp -r skills/* ~/.claude/skills/

# Claude Code — project-level
mkdir -p .claude/skills && cp -r skills/* .claude/skills/

# Codex
mkdir -p ~/.codex/skills && cp -r skills/* ~/.codex/skills/
```

After installing, ask "What skills are available?" — you should see all 8.

## Full documentation

See [docs/SKILLS_GUIDE.md](docs/SKILLS_GUIDE.md) for:

- Per-skill input/output schemas (TypedDict)
- Data passing contract between skills
- Known issues & workarounds
- How to start the full pipeline through the V3 chat API

## Architecture notes

- **Storage layout**: each `task_id` produces a directory under `data/Sparki_SEO_Blog_Agent_V2/{project}/` with stage-specific subfolders (`download_result/`, `metadata_result/`, `analysis_result/`, `articles/`, `frames/`, `qc/`).
- **Skill isolation**: each skill imports its dependencies fresh per call to avoid the memory package's heavy import chain breaking `yt-dlp`.
- **QC-driven loop**: if QC fails, `rewrite-article` is called (max 2 times) before publishing.
- **Cover image**: stitched from up to 4 cover timestamps via ffmpeg, uploaded separately as Contentful `coverImage` Asset link.

## Known issues

See [docs/multi_claude_code_dev_guide.md](docs/multi_claude_code_dev_guide.md) Blocker table.

## License

MIT — see [LICENSE](LICENSE).
