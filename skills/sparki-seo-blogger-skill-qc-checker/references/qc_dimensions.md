# QC Dimensions Reference

## Overview

Quality control checks are performed across 6 dimensions. Each dimension is scored 0.0-10.0. A score of 7.0 or above indicates the dimension PASSES. All 6 dimensions must score >= 7.0 for the overall QC to pass.

---

## 1. metadata

**What it checks:**
- Creator's handle and follower count are correctly referenced
- Video stats (views, likes, comments) are accurately represented
- Video URL is included and correct
- Platform (TikTok/Instagram) is correctly identified

**Scoring criteria:**
| Score | Criteria |
|-------|----------|
| 8-10 | All metadata is accurate with no errors |
| 5-7 | Minor errors in metadata (e.g., slightly off stats, missing one field) |
| 0-4 | Major errors (wrong creator handle, incorrect platform, fabricated stats) |

**Common issues:**
- Wrong @handle for the creator
- Incorrect follower count
- Views/likes/comments don't match actual video data
- Missing or wrong video URL
- Wrong platform identification (TikTok vs Instagram)

---

## 2. seo_keywords

**What it checks:**
- SEO keywords are naturally integrated (not forced or highlighted)
- Each keyword appears 1-2 times maximum
- Keywords are present in the title and opening paragraphs

**Scoring criteria:**
| Score | Criteria |
|-------|----------|
| 8-10 | Natural integration, keywords appear 1-2x, present in title/intro |
| 5-7 | Somewhat forced integration OR some keywords appear 3+ times |
| 0-4 | Keyword stuffing OR missing required keywords from title/intro |

**Common issues:**
- Keywords highlighted or bolded (not natural)
- Keywords appearing more than 2 times
- Keywords missing from title
- Keywords missing from opening paragraphs
- Forcing keywords into sentences where they don't fit

---

## 3. fluency

**What it checks:**
- Article is written in natural, human-sounding English
- No AI-typical phrases ("It's worth noting", "In conclusion", "Undeniably", etc.)
- Sentence length is varied (mix of short and long)
- No repetitive sentence openings

**Scoring criteria:**
| Score | Criteria |
|-------|----------|
| 8-10 | Reads like a human wrote it, natural flow, varied sentence length |
| 5-7 | Some AI patterns detected, minor repetition, some unnatural phrasing |
| 0-4 | Obviously AI-generated, repetitive, many AI-tell phrases |

**Common AI-tell phrases to avoid:**
- "It's worth noting that..."
- "In conclusion..."
- "Undeniably..."
- "It goes without saying..."
- "As previously mentioned..."
- "Furthermore, it is important to note..."
- "This particular..."
- "In today's digital age..."

---

## 4. factuality

**What it checks:**
- Claims about video content are accurate based on analysis data
- No fabricated details not supported by the analysis
- Statistics and numbers are correct

**Scoring criteria:**
| Score | Criteria |
|-------|----------|
| 8-10 | All claims are accurate, no fabrications, numbers match analysis |
| 5-7 | Minor inaccuracies (e.g., one stat slightly off) |
| 0-4 | Significant fabrications or major factual errors |

**Common issues:**
- Stating a specific number of views that doesn't match analysis
- Claiming something happened in the video that wasn't in the analysis
- Mischaracterizing the video content or narrative
- Adding details about music, visuals, or events not in the original

---

## 5. non_generic

**What it checks:**
- Article provides specific, actionable insights
- Avoids generic advice that could apply to any video
- Contains concrete examples from the video

**Scoring criteria:**
| Score | Criteria |
|-------|----------|
| 8-10 | Highly specific insights with video-specific examples, actionable advice |
| 5-7 | Somewhat generic, could use more specificity or fewer generic phrases |
| 0-4 | Entirely generic advice with no video-specific content |

**Common issues:**
- Generic tips like "create engaging content" without specifics
- No mention of specific techniques shown in THIS video
- Advice that could apply to any TikTok/Instagram video
- Missing the "why" behind techniques shown

---

## 6. replication_table

**What it checks:**
- Article ends with a "How to Replicate" section
- Section contains a 3-column Markdown table:
  - Column 1: "What to Replicate" (noun phrases only)
  - Column 2: "Reference Video"
  - Column 3: "How Sparki Replicate"
- Table has exactly 4 data rows (plus header)
- Column 3 starts with "Replicate" (e.g., "Replicate by..." or "Replicate with...")
- Each cell is filled with specific, actionable content
- Table is properly formatted in standard Markdown

**Table format example:**
```markdown
| What to Replicate | Reference Video | How Sparki Replicate |
|---|---|---|
| Hook | 0:00-0:03 | Replicate by starting with a provocative question... |
| Pacing | Throughout | Replicate with quick 2-second scene cuts... |
| Narrative Structure | Full video | Replicate by following the A-B-B-C narrative... |
| Audio Strategy | 0:15-0:30 | Replicate with trending audio at the hook... |
```

**Scoring criteria:**
| Score | Criteria |
|-------|----------|
| 8-10 | Table present, properly formatted, 4 rows, all specific content |
| 5-7 | Table exists but has fewer rows OR some generic content |
| 0-4 | Table missing entirely or severely broken format |

**Common issues:**
- Table missing entirely
- Wrong number of columns (not 3)
- Fewer than 4 data rows
- Column 3 doesn't start with "Replicate"
- Generic filler content in cells (e.g., "Use similar content")
- Improper Markdown formatting (missing pipes, headers, etc.)

---

## Passing Criteria Summary

| Dimension | Min Score | Required |
|-----------|-----------|----------|
| metadata | 7.0 | Yes |
| seo_keywords | 7.0 | Yes |
| fluency | 7.0 | Yes |
| factuality | 7.0 | Yes |
| non_generic | 7.0 | Yes |
| replication_table | 7.0 | Yes |

**Overall Score** = Average of all 6 dimension scores (0-10)

**QC Passes** = ALL dimensions >= 7.0