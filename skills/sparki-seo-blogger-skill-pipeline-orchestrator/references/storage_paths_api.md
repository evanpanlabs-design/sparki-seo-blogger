# Storage Paths API

Storage paths for Sparki SEO Blog Agent V2. Local prefix: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/`. GCS prefix: `gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project_name}/`.

All paths are constructed via the `StoragePaths` class in `src/storage/storage_paths.py`.

---

## StoragePaths

```python
class StoragePaths:
    BASE_PREFIX: ClassVar[str] = "Sparki_SEO_Blog_Agent_V2"
```

---

### Base Paths

**`StoragePaths.local_base(data_root, project_name) → Path`**
Local root for a project.

**`StoragePaths.gcs_base(bucket_name, project_name) → str`**
GCS root URI for a project.

---

### Video Paths

**`StoragePaths.local_video_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/raw/{task_id}.mp4`

**`StoragePaths.gcs_video_path(bucket_name, project_name, task_id) → str`**
`gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project}/videos/{task_id}.mp4`

---

### Metadata Paths

**`StoragePaths.local_metadata_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/metadata_result/{task_id}_meta.json`

Note: NodeDataContracts.md uses `metadata_result/` as the directory name.

---

### Analysis Paths

**`StoragePaths.local_analysis_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/analysis_result/{task_id}_analysis.json`

---

### Frame Paths

**`StoragePaths.local_frames_dir(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}/`

**`StoragePaths.gcs_frames_dir(bucket_name, project_name, task_id) → str`**
`gs://{bucket}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}`

**`StoragePaths.local_frame_path(data_root, project_name, task_id, timestamp) → Path`**
Frame file path with `HH-MM-SS` timestamp: `.../frames/{task_id}/frame_HH-MM-SS.jpg`

**`StoragePaths.gcs_frame_path(bucket_name, project_name, task_id, timestamp) → str`**
GCS frame path with `HH-MM-SS` timestamp.

---

### Article Paths

**`StoragePaths.local_article_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/articles/{task_id}_article.md`

---

### QC Paths

**`StoragePaths.local_qc_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/qc/{task_id}_qc.json`

---

### Log Paths

**`StoragePaths.local_log_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/logs/{task_id}.log`

**`StoragePaths.local_error_log_path(data_root, project_name, task_id) → Path`**
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/logs/{task_id}_error.log`

---

### Pipeline Status Paths

Pipeline status JSONs are stored at:
`{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/pipeline_status/{task_id}_{stage}.json`

Stage names: `download`, `scrape_metadata`, `analyze`, `write_article`, `qc_check`, `rewrite`, `publish`, `done`.

---

### Helpers

**`StoragePaths._format_timestamp(seconds) → str`**
Converts seconds to `HH-MM-SS` format.

**`StoragePaths.ensure_dirs(path) → None`**
Ensures parent directory exists (`mkdir -p`). Returns nothing.

---

## Directory Structure

```
data/Sparki_SEO_Blog_Agent_V2/{project}/
├── raw/                          # Original video
│   └── {task_id}.mp4
├── metadata_result/               # Video + creator metadata
│   └── {task_id}_meta.json
├── analysis_result/               # Gemini analysis output
│   └── {task_id}_analysis.json
├── frames/{task_id}/             # Extracted frames
│   ├── frame_HH-MM-SS.jpg
│   └── cover_{task_id}.jpg
├── articles/                     # Blog article markdown
│   └── {task_id}_article.md
├── qc/                          # QC results
│   └── {task_id}_qc.json
├── logs/                         # Task logs
│   └── {task_id}.log
└── pipeline_status/              # Per-stage result JSONs
    ├── {task_id}_download.json
    ├── {task_id}_scrape_metadata.json
    ├── {task_id}_analyze.json
    ├── {task_id}_write_article.json
    ├── {task_id}_qc_check.json
    ├── {task_id}_rewrite.json
    ├── {task_id}_publish.json
    └── {task_id}_done.json
```