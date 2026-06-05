---
name: sparki-seo-blogger-skill-video-downloader
description: Downloads TikTok/Instagram videos via yt-dlp, uploads to GCS. Trigger when user submits a video URL for processing. Outputs local + GCS video paths.
compatibility: python>=3.10, yt-dlp, google-cloud-storage
---

# Overview

This skill downloads videos from TikTok and Instagram using `yt-dlp`, saves them to local storage, and backs them up to Google Cloud Storage (GCS). It is self-contained and runnable directly from the CLI.

# Input Schema

```python
VideoDownloaderInput(TypedDict):
    video_url: str          # TikTok or Instagram video URL
    project_name: str      # Project namespace (default: "default")
    output_base_dir: str    # Local root for data (default: "data")
    task_id: str            # Unique task identifier
```

CLI invocation:
```
python scripts/video_downloader.py --video-url <url> --task-id <id> --project-name <name>
```

# Output Schema

```python
VideoDownloaderOutput(TypedDict):
    success: bool
    local_video_path: str   # e.g. data/Sparki_SEO_Blog_Agent_V2/{project}/raw/{task_id}.mp4
    gcs_video_path: str     # e.g. gs://bucket/Sparki_SEO_Blog_Agent_V2/{project}/videos/{task_id}.mp4
    error: str | None
```

The script also writes a JSON result file to:
`{output_base_dir}/Sparki_SEO_Blog_Agent_V2/{project_name}/download_result/{task_id}_result.json`

# Core Logic

1. **Parse CLI args** — capture `video_url`, `task_id`, `project_name`, `output_base_dir`
2. **Resolve paths** — compute local and GCS paths using inline `StoragePaths`-equivalent logic
3. **Ensure directories** — `mkdir -p` on the local video's parent directory
4. **Download via yt-dlp** — format `bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best`
5. **Verify file** — confirm the downloaded file exists and record its size
6. **Upload to GCS** — via `google.cloud.storage` using bucket from config (fallback `"sparki-op-test"`)
7. **Write result JSON** — write `{task_id}_result.json` to the `download_result/` directory
8. **Return output dict** — `VideoDownloaderOutput` with `success`, `local_video_path`, `gcs_video_path`, `error`

# Parameterization

| Parameter | Default | Description |
|-----------|---------|-------------|
| `video_url` | required | Video URL to download |
| `task_id` | required | Unique task ID (UUID segment) |
| `project_name` | `"default"` | Project namespace |
| `output_base_dir` | `"data"` | Local data root |
| `gcs_bucket` | `"sparki-op-test"` | GCS bucket (reads from config or falls back) |

# Test Cases

1. **Basic TikTok download**
   ```
   python scripts/video_downloader.py --video-url "https://www.tiktok.com/@user/video/123" --task-id "abc123" --project-name "myproject"
   ```
   Expected: `success=true`, local `.mp4` at `data/Sparki_SEO_Blog_Agent_V2/myproject/raw/abc123.mp4`, GCS path set.

2. **Instagram reel download**
   ```
   python scripts/video_downloader.py --video-url "https://www.instagram.com/reels/DWwVuBJiukt/" --task-id "ig456" --project-name "ig_campaign"
   ```
   Expected: `success=true`, file stored under `data/Sparki_SEO_Blog_Agent_V2/ig_campaign/raw/ig456.mp4`.

3. **Invalid URL / network error**
   ```
   python scripts/video_downloader.py --video-url "https://www.tiktok.com/@nonexistent/video/999" --task-id "bad789" --project-name "test"
   ```
   Expected: `success=false`, `error` field contains a Chinese user-friendly message, result JSON written.
