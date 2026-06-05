# Storage Paths API Reference

## Overview

`StoragePaths` is a utility class for constructing consistent paths across local and GCS (Google Cloud Storage) file systems.

**Base Prefixes:**
- Local: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/`
- GCS: `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/`

## Class: StoragePaths

### Constants

| Name | Type | Description |
|------|------|-------------|
| `BASE_PREFIX` | `ClassVar[str]` | Base path segment: `"Sparki_SEO_Blog_Agent_V2"` |

### Methods

#### `local_base(data_root: str, project_name: str) -> Path`
Constructs the local base directory path.

```python
StoragePaths.local_base("data", "test_instagram")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram")
```

#### `gcs_base(bucket_name: str, project_name: str) -> str`
Constructs the GCS base directory path.

```python
StoragePaths.gcs_base("sparki-bucket", "test_instagram")
# Returns: "gs://sparki-bucket/Sparki_SEO_Blog_Agent_V2/test_instagram"
```

---

#### Video Paths

##### `local_video_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_video_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/raw/abc123.mp4")
```

##### `gcs_video_path(bucket_name: str, project_name: str, task_id: str) -> str`
```python
StoragePaths.gcs_video_path("sparki-bucket", "test_instagram", "abc123")
# Returns: "gs://sparki-bucket/Sparki_SEO_Blog_Agent_V2/test_instagram/videos/abc123.mp4"
```

---

#### Metadata Paths

##### `local_metadata_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_metadata_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/metadata/abc123_meta.json")
```

---

#### Analysis Paths

##### `local_analysis_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_analysis_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/analysis/abc123_analysis.json")
```

---

#### Frame Paths

##### `local_frames_dir(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_frames_dir("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/frames/abc123")
```

##### `gcs_frames_dir(bucket_name: str, project_name: str, task_id: str) -> str`
```python
StoragePaths.gcs_frames_dir("sparki-bucket", "test_instagram", "abc123")
# Returns: "gs://sparki-bucket/Sparki_SEO_Blog_Agent_V2/test_instagram/frames/abc123"
```

##### `local_frame_path(data_root: str, project_name: str, task_id: str, timestamp: float) -> Path`
Generates a frame path with `HH-MM-SS` timestamp format.

```python
StoragePaths.local_frame_path("data", "test_instagram", "abc123", 125.5)
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/frames/abc123/frame_00-02-05.jpg")
```

---

#### Article Paths

##### `local_article_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_article_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/articles/abc123_article.md")
```

##### `gcs_article_path(bucket_name: str, project_name: str, task_id: str) -> str`
```python
StoragePaths.gcs_article_path("sparki-bucket", "test_instagram", "abc123")
# Returns: "gs://sparki-bucket/Sparki_SEO_Blog_Agent_V2/test_instagram/articles/abc123.md"
```

---

#### QC Paths

##### `local_qc_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_qc_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/qc/abc123_qc.json")
```

---

#### Log Paths

##### `local_log_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_log_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/logs/abc123.log")
```

##### `local_error_log_path(data_root: str, project_name: str, task_id: str) -> Path`
```python
StoragePaths.local_error_log_path("data", "test_instagram", "abc123")
# Returns: Path("data/Sparki_SEO_Blog_Agent_V2/test_instagram/logs/abc123_error.log")
```

---

#### Helpers

##### `_format_timestamp(seconds: float) -> str`
Converts seconds to `HH-MM-SS` format.

```python
StoragePaths._format_timestamp(3725)  # 1h 2m 5s
# Returns: "01-02-05"
```

##### `ensure_dirs(path: Path) -> None`
Ensures the parent directory of the given path exists (creates if necessary).

```python
StoragePaths.ensure_dirs(Path("data/articles/my_article.md"))
# Creates: data/articles/ directory
```