# Multi-Claude Code Instance Synchronized Development Guide

在 V3 Agent 开发中，多个 Claude Code 实例并行工作，每个实例独立开发一个模块。需要协调策略确保不产生冲突、互相阻塞或重复造轮子。

---

## 前提假设

- 8 个 Claude Code 实例并行启动
- 每个实例分配独立的工作目录（worktree 或独立进程）
- 所有实例共享同一个代码仓库（通过 git branch 或 worktree）
- 实例之间通过文档（`docs/` 下的 spec、接口文档）和代码审查协调

---

## 协调机制

### 1. 依赖图（谁先谁后）

```
P0 优先完成（其他所有模块依赖）：
├── Intent Router + Plan & Execute Controller
├── Memory System（4层记忆）
└── Task Pool Manager

P1 依赖 P0（需要 Intent Router 判断后执行）：
├── Skill Router
└── Action Executor

P2 依赖 P1（需要 Skill Router 确认 skills 可用）：
├── RAG（语义 Embedding）
└── Perceptual Memory（多模态 Embedding）

P3（建立在所有基础完成后）：
└── 端到端集成 + 前端对话 UI
```

### 2. 实例分配建议

| 实例 | 模块 | 优先级 | 依赖实例 |
|------|------|--------|----------|
| Instance 1 | Intent Router + Plan & Execute | P0 | — |
| Instance 2 | Memory System（4层） | P0 | — |
| Instance 3 | Task Pool Manager + API | P0 | Instance 1（获取任务指令） |
| Instance 4 | Skill Router + 8 Skills 对接 | P1 | Instance 1, 3 |
| Instance 5 | 自然语言对话 API | P1 | Instance 1, 2 |
| Instance 6 | RAG（语义 Embedding） | P2 | Instance 2（记忆已可用） |
| Instance 7 | Perceptual Memory | P2 | Instance 2, 6 |
| Instance 8 | 端到端集成 + 前端 UI | P3 | Instance 1-7 |

### 3. 工作约定

**共享接口文档**（放在 `docs/`）：
- `PRD_SPEC_v3.md` — 总规格，各模块开发以此为准
- `docs/interface/` — 各模块间 API 接口文档（Instance 1 定义，others 遵循）
- `docs/node_data_contracts.md` — 各 node 之间数据接口（已有，来自 V2）

**Git 约定**：
- 各实例在自己的 branch 开发（如 `feature/intent-router`）
- 合并前先 review 接口兼容性
- 不修改其他模块暴露的接口（若需要修改，先沟通）

**每日同步点**：
- 各实例完成一个模块后，在共享文档 `docs/dev_log.md` 记录进度
- 遇到跨模块依赖问题，立即记录到 `docs/blockers.md`

---

## 各 Instance 开发指南

---

## Instance 1 — Intent Router + Plan & Execute Controller

**工作目录**：项目根目录（主 worktree 或新 branch `feature/intent-router`）

**开发顺序**：
1. 先定义清楚 6 种 intent 的判断逻辑，写入 `docs/interface/intent_router_api.md`
2. 实现 `src/agents/master/intent_router.py`
3. 实现 `src/agents/master/plan_execute_controller.py`
4. 提供 CLI 测试：
   ```bash
   python -m src.agents.master.intent_router --message "帮我处理这个视频 https://..."
   ```

**接口文档必须输出**（给其他实例使用）：
- `IntentRouterInput` / `IntentRouterOutput` TypedDict
- `PlanExecuteController` 的 `execute(plan: list[Action])` 接口
- Intent 判断的 prompt template（写入 `configs/prompts/intent_routing.txt`）

**验证条件**：
- 输入各种类型的用户消息，intent 判断准确率达标
- Plan 返回的 action 列表可被 Action Executor 正确执行

---

## Instance 2 — Memory System（4层记忆）

**工作目录**：`feature/memory-system`

**开发顺序**：
1. 实现 Session 记忆（`src/agents/master/memory/session_memory.py`）
2. 实现任务历史记忆（`src/agents/master/memory/task_history.py`）
3. 实现语义 Embedding 层（`src/agents/master/memory/semantic_memory.py`）
   - 选型：ChromaDB 还是 SQLite-VSS（见 `config.yaml` 配置）
   - 实现 `embed(text)` 和 `search(query, top_k)` 接口
4. 实现感知记忆（`src/agents/master/memory/perceptual_memory.py`）
   - 多模态 embedding 接口

