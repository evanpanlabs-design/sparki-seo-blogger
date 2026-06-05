# PipelineState Schema

Complete TypedDict schema for the Sparki SEO Blog Agent V2 pipeline state.

All types are defined in `src/agents/state_schema.py`.

---

## PipelineState

```python
class PipelineState(TypedDict):
    # --- Task info ---
    task_id: str
    project_name: str
    status: str                    # pending | running | done | failed | retry

    # --- Video ---
    video_url: str
    video_local_path: str
    video_gcs_path: str

    # --- Metadata ---
    video_metadata: VideoMetadata

    # --- Analysis ---
    analysis_result: VideoAnalysisResult
    frame_timestamps: list[float]

    # --- Frames ---
    frame_local_paths: list[str]
    frame_gcs_paths: list[str]

    # --- Article ---
    article_markdown: str
    article_word_count: int

    # --- QC & Revision ---
    qc_result: QCResult | None
    qc_attempts: int
    qc_passed: bool
    revision_needed: bool

    # --- Publish ---
    cms_draft_url: str

    # --- Logs ---
    logs: list[str]
    errors: list[str]

    # --- Internal ---
    progress_callback: Callable[[float, str, str], None] | None
```

---

## VideoMetadata

```python
class VideoMetadata(TypedDict):
    video_id: str
    video_title: str
    video_description: str
    video_duration: float
    video_thumbnail_url: str
    video_url: str             # Original video URL
    published_at: str         # "YYYY-MM-DD"
    author_id: str
    author_name: str
    author_url: str           # Creator's profile URL
    author_avatar_url: str
    likes: int
    views: int
    saves: int
    shares: int
    comments: int
    followers: int
    following: int
```

> **Note**: NodeDataContracts.md adds a `platform: str` field (`"tiktok"` | `"instagram"`). In practice, the scrape_metadata stage detects the platform and may include it in the metadata dict.

---

## KeyMoment

```python
class KeyMoment(TypedDict):
    timestamp: float
    description: str
    importance: str            # high | medium | low
    reason: str
```

---

## VideoAnalysisResult

```python
class VideoAnalysisResult(TypedDict):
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
```

> **Note**: The actual analysis output from `video_analyzer.py` includes additional nested fields: `hook_opening`, `story_line`, `recommended_frames`, `scene_breakdown`, `cover_image_timestamps`, `emotional_engagement`, `content_distinction`, `technical_details`. The `VideoAnalysisResult` TypedDict captures the canonical subset used by downstream stages.

---

## Issue

```python
class Issue(TypedDict):
    location: str
    original: str
    problem: str
    suggestion: str
    revised: str | None
```

---

## DimensionResult

```python
class DimensionResult(TypedDict):
    dimension: str          # metadata | seo_keywords | fluency | factuality | non_generic | replication_table
    score: float
    issues: list[Issue]
    suggestions: list[str]
```

---

## QCResult

```python
class QCResult(TypedDict):
    passed: bool
    overall_score: float    # 0.0-10.0
    dimensions: list[DimensionResult]
    checked_at: str        # ISO 8601 timestamp
```

QC pass threshold: `overall_score >= 9.0`

---

## PipelineNodeResult

Written to `{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/pipeline_status/{task_id}_{stage}.json` by each stage:

```python
class PipelineNodeResult(TypedDict):
    success: bool
    task_id: str
    stage: str
    status: str            # "completed" | "failed" | "in_progress"
    progress: float        # 0.0-1.0
    message: str
    data: dict | None
    error: str | None
    timestamp: str        # ISO 8601
    can_retry: bool
```

---

## PipelineStage Enum

```python
class PipelineStage(str):
    INIT = "init"
    DOWNLOAD = "download"
    SCRAPE_METADATA = "scrape_metadata"
    ANALYZE = "analyze"
    EXTRACT_FRAMES = "extract_frames"
    WRITE_ARTICLE = "write_article"
    QC_CHECK = "qc_check"
    REWRITE = "rewrite"
    PUBLISH = "publish"
    DONE = "done"
    FAILED = "failed"
```

---

## Status Values

| Status | Meaning |
|--------|---------|
| `pending` | Task submitted, not yet started |
| `running` | Pipeline actively executing |
| `done` | Pipeline completed successfully |
| `failed` | Pipeline halted due to an unrecoverable error |
| `retry` | Task retrying after transient failure |

---

## Progress Callback Signature

```python
callback: Callable[[float, str, str], None]
# callback(progress: float, stage: str, message: str)
```

Default implementation prints `[stage] message` to stderr. SSE endpoints relay this to connected clients.