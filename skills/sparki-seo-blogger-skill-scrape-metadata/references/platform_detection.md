# Platform Detection — Inlined Reference

`_detect_platform(url: str) -> str | None` classifies a video URL into one of three supported platforms.

---

## Implementation

```python
def _detect_platform(url: str) -> str | None:
    if "tiktok.com" in url:
        return "tiktok"
    elif "instagram.com" in url:
        return "instagram"
    elif "youtube.com/shorts" in url or "youtu.be" in url:
        return "youtube"
    return None
```

---

## URL Patterns

| Platform | URL patterns | Returns |
|---|---|---|
| TikTok | `https://www.tiktok.com/@user/video/...` | `"tiktok"` |
| Instagram | `https://www.instagram.com/reels/...`, `https://www.instagram.com/p/...` | `"instagram"` |
| YouTube Shorts | `https://www.youtube.com/shorts/...`, `https://youtu.be/...` | `"youtube"` |
| Unsupported | Any other URL | `None` |

---

## Platform-Specific Handling Downstream

### TikTok
- **yt-dlp extractor**: standard fields + `uploader`, `uploader_id`, `uploader_url`
- **Profile scrape**: visits `author_url` → XPath for follower/following/avatar

### Instagram
- **yt-dlp extractor**: `channel` field for author_name, `uploader_id` for author_id
- **Profile scrape**: visits `author_url` → `og:description` meta + `<header><ul>` stats + avatar
- **Video scrape**: visits video URL → `aria-label="转发"` for shares count

### YouTube Shorts
- **yt-dlp extractor**: standard fields + `uploader`, `uploader_id`, `uploader_url`
- **Profile scrape**: visits video page → finds channel link via XPath → visits channel page → XPath for subscriber count

---

## Profile URL Parsing

### TikTok
```python
# Input:  https://www.tiktok.com/@urmom_sushi/video/7619575805584117014
# Output: https://www.tiktok.com/@urmom_sushi/
match = re.match(r"(https://www\.tiktok\.com/@[^/]+)/", video_url)
profile_url = match.group(1) if match else None
```

### Instagram
```python
# author_url is constructed from the channel field:
# https://www.instagram.com/{channel}/
```

### YouTube Shorts
```python
# Channel link found on video page via XPath, then normalized:
# /@eagles/shorts/... -> https://www.youtube.com/@eagles
```
