# PipelineState Schema Reference

Relevant fields from `PipelineState` (TypedDict) used by this skill.

---

## Relevant Fields

```python
class PipelineState(TypedDict):
    # Task info
    task_id: str
    project_name: str

    # Video
    video_url: str
    video_local_path: str      # Set by this skill after download
    video_gcs_path: str        # Set by this skill after GCS upload

    # Logs
    logs: list[str]             # Append progress/error messages here
```

---

## Output Mapping

After successful execution, the skill writes these into the shared state:

| State Field | Source |
|------------|--------|
| `video_local_path` | `VideoDownloaderOutput.local_video_path` |
| `video_gcs_path` | `VideoDownloaderOutput.gcs_video_path` |
| `logs` | Progress messages appended to existing list |
