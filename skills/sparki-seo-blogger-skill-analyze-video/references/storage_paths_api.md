# StoragePaths API Reference

Base prefix: `Sparki_SEO_Blog_Agent_V2`

Local base: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}`
GCS base: `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}`

## Methods

### local_base(data_root: str, project_name: str) -> Path
Returns local base directory path.

### gcs_base(bucket_name: str, project_name: str) -> str
Returns GCS base URI.

### local_video_path(data_root, project_name, task_id) -> Path
`raw/{task_id}.mp4`

### gcs_video_path(bucket_name, project_name, task_id) -> str
`/videos/{task_id}.mp4`

### local_metadata_path(data_root, project_name, task_id) -> Path
`metadata/{task_id}_meta.json`

### local_analysis_path(data_root, project_name, task_id) -> Path
`analysis/{task_id}_analysis.json`

### local_frames_dir(data_root, project_name, task_id) -> Path
`frames/{task_id}/`

### gcs_frames_dir(bucket_name, project_name, task_id) -> str
`/frames/{task_id}`

### local_frame_path(data_root, project_name, task_id, timestamp: float) -> Path
`frames/{task_id}/frame_{HH-MM-SS}.jpg`

### gcs_frame_path(bucket_name, project_name, task_id, timestamp: float) -> str
`/frames/{task_id}/frame_{HH-MM-SS}.jpg`

### local_article_path(data_root, project_name, task_id) -> Path
`articles/{task_id}_article.md`

### gcs_article_path(bucket_name, project_name, task_id) -> str
`/articles/{task_id}.md`

### local_qc_path(data_root, project_name, task_id) -> Path
`qc/{task_id}_qc.json`

### local_log_path(data_root, project_name, task_id) -> Path
`logs/{task_id}.log`

### local_error_log_path(data_root, project_name, task_id) -> Path
`logs/{task_id}_error.log`

### _format_timestamp(seconds: float) -> str
Converts seconds to `HH-MM-SS` format.

### ensure_dirs(path: Path) -> None
Ensures parent directory exists.