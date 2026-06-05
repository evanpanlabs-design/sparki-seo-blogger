---
name: sparki-seo-blogger-skill-pipeline-orchestrator
description: Orchestrates the complete Sparki SEO Blog pipeline: download → scrape_metadata → analyze → write_article → qc_check → [optional rewrite] → publish. Call this skill to run an end-to-end video-to-CMS workflow.
compatibility: python>=3.10
---

# Overview

The Pipeline Orchestrator skill drives the full Sparki SEO Blog Agent workflow from a submitted video URL through to a Contentful CMS draft. It coordinates seven independent skills, passing a shared `PipelineState` dict between stages, and writes per-stage result JSONs for observability.

# Pipeline Workflow

```
download ──▶ scrape_metadata ──▶ analyze ──▶ write_article ──▶ qc_check
                                                                    │
                                              ┌─────────────────────┘
                                              │ (passed)    (failed, attempts < 2)
                                              ▼                           ▼
                                           publish                   rewrite ──▶ qc_check (loop)
```

**Stage progress map:**

| Stage | Progress Range | Description |
|-------|---------------|-------------|
| `download` | 0.05 → 0.15 | Download video via yt-dlp |
| `scrape_metadata` | 0.18 → 0.25 | Extract metadata via yt-dlp + Playwright |
| `analyze` | 0.28 → 0.45 | Gemini Vertex AI multi-modal analysis |
| `write_article` | 0.48 → 0.65 | ffmpeg frame extraction + Gemini article generation |
| `qc_check` | 0.68 → 0.85 | Gemini QC scoring |
| `rewrite` | 0.78 → 0.82 | Gemini article revision (only if QC failed, max 1 loop) |
| `publish` | 0.88 → 0.95 | Push to Contentful CMS |
| `done` | 1.0 | Pipeline complete |

QC pass threshold: `overall_score >= 9.0`. If QC fails and `qc_attempts < 2`, the pipeline loops `rewrite → qc_check` once before proceeding to `publish`.

# Input Schema

```python
PipelineRunnerInput(TypedDict):
    video_url: str           # TikTok or Instagram video URL (required)
    project_name: str        # Project namespace (default: "default")
    task_id: str             # Unique task ID (auto-generated if omitted)
    seo_keywords: list[str]  # Optional SEO keyword overrides
```

# Output Schema

```python
PipelineState(TypedDict):
    task_id: str
    project_name: str
    status: str               # pending | running | done | failed | retry
    video_url: str
    video_local_path: str
    video_gcs_path: str
    video_metadata: VideoMetadata
    analysis_result: VideoAnalysisResult
    frame_timestamps: list[float]
    frame_local_paths: list[str]
    frame_gcs_paths: list[str]
    article_markdown: str
    article_word_count: int
    qc_result: QCResult | None
    qc_attempts: int
    qc_passed: bool
    revision_needed: bool
    cms_draft_url: str
    logs: list[str]
    errors: list[str]
```

# CLI Usage

```bash
python scripts/pipeline_runner.py --video-url <url> [--project-name <name>] [--task-id <id>] [--seo-keywords <comma-separated>]
```

Examples:
```bash
# Basic run
python scripts/pipeline_runner.py --video-url "https://www.instagram.com/reels/DWwVuBJiukt/"

# With custom project and SEO keywords
python scripts/pipeline_runner.py --video-url "https://www.tiktok.com/@user/video/123" --project-name "summer_campaign" --seo-keywords "editing,tutorials"

# Resume a known task
python scripts/pipeline_runner.py --video-url "https://www.instagram.com/reels/DWwVuBJiukt/" --task-id "abc12345"
```

# Stage Result JSONs

Each stage writes a JSON file to:
```
data/Sparki_SEO_Blog_Agent_V2/{project}/pipeline_status/{task_id}_{stage}.json
```

Schema:
```python
PipelineNodeResult(TypedDict):
    success: bool
    task_id: str
    stage: str
    status: str          # "completed" | "failed" | "in_progress"
    progress: float     # 0.0-1.0
    message: str
    data: dict | None
    error: str | None
    timestamp: str      # ISO 8601
    can_retry: bool
```

# Progress Callback

A `progress_callback(progress: float, stage: str, message: str)` callable can be passed (via Python API). By default it prints to stderr:

```python
def default_progress_callback(progress: float, stage: str, message: str):
    print(f"[{stage}] {message}", file=sys.stderr)
```

# PipelineState Schema (full)

```python
VideoMetadata(TypedDict):
    platform: str            # "tiktok" | "instagram"
    video_id: str
    video_title: str
    video_description: str
    video_duration: float
    video_thumbnail_url: str
    video_url: str
    published_at: str
    author_id: str
    author_name: str
    author_url: str
    author_avatar_url: str
    likes: int
    views: int
    saves: int
    shares: int
    comments: int
    followers: int
    following: int

KeyMoment(TypedDict):
    timestamp: float
    description: str
    importance: str          # high | medium | low
    reason: str

VideoAnalysisResult(TypedDict):
    narrative_structure: str
    key_moments: list[KeyMoment]
    subtitle_summary: str
    music_description: str
    visual_highlights: list[str]
    rhythm_analysis: str
    pacing_notes: str
    recommended_timestamps: list[float]
    extracted_keywords: list[str]
    raw_analysis: str

Issue(TypedDict):
    location: str
    original: str
    problem: str
    suggestion: str
    revised: str | None

DimensionResult(TypedDict):
    dimension: str          # metadata | seo_keywords | fluency | factuality | non_generic | replication_table
    score: float
    issues: list[Issue]
    suggestions: list[str]

QCResult(TypedDict):
    passed: bool
    overall_score: float    # 0.0-10.0
    dimensions: list[DimensionResult]
    checked_at: str         # ISO 8601
```

# Parameterization

| Parameter | Default | Description |
|-----------|---------|-------------|
| `video_url` | required | TikTok or Instagram video URL |
| `project_name` | `"default"` | Project namespace for path organization |
| `task_id` | auto-generated | Unique 8-char UUID segment |
| `seo_keywords` | `[]` | Optional comma-separated list |
| `data_root` | `"data"` | Local data root directory |
| `gcs_bucket` | `"sparki-op-test"` | GCS bucket for video/frame storage |
| `max_qc_loops` | `1` | Maximum rewrite→QC loops before forcing publish |

# Test Cases

1. **Happy path — TikTok video**
   ```
   python scripts/pipeline_runner.py --video-url "https://www.tiktok.com/@user/video/123" --project-name "test"
   ```
   Expected: all 7 stages complete, `qc_passed=true` or `qc_passed=false` with 1 rewrite attempt, `cms_draft_url` populated.

2. **Instagram reel with SEO keywords**
   ```
   python scripts/pipeline_runner.py --video-url "https://www.instagram.com/reels/DWwVuBJiukt/" --project-name "ig_campaign" --seo-keywords "video editing,mobile filmmaking"
   ```
   Expected: article includes provided SEO keywords, SEO title/description generated.

3. **Invalid URL — early failure**
   ```
   python scripts/pipeline_runner.py --video-url "https://example.com/bad" --project-name "test"
   ```
   Expected: `download` stage fails, `status=failed`, stage result JSON written with `success=false` and error message.

4. **QC retry loop**
   ```
   python scripts/pipeline_runner.py --video-url "<valid_url>" --project-name "test"
   ```
   If QC score < 9.0 on first attempt, pipeline rewrites once, then rechecks. Max 1 rewrite loop before publish.