# StoragePaths API Reference

## Class: `StoragePaths`

Path construction utility for consistent local/GCS paths.

**GCS prefix**: `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/`
**Local prefix**: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/`

---

## Path Methods

### Article paths

```python
StoragePaths.local_article_path(data_root: str, project_name: str, task_id: str) -> Path
# Returns: {data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/{task_id}_article.md

StoragePaths.gcs_article_path(bucket_name: str, project_name: str, task_id: str) -> str
# Returns: gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/{task_id}.md
```

### Base paths

```python
StoragePaths.local_base(data_root: str, project_name: str) -> Path
# Returns: {data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}
```

### QC paths

```python
StoragePaths.local_qc_path(data_root: str, project_name: str, task_id: str) -> Path
# Returns: {data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/qc/{task_id}_qc.json
```

### Log paths

```python
StoragePaths.local_log_path(data_root: str, project_name: str, task_id: str) -> Path
StoragePaths.local_error_log_path(data_root: str, project_name: str, task_id: str) -> Path
```

### Helpers

```python
StoragePaths.ensure_dirs(path: Path) -> None
# Ensures parent directory exists.
```