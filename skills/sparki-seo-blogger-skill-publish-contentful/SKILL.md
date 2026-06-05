---
name: sparki-seo-blogger-skill-publish-contentful
description: Publishes blog articles to Contentful CMS as Draft entries. Uploads images as Assets, sets coverImage, creates Entry. Trigger when QC passed or max rewrites reached.
compatibility: python>=3.10, requests
required_external_dependency: E:/2027_GET_A_JOB/Get_An_AI_Job/视界Sparki/09_ContentfulAuto/contentful_publish.py
---

# Overview

This skill publishes a finished blog article (markdown) to Contentful CMS as a Draft entry. It handles image uploads, cover image assignment, and entry creation via the Contentful CMA API.

**Trigger conditions:**
- QC passed (`qc_passed == true`)
- Max rewrite attempts reached (`qc_attempts >= max_retries`)

**Required inputs:** `article_markdown`, `metadata-json`, `task-id`, `project-name`, Contentful credentials.

**Output:** `{success, article_id, cms_draft_url, error}`

---

# Input/Output Schemas

## Input (CLI arguments)

| Argument | Type | Description |
|---|---|---|
| `--article-markdown` | `str` | Path to `.md` file or raw markdown string |
| `--metadata-json` | `str` | Path to pipeline state JSON (must contain `task_id`, `project_name`) |
| `--task-id` | `str` | Unique task identifier |
| `--project-name` | `str` | Project name (determines storage subdirectory) |
| `--contentful-space-id` | `str` | Contentful space ID |
| `--contentful-token` | `str` | Contentful Management API access token |
| `--contentful-env` | `str` | Contentful environment ID (e.g. `master`) |

## Output (JSON printed to stdout)

```json
{
  "success": true,
  "article_id": "abc123xyz",
  "cms_draft_url": "https://app.contentful.com/spaces/{space}/environments/{env}/entries/abc123xyz",
  "error": null
}
```

On failure:
```json
{
  "success": false,
  "article_id": null,
  "cms_draft_url": null,
  "error": "error message"
}
```

## Stage Status File

Writes `pipeline_status/{task_id}_publish.json` with the same fields.

---

# Core Logic

1. **Parse** frontmatter from `article-markdown`; infer missing fields (title, slug, excerpt).
2. **Rewrite image paths:** bare filenames → `../frames/{task_id}/filename`; stale `../frames/` paths → `../frames/{task_id}/` with current task_id.
3. **Fix frontmatter:** ensure `title:` present; convert `seoKeywords` string to YAML array.
4. **Write temp markdown** to `{article_dir}/_temp_{task_id}_publish.md`.
5. **Call `contentful_publish.py`** subprocess — parses stdout for Entry ID and body image asset IDs.
6. **Upload cover image** via CMA API directly: upload binary → create Asset → process → publish → link to Entry.
7. **Patch Entry** with `coverImage` field via `PUT /entries/{id}`.
8. **Write stage JSON** to `pipeline_status/{task_id}_publish.json`.
9. Return `{success, article_id, cms_draft_url, error}`.

---

# Parameterization

| Parameter | Default | Notes |
|---|---|---|
| `contentful-space-id` | — | Required |
| `contentful-token` | — | Required |
| `contentful-env` | `master` | Environment name |
| Content type ID | `blogPost` | Fixed; not parameterized |
| Locale | `en-US` | Fixed |

---

# External Dependencies

## REQUIRED: contentful_publish.py

**This skill depends on an external script that is NOT in the git repository.**

Expected path:
```
E:/2027_GET_A_JOB/Get_An_AI_Job/视界Sparki/09_ContentfulAuto/contentful_publish.py
```

The skill will **warn** and fail gracefully if this script is not found at the expected path. This dependency is required for body image parsing (stdout-based asset ID extraction) and markdown-to-Slate conversion.

---

# Test Cases

| # | Scenario | Expected |
|---|---|---|
| 1 | Happy path — QC passed | `success: true`, valid `article_id`, `cms_draft_url` |
| 2 | `contentful_publish.py` not found | `success: false`, error mentions missing script |
| 3 | Cover image missing | `success: true` (entry created without coverImage) |
| 4 | Invalid metadata JSON | `success: false`, JSON parse error |
| 5 | Bare image paths in markdown | Rewritten to `../frames/{task_id}/...` before upload |