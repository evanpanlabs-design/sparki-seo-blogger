---
name: sparki-seo-blogger-skill-write-article
description: Extracts key frames from video using ffmpeg and generates SEO blog article using Gemini. Trigger after video analysis completes. Outputs article markdown and frame image paths.
compatibility: python>=3.10, ffmpeg, google-genai
---

# Overview

This skill extracts key frames from a video using ffmpeg (main frames + triplet images + cover image) and generates a polished SEO blog article using Gemini 2.5 Flash. It is triggered after video analysis completes and outputs article markdown along with frame image paths.

# Input/Output Schemas

## ArticleWriterInput

```python
{
    "metadata_json_path": str,           # Path to metadata JSON from metadata_scraper
    "analysis_json_path": str,            # Path to analysis JSON from video_analyzer
    "frame_timestamps": list[float],    # List of anchor timestamps (seconds)
    "cover_image_timestamps": list[float],  # List of timestamps for cover image frames
    "seo_keywords": list[str],           # SEO keywords for article
    "project_name": str = "default",
    "output_base_dir": str = "data",
    "task_id": str
}
```

## ArticleWriterOutput

```python
{
    "success": bool,
    "article_markdown": str,
    "word_count": int,
    "frame_paths": list[str],           # List of extracted frame paths
    "error": str | None,
    "task_id": str,
    "timestamp": str                    # ISO 8601 UTC timestamp
}
```

## Output Files

- JSON result: `data/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/{task_id}_article.json`
- Markdown: `data/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/{task_id}_article.md`
- Frames dir: `data/Sparki_SEO_Blog_Agent_V2/{project_name}/frames/{task_id}/`

# Core Logic

## Step 1 — Frame Extraction (scripts/frame_extractor.py)

Run frame extractor CLI:

```bash
python scripts/frame_extractor.py \
  --video-local-path <path> \
  --task-id <id> \
  --project-name <name> \
  --frame-timestamps '<json_list>' \
  --cover-timestamps '<json_list>'
```

Frame extractor produces:
- **Main frames**: 7 per anchor (ts-1.5s to ts+1.5s), named `frame_HH-MM-SS-mmm.jpg`
- **Triplet images**: anchor-0.5s, anchor, anchor+0.5s horizontally stacked, named `triplet_{idx}_{anchor}s.jpg`
- **Cover image**: 3 cover timestamps horizontally stacked, named `cover_{task_id}.jpg`
- Output dir: `{data_root}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}/`

## Step 2 — Article Generation (Gemini)

Load `metadata_json_path` and `analysis_json_path`, then call Gemini with prompt from `assets/prompts/blog_write.txt`.

Prompt variables:
- `Creator` — author_name from metadata
- `Followers` — formatted follower count
- `VIDEO_URL_MARKER` — always `[VIDEO_URL]` (LLM must not fill this)
- `video_stats_str` — "Views: X, Likes: Y, Comments: Z"
- `seo_keywords` — comma-separated from input
- `analysis_result` — JSON of video analysis
- `frame_info` — list of available frame filenames
- `cover_image` — cover image filename if available

## Step 3 — Post-processing

After Gemini returns markdown:

1. **Strip code fences** — remove ```yaml or ``` wrappers
2. **Fix [VIDEO_URL] marker** — replace with actual video_url from metadata (see references/article_writer_logic.md)
3. **Fix image paths** — replace `frames/frame_` → `../frames/{task_id}/frame_` and `frames/triplet_` → `../frames/{task_id}/triplet_`
4. **Remove duplicate cover** — remove any extra `![Cover Image](...)` or `![...stitched...]` lines
5. **Insert cover at top** — after YAML closing `---`, before H1 title
6. **Remove post-table images** — strip any images appearing after the last `---` of the How to Replicate table

## Article Markdown Front Matter

```yaml
---
seoTitle: "How to [verb] [content type] Like @creator | Sparki Guide"
seoDescription: "A compelling 150-character summary for search engines."
slug: "xxxx-xxxx-xxxx-xxx"
excerpt: "A brief excerpt from the article (1-2 sentences)."
author: "Sparki Team"
seoKeywords: "keyword1, keyword2, keyword3"
category: "Clone Edit Viral Videos"
---
```

Fields: title, seoTitle, seoDescription, slug, excerpt, author, publishDate, category, tags, seoKeywords.

# Parameterization

| Parameter | Default | Description |
|-----------|---------|-------------|
| `frame_timestamps` | required | Anchor timestamps for frame extraction |
| `cover_image_timestamps` | `[]` | Timestamps for cover image (falls back to regular frames) |
| `seo_keywords` | `[]` | 3-5 comma-separated SEO keywords |
| `project_name` | `"default"` | Project folder name |
| `output_base_dir` | `"data"` | Root data directory |

# Test Cases

1. **Happy path** — all inputs valid, frames extracted, article generated (1200-1500 words), URL marker replaced
2. **No frames extracted** — video is very short, ffmpeg fails, article still generated with warning
3. **No cover timestamps** — falls back to using first 4 regular frames for cover
4. **[VIDEO_URL] not in output** — Strategy 2 fires, replaces entire `\*\*Video URL:\*\*` line
5. **Missing metadata/analysis** — raises ValueError, error captured in result JSON
6. **Gemini returns code fences** — strips ```yaml and ``` wrappers correctly
7. **Image paths in markdown** — all `frames/frame_` and `frames/triplet_` rewritten to `../frames/{task_id}/`
