# Article Writer Logic Reference

## [VIDEO_URL] Marker Replacement

LLM writes `[VIDEO_URL]` in the article body at the `**Video URL:**` line. Post-processing replaces it with the actual URL from metadata.

### Strategy 1 (primary)

Regex: `(\*\*Video URL:\*\*\s*)\[VIDEO_URL\](.*)`

Replaces `[VIDEO_URL]` marker while preserving trailing content after the marker.

```python
marker_pattern = re.compile(r"(\*\*Video URL:\*\*\s*)\[VIDEO_URL\](.*)", re.IGNORECASE)
m = marker_pattern.search(markdown)
if m:
    markdown = markdown[:m.start(1)] + f"**Video URL:** {correct_url}{m.group(2)}" + markdown[m.end(2):]
```

### Strategy 2 (fallback)

If Strategy 1 fails (LLM wrote something other than `[VIDEO_URL]`), replace the entire `**Video URL:**` line.

Regex: `(\*\*Video URL:\*\*\s*).*`

```python
line_pattern = re.compile(r"(\*\*Video URL:\*\*\s*).*", re.IGNORECASE)
lm = line_pattern.search(markdown)
if lm:
    markdown = markdown[:lm.start(1)] + f"**Video URL:** {correct_url}" + markdown[lm.end():]
```

## Image Path Fix Logic

After Gemini generates the article, image paths use generic `frames/frame_` or `frames/triplet_`. These must be rewritten to relative paths that work when the article is served.

### Rewriting Rules

| Original | Rewritten |
|----------|-----------|
| `frames/frame_` | `../frames/{task_id}/frame_` |
| `frames/triplet_` | `../frames/{task_id}/triplet_` |

### Code

```python
if task_id:
    if frame_paths:
        article_markdown = article_markdown.replace(
            "frames/frame_",
            f"../frames/{task_id}/frame_"
        )
    if triplet_paths:
        article_markdown = article_markdown.replace(
            "frames/triplet_",
            f"../frames/{task_id}/triplet_"
        )
```

## Cover Image Insertion

1. Remove any duplicate cover image descriptions Gemini may have added
2. Insert cover at top of article (after YAML closing `---`, before H1 title)

```python
# Remove duplicate cover descriptions
article_markdown = re.sub(r'!\[Cover Image\]\([^)]+\)\n?', '', article_markdown, count=1)
article_markdown = re.sub(r'!\[[^\]]*stitched[^\]]*\]\([^)]+\)\n?', '', article_markdown, count=1)

# Insert cover at top
if cover_image_path:
    cover_filename = Path(cover_image_path).name
    cover_markdown = f"![Cover Image](../frames/{task_id}/{cover_filename})\n\n"
    yaml_end = article_markdown.find("---", 4)  # Find closing ---
    if yaml_end > 0:
        yaml_end = article_markdown.find("\n", yaml_end + 3)
        if yaml_end > 0:
            article_markdown = article_markdown[:yaml_end + 1] + cover_markdown + article_markdown[yaml_end + 1:]
```

## Post-Table Image Removal

Remove any images appearing after the last `---` of the "How to Replicate" table.

```python
last_dash = article_markdown.rfind("---")
if last_dash > 0:
    after_table = article_markdown[last_dash:]
    if "](.." in after_table:
        article_markdown = article_markdown[:last_dash] + re.sub(r'!\[[^\]]*\]\([^)]+\)', '', after_table)
```

## Code Fence Stripping

Gemini may wrap the response in ```yaml or ```. These must be stripped.

```python
if article_markdown.startswith("```yaml"):
    article_markdown = article_markdown[7:]
elif article_markdown.startswith("```"):
    article_markdown = article_markdown[3:]
if article_markdown.endswith("```"):
    article_markdown = article_markdown[:-3]
article_markdown = article_markdown.strip()
```

## YAML Block Alignment

Handle stray characters before the `---` YAML opening.

```python
yaml_start = article_markdown.find("---")
if yaml_start > 0:
    article_markdown = article_markdown[yaml_start:]
    # Stripped N stray characters before YAML block
```

## Frame Info String Building

Describe available frames for the prompt.

```python
# Triplet images (main content)
if triplet_paths:
    lines.append("\nTriplet Images (for article body):")
    for path in triplet_paths:
        lines.append(f"- {Path(path).name}")

# Primary frames
if frame_paths:
    lines.append("\nPrimary Frames:")
    for path in frame_paths:
        lines.append(f"- {Path(path).name} (timestamp: {ts:.3f}s)")
```
