# StoragePaths API Reference

Path construction utility for consistent local/GCS paths.

## Base Prefix

```
Local:  {data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/
GCS:    gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/
```

## Methods

### local_base(data_root, project_name) → Path

```python
StoragePaths.local_base("data", "my_project")
# → Path("data/Sparki_SEO_Blog_Agent_V2/my_project")
```

### gcs_base(bucket_name, project_name) → str

```python
StoragePaths.gcs_base("my-bucket", "my_project")
# → "gs://my-bucket/Sparki_SEO_Blog_Agent_V2/my_project"
```

### Video Paths

```python
StoragePaths.local_video_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/raw/{task_id}.mp4

StoragePaths.gcs_video_path(bucket, project_name, task_id)
# → gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project}/videos/{task_id}.mp4
```

### Metadata Paths

```python
StoragePaths.local_metadata_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/metadata/{task_id}_meta.json
```

### Analysis Paths

```python
StoragePaths.local_analysis_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/analysis/{task_id}_analysis.json
```

### Frame Paths

```python
StoragePaths.local_frames_dir(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}

StoragePaths.local_frame_path(data_root, project_name, task_id, timestamp)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}/frame_HH-MM-SS.jpg
# Naming: frame_{HH-MM-SS}.jpg (seconds only, no milliseconds in this method)
```

### Article Paths

```python
StoragePaths.local_article_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/articles/{task_id}_article.md
```

### QC Paths

```python
StoragePaths.local_qc_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/qc/{task_id}_qc.json
```

### Log Paths

```python
StoragePaths.local_log_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/logs/{task_id}.log

StoragePaths.local_error_log_path(data_root, project_name, task_id)
# → {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/logs/{task_id}_error.log
```

### Helpers

```python
StoragePaths._format_timestamp(seconds)
# → "HH-MM-SS" (e.g., 3725.5 → "01-02-05")

StoragePaths.ensure_dirs(path)
# → Creates parent directories if missing
```
