# State Schema Reference

## VideoMetadata

```python
{
    "video_id": str,
    "video_title": str,
    "video_description": str,
    "video_duration": float,
    "video_thumbnail_url": str,
    "video_url": str,          # Original video URL (e.g., https://www.instagram.com/p/XXX/)
    "published_at": str,
    "author_id": str,
    "author_name": str,
    "author_url": str,         # Creator's profile URL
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

## KeyMoment

```python
{
    "timestamp": float,
    "description": str,
    "importance": str,         # "high" | "medium" | "low"
    "reason": str,
}
```

## VideoAnalysisResult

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

## PipelineState (main state object)

```python
{
    "task_id": str,
    "project_name": str,
    "status": str,             # "pending" | "running" | "done" | "failed" | "retry"
    "video_url": str,
    "video_local_path": str,
    "video_gcs_path": str,
    "video_metadata": VideoMetadata,
    "analysis_result": VideoAnalysisResult,
    "frame_timestamps": list[float],
    "frame_local_paths": list[str],
    "frame_gcs_paths": list[str],
    "article_markdown": str,
    "article_word_count": int,
    "qc_result": QCResult | None,
    "qc_attempts": int,
    "qc_passed": bool,
    "revision_needed": bool,
    "cms_draft_url": str,
    "logs": list[str],
    "errors": list[str],
    "progress_callback": Callable[[float, str, str], None] | None,
}
```

## QCResult

```python
{
    "passed": bool,
    "overall_score": float,
    "dimensions": list[DimensionResult],
    "checked_at": str,
}
```

## DimensionResult

```python
{
    "dimension": str,
    "score": float,
    "issues": list[Issue],
    "suggestions": list[str],
}
```

## Issue

```python
{
    "location": str,
    "original": str,
    "problem": str,
    "suggestion": str,
    "revised": str | None,
}
```
