---
name: sparki-seo-blogger-skill-scrape-metadata
description: Extracts video metadata (title, duration, author, stats) and creator info (followers, avatar) from TikTok/Instagram/YouTube. Trigger after video download completes.
compatibility: python>=3.10, yt-dlp, playwright
---

# Overview

Extracts comprehensive video and creator metadata from TikTok, Instagram, and YouTube Shorts URLs using a two-stage pipeline:

1. **yt-dlp** — extracts video/author metadata (title, duration, views, likes, comments, etc.)
2. **Playwright** — scrapes creator homepage for follower/following counts and avatar (failures are warnings only)

Output is written as JSON to `{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/metadata_result/{task_id}_meta.json`.

---

# Input/Output Schemas

## MetadataScraperInput

```python
class MetadataScraperInput(TypedDict):
    video_url: str          # Required. Video URL (TikTok/Instagram/YouTube Shorts)
    task_id: str            # Required. Unique task identifier
    project_name: str = "default"   # Project subdirectory name
    output_base_dir: str = "data"    # Root data directory
```

## MetadataScraperOutput

```python
class MetadataScraperOutput(TypedDict):
    success: bool
    metadata: VideoMetadata | None
    error: str | None
```

## VideoMetadata

```python
class VideoMetadata(TypedDict):
    platform: str              # "tiktok" | "instagram" | "youtube"
    video_id: str
    video_title: str
    video_description: str
    video_duration: float      # Seconds
    video_thumbnail_url: str
    video_url: str             # Original video URL
    published_at: str           # ISO date string "YYYY-MM-DD"
    author_id: str
    author_name: str
    author_url: str            # Creator profile URL
    author_avatar_url: str
    likes: int
    views: int
    saves: int
    shares: int
    comments: int
    followers: int
    following: int
```

## CLI Usage

```bash
python scripts/metadata_scraper.py \
    --video-url "https://www.tiktok.com/@urmom_sushi/video/7619575805584117014" \
    --task-id "abc123" \
    --project-name "my-project"
```

---

# Core Logic

## Stage 1 — Platform Detection

`_detect_platform(url)` classifies the URL:

| URL pattern | Platform |
|---|---|
| `tiktok.com/*` | `tiktok` |
| `instagram.com/*` | `instagram` |
| `youtube.com/shorts/*` or `youtu.be/*` | `youtube` |

## Stage 2 — yt-dlp Extraction

- Runs `yt_dlp.YoutubeDL` with `quiet=True, extract_flat=False`
- Extracts all standard video/author fields
- Engagement counters (-1 or missing → 0)

## Stage 3 — Playwright Profile Scraping

Platform-specific scraping for additional creator stats:

**TikTok**: Visits `author_url` profile page, extracts follower/following via XPath, avatar img.

**Instagram**: Visits `author_url` profile page, parses `og:description` meta tag, `<header><ul><li>` stats, avatar img.

**YouTube Shorts**: Visits video page to find channel link via XPath, then visits channel page for subscriber count.

All Playwright failures are **warnings only** — the result JSON still returns with `success=true` if yt-dlp succeeded.

## Stage 4 — JSON Write

Output path: `{output_base_dir}/Sparki_SEO_Blog_Agent_V2/{project_name}/metadata_result/{task_id}_meta.json`

---

# Parameterization

| Parameter | Default | Notes |
|---|---|---|
| `--video-url` | Required | Must be TikTok, Instagram, or YouTube Shorts URL |
| `--task-id` | Required | Used in output filename |
| `--project-name` | `"default"` | Subdirectory under `Sparki_SEO_Blog_Agent_V2/` |
| `--output-base-dir` | `"data"` | Root data directory |

---

# Test Cases

| Platform | URL | Expected fields |
|---|---|---|
| TikTok | `https://www.tiktok.com/@urmom_sushi/video/7619575805584117014` | platform=tiktok, followers>0 |
| Instagram | `https://www.instagram.com/reels/DWwVuBJiukt/` | platform=instagram, followers>0 |
| YouTube Shorts | `https://www.youtube.com/shorts/xyz` | platform=youtube, followers>0 |
