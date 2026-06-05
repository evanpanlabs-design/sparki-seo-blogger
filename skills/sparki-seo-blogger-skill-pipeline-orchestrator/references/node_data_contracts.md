# Node Data Contracts

Sparki SEO Blog Agent V2 — data interfaces between pipeline stages. Source: `docs/NodeDataContracts.md`.

---

## 1. Pipeline Execution Order

```
download → scrape_metadata → analyze → write_article → qc_check
                                                          ↓ (passed)
                                                        publish
                                                          ↓ (failed, attempts < 2)
                                                        rewrite → qc_check (loop)
```

---

## 2. PipelineState Global State

All stages share a single `PipelineState` TypedDict. Written fields are read by subsequent stages.

```python
class PipelineState(TypedDict):
    task_id: str
    project_name: str
    status: str                    # pending | running | done | failed

    video_url: str                 # Input: user-supplied
    video_local_path: str          # download output
    video_gcs_path: str            # download output

    video_metadata: VideoMetadata  # scrape_metadata output

    analysis_result: VideoAnalysisResult  # analyze output
    frame_timestamps: list[float]          # analyze output

    frame_local_paths: list[str]   # write_article output (frame image paths)
    frame_gcs_paths: list[str]     # write_article output

    article_markdown: str         # write_article / rewrite output
    article_word_count: int       # write_article output

    qc_result: QCResult | None    # qc_check output
    qc_attempts: int              # qc_check maintained (incremented)
    qc_passed: bool               # qc_check output
    revision_needed: bool         # qc_check output

    cms_draft_url: str            # publish output

    logs: list[str]
    errors: list[str]
```

---

## 3. Stage Data Interfaces

### 3.1 download

