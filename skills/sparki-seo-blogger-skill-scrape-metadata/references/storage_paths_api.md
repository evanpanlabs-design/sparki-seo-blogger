# StoragePaths API — Inlined Reference

StoragePaths constructs consistent local and GCS paths for the Sparki SEO Blog Agent V2 pipeline.

**Local base**: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/`
**GCS base**: `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/`

---

## Constants

```python
BASE_PREFIX: ClassVar[str] = "Sparki_SEO_Blog_Agent_V2"
```

---

## Local Path Methods

### `StoragePaths.local_base(data_root: str, project_name: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/
```
Base directory for all project artifacts.

---

### `StoragePaths.local_metadata_path(data_root: str, project_name: str, task_id: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/metadata/{task_id}_meta.json
```
Location of the metadata JSON result.

> **Note**: The skill uses a sibling path `metadata_result/` instead (aligned with the skill spec output path):
> ```
> data_root/Sparki_SEO_Blog_Agent_V2/project_name/metadata_result/{task_id}_meta.json
> ```
> Both are functionally equivalent — `metadata_result/` is the skill's canonical output directory.

---

### `StoragePaths.local_video_path(data_root: str, project_name: str, task_id: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/raw/{task_id}.mp4
```

---

### `StoragePaths.local_frames_dir(data_root: str, project_name: str, task_id: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/frames/{task_id}/
```

---

### `StoragePaths.local_article_path(data_root: str, project_name: str, task_id: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/articles/{task_id}_article.md
```

---

### `StoragePaths.local_qc_path(data_root: str, project_name: str, task_id: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/qc/{task_id}_qc.json
```

---

### `StoragePaths.local_log_path(data_root: str, project_name: str, task_id: str) -> Path`
```
data_root/Sparki_SEO_Blog_Agent_V2/project_name/logs/{task_id}.log
```

---

## GCS Path Methods

### `StoragePaths.gcs_base(bucket_name: str, project_name: str) -> str`
```
gs://bucket/Sparki_SEO_Blog_Agent_V2/project_name/
```

### `StoragePaths.gcs_video_path(bucket_name: str, project_name: str, task_id: str) -> str`
```
gs://bucket/Sparki_SEO_Blog_Agent_V2/project_name/videos/{task_id}.mp4
```

### `StoragePaths.gcs_frames_dir(bucket_name: str, project_name: str, task_id: str) -> str`
```
gs://bucket/Sparki_SEO_Blog_Agent_V2/project_name/frames/{task_id}
```

---

## Key Methods Used by metadata_scraper

```python
# Used in skill for output path construction (inlined, no import needed):
def _local_base(data_root: str, project_name: str) -> Path:
    return Path(data_root) / "Sparki_SEO_Blog_Agent_V2" / project_name

def _metadata_result_dir(data_root: str, project_name: str) -> Path:
    return _local_base(data_root, project_name) / "metadata_result"
```

## Timestamp Formatting

```python
@staticmethod
def _format_timestamp(seconds: float) -> str:
    """Convert seconds to HH-MM-SS format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}-{minutes:02d}-{secs:02d}"
    # e.g. 3723.5 -> "01-02-03"
```