**关键接口**（给其他实例调用）：
```python
class MemorySystem:
    def add_session_message(self, session_id: str, role: str, content: str) -> None
    def get_session_history(self, session_id: str) -> list[dict]
    def add_task_history(self, task_id: str, stage_record: dict) -> None
    def get_task_history(self, task_id: str) -> dict
    def embed_article(self, task_id: str, article_markdown: str) -> None
    def search_articles(self, query: str, top_k: int) -> list[dict]
    def embed_perceptual(self, task_id: str, images: list[Path]) -> None
    def search_perceptual(self, query_image_or_text: str, top_k: int) -> list[dict]
```

**验证条件**：
- Session 记忆在同 session_id 内可正确读写
- 任务历史记忆可追溯任意 task_id 的完整 stage 记录
- 语义搜索召回相关内容

---

## Instance 3 — Task Pool Manager + API

**工作目录**：`feature/task-pool`

**开发顺序**：
1. 实现 `TaskPoolManager`（任务池核心）
   - `submit_task(video_url, project_name)` → task_id
   - `get_task_status(task_id)` → PipelineStageNodeResult
   - `cancel_task(task_id)` → bool
   - `retry_task(task_id)` → bool
   - `get_pool_overview()` → PoolOverview
2. 实现断点重启逻辑（扫描 stage JSON 判断从哪里继续）
3. 实现 `/api/tasks` REST API（Flask 或 FastAPI）
4. 实现 `/api/tasks/{task_id}/events` SSE 推送

**关键接口**（给其他实例调用）：
```python
class TaskPoolManager:
    def submit_task(self, video_url: str, project_name: str, seo_keywords: list[str]) -> str  # returns task_id
    def get_task_status(self, task_id: str) -> dict
    def get_pool_overview(self) -> PoolOverview
    def cancel_task(self, task_id: str) -> bool
    def retry_task(self, task_id: str, from_stage: str | None) -> bool
```

**验证条件**：
- 提交任务后 pool.json 正确写入
- 各 stage 完成时 stage JSON 正确写入
- 重启后断点识别准确（跳过往已完成的 stage）

---

## Instance 4 — Skill Router + 8 Skills 对接

**工作目录**：`feature/skill-router`

**前提**：Instance 1 的 Intent Router 已定义好 action 类型，Instance 3 的 Task Pool 已可用

**开发顺序**：
1. 实现 `SkillRegistry` — 启动时扫描 `skills/` 目录，构建 name → description → path 映射
2. 实现 `SkillRouter` — 根据 action 类型匹配最适 skill
3. 实现 `SkillExecutor` — 调用 skill CLI，捕获输出，更新任务池
4. 处理并行 skill 执行（download + scrape_metadata 可并行）
5. 对接 8 个已提取的 skills（确保 CLI 接口正确）

**关键接口**：
```python
class SkillRegistry:
    def scan_skills(self, skills_dir: str) -> dict[str, SkillDef]
    def match_skill(self, intent: str, context: dict) -> SkillDef | None

class SkillExecutor:
    def execute(self, skill: SkillDef, input_data: dict, task_id: str) -> SkillResult
    def execute_parallel(self, skills: list[SkillDef], inputs: list[dict]) -> list[SkillResult]
```

**验证条件**：
- Skill Registry 启动时正确扫描 8 个 skills
- SkillExecutor.execute() 正确调用 skill CLI 并捕获结果
- 并行执行两个独立 skill 时状态不混乱

---

## Instance 5 — 自然语言对话 API

**工作目录**：`feature/chat-api`

**前提**：Instance 1 (Intent Router)、Instance 2 (Memory) 可用

**开发顺序**：
1. 实现 `/api/chat` POST endpoint
   - 接收 `{message, session_id, task_id}`
   - 调用 Intent Router 判断 intent
   - 根据 intent 执行对应操作（调用 Memory / TaskPool / SkillExecutor）
   - 组装 LLM prompt（context + task status + article content）调用 LLM
   - 返回 `{response, intent, actions}`
2. 实现 Session 管理（session_id 的创建和追踪）
3. 实现 chat UI 前端（参考 plan 里的 `sparki_gui.html` 改造）

**关键接口**：
```python
class ChatService:
    def chat(self, message: str, session_id: str, task_id: str | None) -> ChatResponse
    def build_llm_prompt(self, message: str, session_id: str, task_id: str | None) -> str
```

**验证条件**：
- "状态" 查询返回实时任务池状态
- "提交任务" 正确创建任务并返回 task_id
- "文章内容问答" 基于 RAG 返回准确回答
- "闲聊" 不触发 pipeline，直接回复

---

## Instance 6 — RAG（语义 Embedding）

**工作目录**：`feature/rag`

**前提**：Instance 2 的 Memory System 已实现 embedding 接口

