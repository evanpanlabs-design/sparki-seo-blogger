# State Schema

Type definitions for the LangGraph pipeline state. All nodes import from this module to ensure consistency.

## TypedDict Schemas

### `VideoMetadata`
```python
{
    "video_id": str,
    "video_title": str,
    "video_description": str,
    "video_duration": float,
    "video_thumbnail_url": str,
    "video_url": str,          # Original URL (e.g. Instagram post)
    "published_at": str,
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
    "following": int,
}
```

### `KeyMoment`
```python
{
    "timestamp": float,
    "description": str,
    "importance": "high" | "medium" | "low",
    "reason": str,
}
```

### `VideoAnalysisResult`
```python
{
    "narrative_structure": str,
    "key_moments": list[KeyMoment],
    "subtitle_summary": str,
    "music_description": str,
    "visual_highlights": list[str],
    "rhythm_analysis": str,
    "pacing_notes": str,
    "recommended_timestamps": list[float],
    "extracted_keywords": list[str],
    "raw_analysis": str,
}
```

### `Issue`
```python
{
    "location": str,
    "original": str,
    "problem": str,
    "suggestion": str,
    "revised": str | None,
}
```

### `DimensionResult`
```python
{
    "dimension": str,
    "score": float,
    "issues": list[Issue],
    "suggestions": list[str],
}
```

### `QCResult`
```python
{
    "passed": bool,
    "overall_score": float,
    "dimensions": list[DimensionResult],
    "checked_at": str,
}
```

### `PipelineState` (main state object)
```python
{
    # Task info
    "task_id": str,
    "project_name": str,
    "status": "pending" | "running" | "done" | "failed" | "retry",

    # Video
    "video_url": str,
    "video_local_path": str,
    "video_gcs_path": str,

    # Metadata
    "video_metadata": VideoMetadata,

    # Analysis
    "analysis_result": VideoAnalysisResult,
    "frame_timestamps": list[float],

    # Frames
    "frame_local_paths": list[str],
    "frame_gcs_paths": list[str],

    # Article
    "article_markdown": str,
    "article_word_count": int,

    # QC & Revision
    "qc_result": QCResult | None,
    "qc_attempts": int,
    "qc_passed": bool,
    "revision_needed": bool,

    # Publish
    "cms_draft_url": str,

    # Logs
    "logs": list[str],
    "errors": list[str],
}
```

## Publish Stage Contract

The `publish` node reads `article_markdown` from `PipelineState` and writes:
- `cms_draft_url` — the Contentful draft entry URL
- `status` — updated to `"done"` or `"failed"`

Stage file written to: `pipeline_status/{task_id}_publish.json`