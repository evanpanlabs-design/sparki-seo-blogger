# State Schema Reference

## PipelineState

Main state object passed through all LangGraph nodes.

### Task Info
| Field | Type | Description |
|-------|------|-------------|
| `task_id` | `str` | Unique task identifier |
| `project_name` | `str` | Project name |
| `status` | `str` | `pending` \| `running` \| `done` \| `failed` \| `retry` |

### Video
| Field | Type | Description |
|-------|------|-------------|
| `video_url` | `str` | Original video URL |
| `video_local_path` | `str` | Local video file path |
| `video_gcs_path` | `str` | GCS video path |

### Metadata
| Field | Type | Description |
|-------|------|-------------|
| `video_metadata` | `VideoMetadata` | See below |

### Analysis
| Field | Type | Description |
|-------|------|-------------|
| `analysis_result` | `VideoAnalysisResult` | Full analysis result |
| `frame_timestamps` | `list[float]` | Extracted frame timestamps |

### Frames
| Field | Type | Description |
|-------|------|-------------|
| `frame_local_paths` | `list[str]` | Local frame file paths |
| `frame_gcs_paths` | `list[str]` | GCS frame paths |

### Article
| Field | Type | Description |
|-------|------|-------------|
| `article_markdown` | `str` | Generated article in markdown |
| `article_word_count` | `int` | Word count of article |

### QC & Revision
| Field | Type | Description |
|-------|------|-------------|
| `qc_result` | `QCResult \| None` | Quality check result |
| `qc_attempts` | `int` | Number of QC attempts |
| `qc_passed` | `bool` | Whether QC passed |
| `revision_needed` | `bool` | Whether revision is needed |

### Publish
| Field | Type | Description |
|-------|------|-------------|
| `cms_draft_url` | `str` | CMS draft URL |

### Logs
| Field | Type | Description |
|-------|------|-------------|
| `logs` | `list[str]` | Log messages |
| `errors` | `list[str]` | Error messages |

## VideoMetadata

| Field | Type |
|-------|------|
| `video_id` | `str` |
| `video_title` | `str` |
| `video_description` | `str` |
| `video_duration` | `float` |
| `video_thumbnail_url` | `str` |
| `video_url` | `str` |
| `published_at` | `str` |
| `author_id` | `str` |
| `author_name` | `str` |
| `author_url` | `str` |
| `author_avatar_url` | `str` |
| `likes` | `int` |
| `views` | `int` |
| `saves` | `int` |
| `shares` | `int` |
| `comments` | `int` |
| `followers` | `int` |
| `following` | `int` |

## VideoAnalysisResult

| Field | Type |
|-------|------|
| `narrative_structure` | `str` |
| `key_moments` | `list[KeyMoment]` |
| `subtitle_summary` | `str` |
| `music_description` | `str` |
| `visual_highlights` | `list[str]` |
| `rhythm_analysis` | `str` |
| `pacing_notes` | `str` |
| `recommended_timestamps` | `list[float]` |
| `extracted_keywords` | `list[str]` |
| `raw_analysis` | `str` |

## KeyMoment

| Field | Type |
|-------|------|
| `timestamp` | `float` |
| `description` | `str` |
| `importance` | `str` (`high` \| `medium` \| `low`) |
| `reason` | `str` |

## QCResult

| Field | Type |
|-------|------|
| `passed` | `bool` |
| `overall_score` | `float` |
| `dimensions` | `list[DimensionResult]` |
| `checked_at` | `str` |

## DimensionResult

| Field | Type |
|-------|------|
| `dimension` | `str` |
| `score` | `float` |
| `issues` | `list[Issue]` |
| `suggestions` | `list[str]` |

## Issue

| Field | Type |
|-------|------|
| `location` | `str` |
| `original` | `str` |
| `problem` | `str` |
| `suggestion` | `str` |
| `revised` | `str \| None` |