**开发顺序**：
1. 选定向量数据库（ChromaDB，持久化到 `data/.../memory/embeddings/articles/`）
2. 实现文章分段逻辑（按段落或字数切分，保留 context）
3. 实现 embedding pipeline（文章 → 分段 → embed → 存入 ChromaDB）
4. 实现召回 pipeline（query → embed → top-k → 注入 LLM prompt）
5. 在 `write_article` skill 完成后自动触发 embedding（hook 机制）
6. 在 `chat` API 的 `qa_rag` intent 时调用召回

**关键接口**：
```python
class ArticleVectorStore:
    def add_article(self, task_id: str, article_markdown: str, metadata: dict) -> None
    def search(self, query: str, top_k: int) -> list[SearchResult]
    def delete_article(self, task_id: str) -> None
```

**验证条件**：
- 100 篇历史文章后，语义搜索"关于 Lowkey.Sophie 的文章"能召回相关文章
- 搜索延迟 < 2s
- 多设备迁移后向量数据可持久化恢复

---

## Instance 7 — Perceptual Memory（多模态 Embedding）

**工作目录**：`feature/perceptual-memory`

**前提**：Instance 2 (Memory) + Instance 6 (RAG) 已可用

**开发顺序**：
1. 实现 `extract_keyframes()` — 从视频分析结果中选择 4-8 张代表帧
2. 实现 `embed_images()` — Gemini multimodal embedding 单张图片
3. 实现 `PerceptualRecord` — 将 keyframes + 生成图片 + 视频摘要打包存储
4. 实现 `search_perceptual()` — 图片或文字 query 召回相似历史任务
5. 在 `write_article` 完成后自动触发 perceptual memory 写入
6. 在 chat API 闲时为用户生成"视频内容概览"（不看视频也能知道处理过什么）

**关键接口**：
```python
class PerceptualMemory:
    def create_record(self, task_id: str, video_path: Path, frame_paths: list[Path]) -> PerceptualRecord
    def search(self, query: str | Path, top_k: int) -> list[PerceptualSearchResult]
```

**验证条件**：
- 视觉风格相似任务可被召回（"和这个视频色调类似的之前处理过什么"）
- perceptual_record.json 正确写入 tasks/{task_id}/perceptual/
- 多设备迁移后 perceptual 数据可恢复

---

## Instance 8 — 端到端集成 + 前端 UI

**工作目录**：`feature/e2e-integrate`

**前提**：Instance 1-7 全部或大部分完成

**开发顺序**：
1. 端到端测试：从用户发一条消息到 pipeline 全流程跑完
2. 修复跨模块接口不兼容问题
3. 实现前端对话 UI（`sparki_gui.html` 改造或新设计）
4. SSE 实时进度对接前端
5. 部署文档（如何在全新设备上启动 V3 Agent）

**E2E 测试用真实 URL**（仅用于端到端验证，不做生产假设）：
```
https://www.youtube.com/shorts/-u4T3HTEV0I
```

**验证条件**：
- 用户发送 URL → 全流程自动跑完 → 文章出现在 Contentful
- 前端实时显示进度
- 多任务并行时前端状态显示正确

---

## 实例间接口兼容性要求

为避免 Instance 4 之后发现接口不匹配，要求各实例遵守：

1. **TypedDict 是唯一接口合约** — 跨实例调用的函数参数/返回值必须用 TypedDict 严格定义
2. **禁止偷偷修改共享接口** — 若需要修改，先在下方 Blocker 记录表记录并通知对方
3. **接口文档先于代码** — 复杂跨模块接口先写 `docs/interface/` 文档，双方确认后再开发
4. **定期集成测试** — Instance 3 完成 Task Pool API 后，Instance 1 的 Intent Router 应立即做联调测试

---

## Blocker 记录表

当某个 Instance 遇到跨模块接口问题或依赖阻塞时，在此记录。所有 Instance 都往同一张表追加。

