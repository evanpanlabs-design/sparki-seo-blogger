# StoragePaths API Reference

Inline implementation used by this skill. Do NOT import from `src.storage`.

---

## `local_base(data_root: str, project_name: str) -> Path`

Returns the local base directory for a project.

```python
BASE_PREFIX = "Sparki_SEO_Blog_Agent_V2"

def local_base(data_root: str, project_name: str) -> Path:
    return Path(data_root) / BASE_PREFIX / project_name
```

---

## `gcs_base(bucket_name: str, project_name: str) -> str`

Returns the GCS base URI for a project.

```python
def gcs_base(bucket_name: str, project_name: str) -> str:
    return f"gs://{bucket_name}/{BASE_PREFIX}/{project_name}"
```

---

## `local_video_path(data_root: str, project_name: str, task_id: str) -> Path`

Returns the local path where the downloaded video is stored.

```python
def local_video_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "raw" / f"{task_id}.mp4"
```

---

## `gcs_video_path(bucket_name: str, project_name: str, task_id: str) -> str`

Returns the GCS URI for the uploaded video.

```python
def gcs_video_path(bucket_name: str, project_name: str, task_id: str) -> str:
    return f"{gcs_base(bucket_name, project_name)}/videos/{task_id}.mp4"
```

---

## `ensure_dirs(path: Path) -> None`

Ensures the parent directory of the given path exists (mkdir -p).

```python
def ensure_dirs(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
```