| Field | Value |
|-------|-------|
| **Reads** | `state["video_url"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["video_local_path"]`, `state["video_gcs_path"]`, `state["logs"]` |
| **Side Effects** | yt-dlp downloads video to local; uploads to GCS |
| **Output File** | `data/Sparki_SEO_Blog_Agent_V2/{project}/raw/{task_id}.mp4` |
| **GCS Path** | `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project}/videos/{task_id}.mp4` |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_download.json` |
| **Stage JSON key fields** | `{success, video_local_path, video_gcs_path}` |

---

### 3.2 scrape_metadata

| Field | Value |
|-------|-------|
| **Reads** | `state["video_url"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["video_metadata"]` (VideoMetadata TypedDict), `state["logs"]` |
| **Side Effects** | yt-dlp extracts video info; Playwright scrapes creator homepage (followers/following/avatar) |
| **Output File** | `data/Sparki_SEO_Blog_Agent_V2/{project}/metadata_result/{task_id}_meta.json` |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_scrape_metadata.json` |

**VideoMetadata fields**:
```python
{
    "platform": str,            # "tiktok" | "instagram"
    "video_id": str,
    "video_title": str,
    "video_description": str,
    "video_duration": float,
    "video_thumbnail_url": str,
    "video_url": str,           # Original video URL
    "published_at": str,        # "YYYY-MM-DD"
    "author_id": str,
    "author_name": str,
    "author_url": str,
    "author_avatar_url": str,
    "likes": int,
    "views": int,
    "saves": int,
    "shares": int,
    "comments": int,
    "followers": int,
    "following": int
}
```

---

### 3.3 analyze

| Field | Value |
|-------|-------|
| **Reads** | `state["video_gcs_path"]`, `state["video_local_path"]`, `state["video_metadata"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["analysis_result"]` (VideoAnalysisResult), `state["frame_timestamps"]`, `state["logs"]` |
| **Side Effects** | Gemini Vertex AI (`gemini-3-flash-preview`) multi-modal analysis; determines frame extraction timestamps |
| **Output File** | `data/Sparki_SEO_Blog_Agent_V2/{project}/analysis_result/{task_id}_analysis.json` |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_analyze.json` |

**VideoAnalysisResult primary fields**:
```python
{
    "hook_opening": { "hook_text_exact", "hook_technique", "time_to_main_content", ... },
    "story_line": { "narrative_summary", "stages": [{time_range, what_happens, visual_elements, ...}] },
    "recommended_frames": { "frames": [{timestamp, frame_type, reason, ...}] },
    "scene_breakdown": { "opening_hook", "peak_moments", "closing_payoff", ... },
    "cover_image_timestamps": { "timestamps": [{timestamp, reason}] },
    "emotional_engagement": { "emotional_beat", "relatability_moment", ... },
    "content_distinction": { "unique_element", "copyable_insight" },
    "technical_details": { "bgm_why", "transition_style", "lighting_mood" }
}
```

---

### 3.4 write_article

| Field | Value |
|-------|-------|
| **Reads** | `state["video_metadata"]`, `state["analysis_result"]`, `state["frame_timestamps"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["article_markdown"]`, `state["article_word_count"]`, `state["frame_local_paths"]`, `state["logs"]` |
| **Side Effects** | ffmpeg frame extraction (main frames + triplet + cover); Gemini (`gemini-2.5-flash`) generates article |
| **Output Files** | `data/.../frames/{task_id}/frame_HH-MM-SS.jpg` (extracted frames)<br>`data/.../articles/{task_id}_article.md` (article) |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_write_article.json` |

**Article Markdown front matter fields**:
```yaml
---
title: str
seoTitle: str
seoDescription: str
slug: str
excerpt: str
author: str           # Default "Sparki Team"
publishDate: str       # "YYYY-MM-DDTHH:MM+08:00"
category: str          # Default "Video Editing"
tags: list[str]
seoKeywords: list[str]
---
```

---

### 3.5 qc_check

| Field | Value |
|-------|-------|
| **Reads** | `state["article_markdown"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["qc_result"]`, `state["qc_attempts"]`, `state["qc_passed"]`, `state["revision_needed"]`, `state["status"]`, `state["logs"]` |
| **Side Effects** | Reads metadata + analysis JSONs to construct LLM prompt; Gemini (`gemini-2.5-flash`) scores article |
| **Output File** | `data/Sparki_SEO_Blog_Agent_V2/{project}/qc/{task_id}_qc.json` |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_qc_check.json` |

**QCResult fields**:
```python
{
    "passed": bool,
    "overall_score": float,      # 0.0-10.0
    "dimensions": [
        {
            "dimension": str,  # "metadata" | "seo_keywords" | "fluency" | "factuality" | "non_generic" | "replication_table"
            "score": float,
            "issues": [
                {
                    "location": str,
                    "original": str,
                    "problem": str,
                    "suggestion": str,
                    "revised": str | None
                }
            ]
        }
    ],
    "checked_at": str            # ISO 8601
}
```

**Pass condition**: `overall_score >= 9.0`

---

### 3.6 rewrite

| Field | Value |
|-------|-------|
| **Reads** | `state["article_markdown"]`, `state["qc_result"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["article_markdown"]` (overwrites), `state["logs"]`, `state["errors"]` |
| **Side Effects** | Gemini (`gemini-2.5-flash`) rewrites article based on QC feedback |
| **Output File** | `data/.../articles/{task_id}_article.md` (overwrites)<br>`data/.../articles/{task_id}_revision_report.json` |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_rewrite.json` |

> **Note**: rewrite failure does not halt the pipeline. If rewrite fails, the pipeline continues to `publish`.

---

### 3.7 publish

| Field | Value |
|-------|-------|
| **Reads** | `state["article_markdown"]`, `state["video_metadata"]`, `state["project_name"]`, `state["task_id"]` |
| **Writes** | `state["cms_draft_url"]`, `state["status"]`, `state["logs"]` |
| **Side Effects** | Calls `contentful_publisher.py`; uploads images as Contentful Assets; creates Entry; sets coverImage |
| **Output** | Contentful CMS Draft Entry URL |
| **Stage JSON** | `data/.../pipeline_status/{task_id}_publish.json` |

**publish_article internal flow** (contentful_publisher.py):
1. Rewrite image paths to absolute paths → write `articles/_temp_{task_id}_publish.md`
2. Call `contentful_publish.py` → upload images → create Entry → return Entry ID
3. Parse stdout `Uploading ... done (asset: {id})` → match `os.path.basename(img_filename)` → get asset ID
4. If `cover_asset_id` exists → PUT Entry to set `coverImage` field

---

## 4. Storage Structure

```
data/Sparki_SEO_Blog_Agent_V2/{project}/
├── raw/                          # Original video
│   └── {task_id}.mp4
├── metadata_result/              # Metadata JSON
│   └── {task_id}_meta.json
├── analysis_result/              # Gemini analysis results
│   └── {task_id}_analysis.json
├── frames/{task_id}/             # Extracted frame images
│   ├── frame_00-00-05.jpg
│   ├── triplet_0_0.5s.jpg
│   └── cover_{task_id}.jpg
├── articles/                    # Blog article markdown
│   └── {task_id}_article.md
├── qc/                          # QC results
│   └── {task_id}_qc.json
├── logs/                        # Task logs
│   └── {task_id}.log
└── pipeline_status/             # Per-stage result JSONs
    ├── {task_id}_download.json
    ├── {task_id}_scrape_metadata.json
    ├── {task_id}_analyze.json
    ├── {task_id}_write_article.json
    ├── {task_id}_qc_check.json
    ├── {task_id}_rewrite.json
    ├── {task_id}_publish.json
    └── {task_id}_done.json
```

---

## 5. Node Boundary Rules

| Rule | Description |
|------|-------------|
| **Data passing** | All intermediate data passes through `PipelineState`; no re-reading of files between stages |
| **File reading** | `qc_check` and `rewrite` read metadata + analysis JSONs to construct LLM prompts only, not for state persistence |
| **Progress updates** | `progress_callback(progress, stage, message)` called by pipeline in sub-thread to update SSE-visible `TaskHandle` |
| **Retry loop cap** | After `qc_attempts >= 2`, no further rewrite; pipeline proceeds to `publish` |
| **Publish failure** | `publish` stage `success` field records the true result, but pipeline still marked `done` |

---

## 6. API `/api/files` Field Mapping

| API Field | Source Stage | File Path |
|----------|-------------|----------|
| `video` | download | `raw/{task_id}.mp4` |
| `article` | write_article | `articles/{task_id}_article.md` |
| `frames[]` | write_article | `frames/{task_id}/` |
| `qc` | qc_check | `qc/{task_id}_qc.json` |
| `metadata` | scrape_metadata | `metadata_result/{task_id}_meta.json` |
| `analysis` | analyze | `analysis_result/{task_id}_analysis.json` |
| `entry_draft` | publish | Read `pipeline_status/{task_id}_publish.json` → `data.cms_draft_url` |
| `video_url` | scrape_metadata | From metadata JSON `metadata.video_url` or `metadata.url` |