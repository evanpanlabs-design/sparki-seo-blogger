# Storage Paths API

Path construction utilities for consistent local/GCS paths in the Sparki SEO Blog Agent pipeline.

## Base Prefix

All paths are prefixed with: `Sparki_SEO_Blog_Agent_V2/{project_name}/`

Local root: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/`
GCS root: `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/`

## Class: `StoragePaths`

### Path Construction Methods

| Method | Returns | Notes |
|---|---|---|
| `local_base(data_root, project_name)` | `Path` | Base directory for project |
| `gcs_base(bucket_name, project_name)` | `str` | GCS base URI |
| `local_video_path(data_root, project_name, task_id)` | `Path` | `.../raw/{task_id}.mp4` |
| `gcs_video_path(bucket_name, project_name, task_id)` | `str` | `.../videos/{task_id}.mp4` |
| `local_metadata_path(data_root, project_name, task_id)` | `Path` | `.../metadata/{task_id}_meta.json` |
| `local_analysis_path(data_root, project_name, task_id)` | `Path` | `.../analysis/{task_id}_analysis.json` |
| `local_frames_dir(data_root, project_name, task_id)` | `Path` | `.../frames/{task_id}/` |
| `gcs_frames_dir(bucket_name, project_name, task_id)` | `str` | `.../frames/{task_id}/` |
| `local_frame_path(data_root, project_name, task_id, timestamp)` | `Path` | `.../frames/{task_id}/frame_HH-MM-SS.jpg` |
| `local_article_path(data_root, project_name, task_id)` | `Path` | `.../articles/{task_id}_article.md` |
| `gcs_article_path(bucket_name, project_name, task_id)` | `str` | `.../articles/{task_id}.md` |
| `local_qc_path(data_root, project_name, task_id)` | `Path` | `.../qc/{task_id}_qc.json` |
| `local_log_path(data_root, project_name, task_id)` | `Path` | `.../logs/{task_id}.log` |
| `local_error_log_path(data_root, project_name, task_id)` | `Path` | `.../logs/{task_id}_error.log` |
| `ensure_dirs(path)` | `None` | Creates `path.parent` if needed |

### Timestamp Format

`StoragePaths._format_timestamp(seconds)` converts a float to `HH-MM-SS` string (e.g. `90.5` → `"00-01-30"`).

Frame filenames use this format: `frame_{HH-MM-SS}.jpg`

### Usage Example

```python
from src.storage.storage_paths import StoragePaths

frames_dir = StoragePaths.local_frames_dir("data", "my_project", "task_001")
# → Path("data/Sparki_SEO_Blog_Agent_V2/my_project/frames/task_001")

cover_path = frames_dir / "cover_task_001.jpg"
# → Path("data/Sparki_SEO_Blog_Agent_V2/my_project/frames/task_001/cover_task_001.jpg")
```

## Article Directory for Temp Files

When publishing, temp markdown files are written to:
```
{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/_temp_{task_id}_publish.md
```

This is an implementation detail of the publish step; the `StoragePaths` class does not have a dedicated method for this — it is constructed inline in `contentful_publisher.py`.