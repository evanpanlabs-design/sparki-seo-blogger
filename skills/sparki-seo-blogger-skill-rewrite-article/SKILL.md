---
name: sparki-seo-blogger-skill-rewrite-article
description: Rewrites blog articles based on QC feedback using Gemini LLM. Trigger when QC check fails with fixable issues. Applies targeted revisions and preserves article structure.
compatibility: python>=3.10, google-genai
---

# Overview

Rewrites blog articles based on QC feedback by calling Gemini LLM with all QC issues flattened into a single list. The skill preserves YAML frontmatter, image paths, and table formatting while applying targeted fixes.

# Input/Output Schemas

## ArticleRewriterInput

```python
{
    "article_markdown": str,      # Raw article markdown or file path
    "qc_result": dict,            # QCResult from state_schema
    "project_name": str,          # e.g. "test_instagram"
    "task_id": str                # Unique task identifier
}
```

## ArticleRewriterOutput

```python
{
    "success": bool,
    "revised_article": str | None,
    "revisions_applied": list[str],
    "error": str | None
}
```

# Core Logic

1. Flatten all `Issue` entries from all `DimensionResult` entries in QC result into a single list
2. Build optimized revision prompt with CRITICAL output format rules
3. Call `gemini-2.5-flash` (temperature=0.3, max_output_tokens=8192)
4. Post-process output: strip fences, strip stray chars, ensure frontmatter closed
5. On LLM failure: fall back to `_simple_rewrite()` (rule-based string replacement)
6. Write revised article to `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/{task_id}_article.md`
7. Write revision report to `{data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/articles/{task_id}_revision_report.json`

# Parameterization

- `DATA_ROOT`: defaults to `"data"`, configurable via env var `DATA_ROOT`
- `GEMINI_MODEL`: defaults to `"gemini-2.5-flash"`
- Project name and task ID come from QC context

# Test Cases

1. QC result with `passed: true` -> returns original article unchanged
2. QC result with empty `dimensions` -> returns original article unchanged
3. LLM call succeeds -> applies revisions, saves article + report
4. LLM call fails with network error -> falls back to `_simple_rewrite`
5. LLM output wrapped in ```yaml fences -> fences stripped
6. LLM output has stray chars before `---` -> stripped
7. Frontmatter not closed -> repaired
8. Table "How Sparki Replicate" column -> enforced "Replicate by..." prefix