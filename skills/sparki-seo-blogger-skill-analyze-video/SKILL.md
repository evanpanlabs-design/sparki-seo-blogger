---
name: sparki-seo-blogger-skill-analyze-video
description: Uses Gemini Vertex AI multimodal analysis to extract frame timestamps, cover timestamps, and content insights from a video. Trigger after metadata scraping completes.
compatibility: python>=3.10, google-genai, google-cloud-aiplatform
---

# Overview

This skill invokes Google Gemini (via Vertex AI) to perform multimodal analysis of short-form videos (TikTok, Instagram Reels, YouTube Shorts). It extracts:
- Recommended frame timestamps for thumbnail/blog illustration extraction
- Cover image timestamps for horizontal stitched cover creation
- Structured content insights (hook, story, emotion, technical details)

The skill is self-contained with no imports from `src/agents/nodes/`.

# Input/Output Schemas

## VideoAnalyzerInput

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `video_gcs_path` | `str` | Yes | GCS URI for Gemini (e.g., `gs://bucket/videos/task_id.mp4`) |
| `video_local_path` | `str` | Yes | Local path for ffmpeg (not sent to Gemini) |
| `platform` | `str` | Yes | `tiktok`, `instagram`, or `youtube` |
| `creator_handle` | `str` | Yes | Creator handle e.g., `@urmom_sushi` |
| `duration` | `float` | Yes | Video duration in seconds |
| `project_name` | `str` | No | Default `"default"` |
| `output_base_dir` | `str` | No | Default `"data"` |
| `task_id` | `str` | Yes | Unique task identifier |

## VideoAnalyzerOutput

| Field | Type | Description |
|-------|------|-------------|
| `success` | `bool` | Whether analysis succeeded |
| `analysis` | `VideoAnalysisResult` | Full Gemini JSON output |
| `frame_timestamps` | `list[float]` | Timestamps clipped to [0, duration], deduplicated |
| `cover_image_timestamps` | `list[float]` | Cover timestamps clipped to [0, duration], deduplicated |
| `error` | `str \| null` | Error message if failed |

## VideoAnalysisResult

```
hook_opening:
  first_frame_description: str
  hook_text_exact: str
  hook_technique: str
  time_to_main_content: int
  relatability_element: str

story_line:
  narrative_summary: str
  stages: list[Stage]
    time_range: str
    what_happens: str
    visual_elements: list[str]
    audio_context: str
    editing_technique: str
    unique_detail: str
  ending_payoff: str

recommended_frames:
  description: str
  quality_criteria: {...}
  frames: list[Frame]
    timestamp: float  # [0, duration]
    frame_type: "HIGHLY_RECOMMENDED" | "RECOMMENDED" | "FALLBACK"
    frame_type_reason: str
    visual_quality:
      subject_size: "LARGE" | "MEDIUM" | "SMALL"
      clarity: "SHARP" | "ACCEPTABLE" | "BLURRY"
      brightness: "WELL_LIT" | "ACCEPTABLE" | "TOO_DARK" | "TOO_BRIGHT"
      colors: "VIBRANT" | "ACCEPTABLE" | "DULL"
      has_text_overlay: bool
      text_blocks_subject: bool
      composition_score: int  # 1-5
    reason: str
    suitable_for: "THUMBNAIL" | "BLOG_ILLUSTRATION" | "SOCIAL_MEDIA" | "ALL_PURPOSES"
  scene_breakdown:
    opening_hook: str
    peak_moments: list[str]
    closing_payoff: str
    tutorial_key_moments: list[str]
  cover_image_timestamps:
    description: str
    selection_criteria: {...}
    timestamps: list[TimestampEntry]
      timestamp: float  # [0, duration]
      reason: str

emotional_engagement:
  emotional_beat: str
  relatability_moment: str
  motivation_trigger: str

content_distinction:
  unique_element: str
  copyable_insight: str

technical_details:
  bgm_why: str
  transition_style: str
  lighting_mood: str
```

# Core Logic

1. Load prompt template from `assets/prompts/video_analysis.txt` (relative to `__file__`)
2. Format prompt with `video_uri`, `platform`, `creator_handle`, `duration`
3. Call `client.models.generate_content(model="gemini-3-flash-preview")` with video Part via GCS URI
4. Parse JSON response with 3-level repair:
   - Attempt 1: Remove trailing commas before `}` or `]`
   - Attempt 2: Remove control characters `\x00-\x1f\x7f`
   - Attempt 3: Slice from first `{` to last `}`
5. Extract `frame_timestamps` and `cover_image_timestamps`, clip to `[0, duration]`, deduplicate
6. Write result JSON to `{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/analysis_result/{task_id}_analysis.json`

# CLI Usage

```bash
python scripts/video_analyzer.py \
  --video-gcs-path gs://bucket/videos/abc123.mp4 \
  --video-local-path data/project/raw/abc123.mp4 \
  --platform tiktok \
  --creator-handle "@urmom_sushi" \
  --duration 48.0 \
  --task-id abc123 \
  --project-name my_project
```

# Output File

Written to: `{output_base_dir}/Sparki_SEO_Blog_Agent_V2/{project_name}/analysis_result/{task_id}_analysis.json`

```json
{
  "success": true,
  "analysis": { ... full Gemini output ... },
  "frame_timestamps": [0.0, 3.5, 8.2, ...],
  "cover_image_timestamps": [2.1, 15.3, 28.7, 41.2],
  "error": null,
  "task_id": "abc123",
  "timestamp": "2026-05-26T12:00:00Z"
}
```

# Test Cases

| Platform | Notes |
|----------|-------|
| TikTok | Full pipeline, check hook_opening extracted correctly |
| Instagram | Verify cover_image_timestamps count = 4-5 |
| YouTube | Verify timestamps clipped to video duration |