| 日期 | 报告实例 | 阻塞实例 | 问题描述 | 需要的接口改动 | 状态 |
|------|----------|----------|----------|----------------|------|
| 2026-06-05 | E2E (手动) | Instance 1 (Intent Router) + Instance 3 (Task Pool) | `ReactiveController` 缺少 `get_status` 方法 — TaskPoolManager 在 `get_task_status()` / `get_pool_overview()` 调用 `self._delegate.get_status(task_id)` 时抛 `AttributeError`。导致 SSE 进度流崩溃，任务池状态永远显示 `pending`。**根因**：ReactiveController 内部通过 `_executor.submit(self.run, ...)` 跑后台线程，但 TaskPoolManager.submit_task() 传 task_id 时**没传 progress_callback**，状态没有回写。需要给 ReactiveController 加 `get_status(task_id)`（从 records 列表返回当前进度）或让 submit_task() 把 `mgr.update_progress` 传进去。 | ReactiveController 需补 `get_status(task_id) -> dict` 接口 | open |
| 2026-06-05 | E2E (手动) | Instance 4 (Skill Router) | `qc-checker` skill 内的 prompt 路径解析 bug：`script_dir.parent.parent` 算成 `skills/`，但 `qc_check_unified.txt` 在 `skills/sparki-seo-blogger-skill-qc-checker/assets/prompts/`。fallback 路径指向 `skills/assets/prompts/`，实际不存在。**临时修复**：手动把 assets 拷到 `scripts/` 旁（`skills/.../scripts/assets/prompts/`）。**长期修复**：qc_checker.py 改成 `script_dir.parent / "assets" / "prompts" / "qc_check_unified.txt"`（只用一层 parent 跳回 skill 根）。 | qc_checker.py 修路径解析 | resolved（临时：copy assets；长期：改代码） |
| 2026-06-05 | E2E (手动) | Instance 4 (Skill Router) | `frame_extractor.py:199` 写 `cover_frames, _ = _extract_main_frames(...)`，但函数只返回 1 个值（`list[str]`）。跑 cover 阶段 `ValueError: too many values to unpack`。**修复**：去掉多余的 `_` unpack。已直接改源文件。 | frame_extractor.py:199 去掉多余 unpack | resolved |
| 2026-06-05 | E2E (手动) | Instance 5 (Chat API) | `api_server.py` 的 `/api/chat` 路由原本用 `LLMClient`（Anthropic 格式，依赖 `configs/config.local.yaml`）。Vertex AI Gemini 通过 `gemini_client.py` 单独提供。**修复**：去掉 chat 路由开头的 `is_configured` 守卫，让 ChatService 直接用 GeminiClient。已改。 | api_server.py 移除 LLMClient 检查 | resolved |
| 2026-06-05 | E2E (手动) | Instance 1 (Intent Router) | `chat_service.py` 原本 `from src.agents.master.llm_client import get_llm_client`（Anthropic 格式）。**修复**：改为 `from src.agents.master.gemini_client import get_gemini_client`。已改。 | chat_service.py 切到 gemini_client | resolved |
| 2026-06-05 | E2E (手动) | 09_ContentfulAuto publisher | `contentful_publish.py` 没有把 cover image 写到 Contentful `coverImage` 字段。**Contentful API 调研结论**：coverImage 字段类型是 `Link` → `Asset`，需要传 `{"sys": {"type": "Link", "linkType": "Asset", "id": "<asset_id>"}}`。**修复**：1) `create_draft_entry()` 加 `cover_image_id` 参数，2) `main()` 扫描 `image_map` 自动识别 `cover` 路径的 asset_id。已改。 | contentful_publish.py: create_draft_entry 加 coverImage link | resolved |
| 2026-06-05 | E2E (手动) | article writer | 09_ContentfulAuto 的 markdown parser 只识别 inline `seoKeywords: [a, b, c]` 语法，不支持 YAML 列表（`- a\n- b`）。而 article_writer 默认输出 YAML 列表格式。**修复**：手动改成 inline 格式（每个 case 都要 patch 一次）。**长期修复**：09 parser 加 YAML 列表支持，或 article_writer 输出 inline。 | 09 parser 加 YAML list 支持 | open |

**流程**：
1. 发现跨模块问题 → 在表中追加一行，状态 `open`
2. 通知被阻塞的 Instance（通过共享上下文或消息）
3. 双方协商解决方案，更新 `需要的接口改动`
4. 问题解决后把状态改为 `resolved`，附上结论

**规则**：
- 禁止在未沟通的情况下单方面修改共享接口
- TypedDict 是唯一接口合约，改动必须双方确认
- Blocker resolved 后保留原行（状态改为 resolved），便于追溯

---

## 开发完成后的交付物

所有实例完成后，V3 交付物清单：

```
14_NewAgent/
├── src/agents/
│   ├── master/
│   │   ├── intent_router.py      # Intent 判断
│   │   ├── plan_execute_controller.py
│   │   ├── memory/               # 4层记忆
│   │   ├── chat_service.py       # 对话 API
│   │   └── skill_router.py       # Skill 调度
│   ├── pool/
│   │   └── task_pool_manager.py  # 任务池
│   └── nodes/                    # 8个pipeline node
├── skills/                       # 8个独立skills
├── frontend/
│   └── sparki_gui.html           # 对话UI
├── docs/
│   ├── PRD_SPEC_v3.md           # 总规格
│   ├── interface/                 # 模块间接口
│   └── dev_log.md               # 开发日志
└── config.yaml                  # 配置文件
```