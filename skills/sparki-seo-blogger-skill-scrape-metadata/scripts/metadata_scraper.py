#!/usr/bin/env python3
"""Self-contained metadata scraper for TikTok/Instagram/YouTube Shorts.

CLI:
    python scripts/metadata_scraper.py --video-url <url> --task-id <id> --project-name <name>

Output:
    {output_base_dir}/Sparki_SEO_Blog_Agent_V2/{project_name}/metadata_result/{task_id}_meta.json
"""

from __future__ import annotations

import argparse
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

import yt_dlp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Type Definitions
# =============================================================================


class VideoMetadata(TypedDict):
    platform: str
    video_id: str
    video_title: str
    video_description: str
    video_duration: float
    video_thumbnail_url: str
    video_url: str
    published_at: str
    author_id: str
    author_name: str
    author_url: str
    author_avatar_url: str
    likes: int
    views: int
    saves: int
    shares: int
    comments: int
    followers: int
    following: int


class MetadataScraperInput(TypedDict):
    video_url: str
    task_id: str
    project_name: str = "default"
    output_base_dir: str = "data"


# =============================================================================
# StoragePaths-equivalent (inlined, no src/ imports)
# =============================================================================

BASE_PREFIX = "Sparki_SEO_Blog_Agent_V2"


def _local_base(data_root: str, project_name: str) -> Path:
    return Path(data_root) / BASE_PREFIX / project_name


def _metadata_result_dir(data_root: str, project_name: str) -> Path:
    return _local_base(data_root, project_name) / "metadata_result"


# =============================================================================
# Platform Detection
# =============================================================================


def _detect_platform(url: str) -> str | None:
    """Detect platform from URL.

    Args:
        url: Video URL

    Returns:
        'tiktok', 'instagram', 'youtube', or None if unsupported
    """
    if "tiktok.com" in url:
        return "tiktok"
    elif "instagram.com" in url:
        return "instagram"
    elif "youtube.com/shorts" in url or "youtu.be" in url:
        return "youtube"
    return None


# =============================================================================
# yt-dlp Metadata Extraction
# =============================================================================


def _extract_video_metadata_ydl(info: dict, platform: str, original_url: str = "") -> VideoMetadata:
    """Extract video metadata from yt-dlp info dict.

    Args:
        info: yt-dlp extract_info result
        platform: 'tiktok', 'instagram', or 'youtube'
        original_url: Original video URL provided by user

    Returns:
        VideoMetadata dict
    """
    meta: VideoMetadata = {
        "platform": platform,
        "video_id": info.get("id", ""),
        "video_title": info.get("title", ""),
        "video_description": info.get("description", ""),
        "video_duration": info.get("duration", 0.0) or 0.0,
        "video_thumbnail_url": info.get("thumbnail", ""),
        "video_url": original_url,
        "published_at": "",
        "author_id": "",
        "author_name": "",
        "author_url": "",
        "author_avatar_url": "",
        "likes": 0,
        "views": 0,
        "saves": 0,
        "shares": 0,
        "comments": 0,
        "followers": 0,
        "following": 0,
    }

    if info.get("upload_date"):
        meta["published_at"] = (
            f"{info['upload_date'][:4]}-{info['upload_date'][4:6]}-{info['upload_date'][6:8]}"
        )

    if platform == "tiktok":
        meta["author_id"] = info.get("uploader_id", "")
        meta["author_name"] = info.get("uploader", "")
        meta["author_url"] = info.get("uploader_url", "")
    elif platform == "instagram":
        channel = info.get("channel", "")
        meta["author_id"] = info.get("uploader_id", "")
        meta["author_name"] = channel
        if channel:
            meta["author_url"] = f"https://www.instagram.com/{channel}/"
    elif platform == "youtube":
        meta["author_id"] = info.get("uploader_id", "")
        meta["author_name"] = info.get("uploader", "")
        meta["author_url"] = info.get("uploader_url", "")

    meta["likes"] = max(0, info.get("like_count", 0) or 0)
    meta["views"] = max(0, info.get("view_count", 0) or 0)
    meta["comments"] = max(0, info.get("comment_count", 0) or 0)
    meta["saves"] = max(0, info.get("save_count", 0) or 0)
    meta["shares"] = max(0, info.get("repost_count", 0) or 0)

    return meta


# =============================================================================
# Follower Count Parsing
# =============================================================================


def _parse_follower_count(text: str) -> int:
    """Parse follower count string to integer.

    Args:
        text: e.g., "254.5K", "623K", "1,234"

    Returns:
        Integer count
    """
    text = text.strip().upper()
    match = re.match(r"([\d,.]+)([KM])?", text)
    if not match:
        return 0
    num_str = match.group(1).replace(",", "")
    suffix = match.group(2)
    try:
        num = float(num_str)
        if suffix == "K":
            num *= 1000
        elif suffix == "M":
            num *= 1_000_000
        return int(num)
    except ValueError:
        return 0


# =============================================================================
# TikTok Profile Scraping
# =============================================================================


def _scrape_tiktok_profile(profile_url: str) -> dict:
    """Scrape TikTok profile page for follower/following count and avatar.

    Args:
        profile_url: TikTok profile URL

    Returns:
        Dict with followers, following, author_avatar_url
    """
    result = {"followers": 0, "following": 0, "author_avatar_url": ""}

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                extra_http_headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    )
                }
            )
            page = context.new_page()

            page.goto(profile_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(5000)

            try:
                el = page.query_selector(
                    "xpath=/HTML[1]/BODY[1]/DIV[1]/DIV[2]/DIV[2]/DIV[1]/DIV[1]/DIV[1]/DIV[1]/DIV[2]/DIV[1]/H3[1]/DIV[2]/STRONG[1]"
                )
                if el:
                    result["followers"] = _parse_follower_count(el.inner_text())
                    logger.info(f"TikTok followers: {el.inner_text()} -> {result['followers']}")
            except Exception as e:
                logger.warning(f"TikTok followers XPath failed: {e}")

            try:
                el = page.query_selector(
                    "xpath=/HTML[1]/BODY[1]/DIV[1]/DIV[2]/DIV[2]/DIV[1]/DIV[1]/DIV[1]/DIV[1]/DIV[2]/DIV[1]/H3[1]"
                )
                if el:
                    match = re.match(r"([\d,.]+)", el.inner_text())
                    if match:
                        result["following"] = int(match.group(1).replace(",", ""))
                    logger.info(f"TikTok following: {el.inner_text()}")
            except Exception as e:
                logger.warning(f"TikTok following XPath failed: {e}")

            try:
                el = page.query_selector(
                    "xpath=/HTML[1]/BODY[1]/DIV[1]/DIV[2]/DIV[2]/DIV[1]/DIV[1]/DIV[1]/DIV[1]/DIV[1]/DIV[1]/IMG[1]"
                )
                if el:
                    result["author_avatar_url"] = el.get_attribute("src") or ""
            except Exception:
                pass

            browser.close()
            logger.info(
                f"Scraped TikTok profile: {profile_url}, "
                f"followers={result['followers']}, following={result['following']}"
            )

    except Exception as e:
        logger.warning(f"Failed to scrape TikTok profile {profile_url}: {e}")

    return result


# =============================================================================
# Instagram Profile Scraping
# =============================================================================


def _scrape_instagram_profile(profile_url: str) -> dict:
    """Scrape Instagram profile page for follower/following count and avatar.

    Args:
        profile_url: Instagram profile URL

    Returns:
        Dict with followers, following, author_avatar_url, author_name
    """
    result = {
        "followers": 0,
        "following": 0,
        "author_avatar_url": "",
        "author_name": "",
    }

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                extra_http_headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    )
                }
            )
            page = context.new_page()

            page.goto(profile_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3000)

            # Strategy 1: og:description meta tag
            if result["followers"] == 0:
                try:
                    el = page.query_selector('meta[property="og:description"]')
                    if el:
                        desc = el.get_attribute("content") or ""
                        logger.info(f"Instagram og:description: {desc}")
                        for part in desc.split(","):
                            part = part.strip()
                            lower = part.lower()
                            if "follower" in lower:
                                result["followers"] = _parse_follower_count(part) or result["followers"]
                            elif "following" in lower:
                                result["following"] = _parse_follower_count(part) or result["following"]
                except Exception as e:
                    logger.debug(f"og:description parse failed: {e}")

            # Strategy 2: header h1 (display name)
            if not result["author_name"]:
                try:
                    el = page.query_selector("header h1")
                    if el:
                        result["author_name"] = el.inner_text().strip()
                except Exception:
                    pass

            # Strategy 3: li elements in header stats ul
            if result["followers"] == 0 or result["following"] == 0:
                try:
                    stat_lis = page.query_selector_all("header ul li")
                    for li in stat_lis:
                        spans = li.query_selector_all("span")
                        if len(spans) >= 2:
                            label = spans[1].inner_text().strip().lower()
                            num_text = spans[0].inner_text().strip()
                            count = _parse_follower_count(num_text)
                            if "follower" in label and result["followers"] == 0:
                                result["followers"] = count
                                logger.info(f"Instagram followers (li): {num_text} -> {count}")
                            elif "following" in label and result["following"] == 0:
                                result["following"] = count
                                logger.info(f"Instagram following (li): {num_text} -> {count}")
                except Exception as e:
                    logger.debug(f"Stat li parse failed: {e}")

            # Strategy 4: avatar img in header
            if not result["author_avatar_url"]:
                try:
                    el = page.query_selector("header img")
                    if el:
                        result["author_avatar_url"] = el.get_attribute("src") or ""
                except Exception:
                    pass

            browser.close()
            logger.info(
                f"Scraped Instagram profile: {profile_url}, "
                f"followers={result['followers']}, following={result['following']}, "
                f"name={result['author_name']}"
            )

    except Exception as e:
        logger.warning(f"Failed to scrape Instagram profile {profile_url}: {e}")

    return result


def _scrape_instagram_video_stats(video_url: str) -> dict:
    """Scrape Instagram video page for shares count.

    Args:
        video_url: Instagram reel/video URL

    Returns:
        Dict with shares count
    """
    result = {"shares": 0}

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                extra_http_headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    )
                }
            )
            page = context.new_page()
            page.goto(video_url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(3000)

            try:
                share_el = page.query_selector('[aria-label="转发"]')
                if share_el:
                    count_text = page.evaluate(
                        "(el) => {"
                        "  const div = el.closest('div');"
                        "  if (!div) return '';"
                        "  const spans = div.querySelectorAll('span');"
                        "  for (const s of spans) {"
                        "    const t = s.innerText.trim();"
                        "    if (t && /\\d/.test(t)) return t;"
                        "  }"
                        "  return '';"
                        "}",
                        share_el,
                    )
                    if count_text:
                        result["shares"] = _parse_follower_count(count_text)
                        logger.info(f"Instagram shares: {count_text} -> {result['shares']}")
            except Exception as e:
                logger.debug(f"Instagram shares scrape failed: {e}")

            browser.close()
            logger.info(f"Scraped Instagram video stats: shares={result['shares']}")

    except Exception as e:
        logger.warning(f"Failed to scrape Instagram video stats {video_url}: {e}")

    return result


# =============================================================================
# YouTube Profile Scraping
# =============================================================================


def _scrape_youtube_profile(video_url: str) -> dict:
    """Scrape YouTube Shorts video page for channel subscriber count.

    Args:
        video_url: YouTube Shorts video URL

    Returns:
        Dict with followers (subscriber count), author_id (channel handle)
    """
    result = {"followers": 0, "author_id": ""}

    try:
        from playwright.sync_api import sync_playwright

        channel_xpath = (
            "/html/body/ytd-app/div[1]/ytd-page-manager/ytd-shorts/div[3]/div[2]/div[2]/div[2]/"
            "ytd-reel-video-renderer/div[2]/ytd-reel-player-overlay-renderer/"
            "yt-reel-player-overlay-view-model/div[1]/div/yt-reel-metapanel-view-model/"
            "div[1]/yt-reel-channel-bar-view-model/span/a"
        )

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                extra_http_headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    )
                }
            )
            page = context.new_page()

            page.goto(video_url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(8000)

            channel_url = None
            try:
                channel_el = page.query_selector(f"xpath={channel_xpath}")
                if channel_el:
                    href = channel_el.get_attribute("href") or ""
                    if href:
                        handle_match = re.search(r"(@[^/]+)", href)
                        if handle_match:
                            channel_url = f"https://www.youtube.com/{handle_match.group(1)}"
                        elif href.startswith("/"):
                            channel_url = f"https://www.youtube.com{href.split('?')[0]}"
                        else:
                            channel_url = href.split("?")[0]
            except Exception as e:
                logger.warning(f"YouTube channel XPath error on video page: {e}")

            if channel_url:
                channel_url = re.sub(r"/@([^/]+)/shorts.*", r"/@\\1", channel_url)
                page.goto(channel_url, wait_until="domcontentloaded", timeout=45000)
                page.wait_for_timeout(5000)

                subscriber_xpath = (
                    "/html/body/ytd-app/div[1]/ytd-page-manager/ytd-browse/div[4]/"
                    "ytd-tabbed-page-header/tp-yt-app-header-layout/div/tp-yt-app-header/"
                    "div[2]/div/div[2]/yt-page-header-renderer/"
                    "yt-page-header-view-model/div/div[1]/div/"
                    "yt-content-metadata-view-model/div[2]/span[1]"
                )
                try:
                    sub_el = page.query_selector(f"xpath={subscriber_xpath}")
                    if sub_el:
                        result["followers"] = _parse_follower_count(sub_el.inner_text().strip())
                        logger.info(f"YouTube subscribers: {sub_el.inner_text().strip()} -> {result['followers']}")
                except Exception as e:
                    logger.warning(f"YouTube subscriber XPath error: {e}")

                handle_xpath = (
                    "/html/body/ytd-app/div[1]/ytd-page-manager/ytd-browse/div[4]/"
                    "ytd-tabbed-page-header/tp-yt-app-header-layout/div/tp-yt-app-header/"
                    "div[2]/div/div[2]/yt-page-header-renderer/"
                    "yt-page-header-view-model/div/div[1]/div/"
                    "yt-content-metadata-view-model/div[1]/span/span"
                )
                try:
                    handle_el = page.query_selector(f"xpath={handle_xpath}")
                    if handle_el:
                        text = handle_el.inner_text().strip()
                        if text.startswith("@"):
                            result["author_id"] = text
                        logger.info(f"YouTube handle: {text}")
                except Exception as e:
                    logger.warning(f"YouTube handle XPath error: {e}")

            browser.close()
            logger.info(
                f"Scraped YouTube profile from {video_url}, "
                f"followers={result['followers']}, handle={result['author_id']}"
            )

    except Exception as e:
        logger.warning(f"Failed to scrape YouTube profile {video_url}: {e}")

    return result


# =============================================================================
# JSON Writer
# =============================================================================


def _save_result_json(
    result: dict,
    output_base_dir: str,
    project_name: str,
    task_id: str,
) -> str:
    """Save result as JSON file.

    Returns:
        Path to the JSON file
    """
    result_dir = _metadata_result_dir(output_base_dir, project_name)
    result_dir.mkdir(parents=True, exist_ok=True)
    result_path = result_dir / f"{task_id}_meta.json"
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return str(result_path)


# =============================================================================
# Main Scraper
# =============================================================================


def scrape_metadata(input: MetadataScraperInput) -> str:
    """Scrape video and blogger metadata.

    Args:
        input: MetadataScraperInput with video_url, task_id, project_name, output_base_dir

    Returns:
        Path to JSON result file
    """
    video_url = input["video_url"]
    task_id = input["task_id"]
    project_name = input.get("project_name", "default")
    output_base_dir = input.get("output_base_dir", "data")

    logger.info(f"Starting metadata extraction: {video_url}")

    result: dict = {
        "success": False,
        "metadata": None,
        "error": None,
        "task_id": task_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    platform = _detect_platform(video_url)
    if not platform:
        result["error"] = "Unsupported platform — only TikTok, Instagram, and YouTube Shorts are supported"
        return _save_result_json(result, output_base_dir, project_name, task_id)

    try:
        logger.info(f"Extracting video metadata via yt-dlp ({platform})")
        with yt_dlp.YoutubeDL({"quiet": True, "extract_flat": False}) as ydl:
            info = ydl.extract_info(video_url, download=False)

        if not info:
            result["error"] = "Failed to retrieve video info — check that the URL is valid"
            return _save_result_json(result, output_base_dir, project_name, task_id)

        metadata = _extract_video_metadata_ydl(info, platform, video_url)
        metadata["platform"] = platform

        profile_url = metadata.get("author_url", "")
        if platform == "tiktok" and profile_url:
            logger.info(f"Scraping TikTok profile: {profile_url}")
            profile_data = _scrape_tiktok_profile(profile_url)
            metadata.update(profile_data)
        elif platform == "instagram" and profile_url:
            logger.info(f"Scraping Instagram profile: {profile_url}")
            profile_data = _scrape_instagram_profile(profile_url)
            metadata.update(profile_data)
            video_stats = _scrape_instagram_video_stats(video_url)
            if video_stats.get("shares", 0) > 0:
                metadata["shares"] = video_stats["shares"]
        elif platform == "youtube":
            logger.info(f"Scraping YouTube Shorts profile for: {video_url}")
            profile_data = _scrape_youtube_profile(video_url)
            metadata.update(profile_data)

        logger.info(
            f"Metadata extraction completed: video_id={metadata['video_id']}, "
            f"author={metadata['author_name']}"
        )

        result["success"] = True
        result["metadata"] = metadata
        return _save_result_json(result, output_base_dir, project_name, task_id)

    except yt_dlp.utils.DownloadError as e:
        error_msg = f"Download error: {e}"
        logger.error(error_msg)
        result["error"] = error_msg
        return _save_result_json(result, output_base_dir, project_name, task_id)

    except Exception as e:
        error_msg = f"Metadata extraction error: {e}"
        logger.error(error_msg)
        result["error"] = error_msg
        return _save_result_json(result, output_base_dir, project_name, task_id)


# =============================================================================
# CLI Entry Point
# =============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape video and creator metadata")
    parser.add_argument("--video-url", required=True, help="Video URL (TikTok/Instagram/YouTube Shorts)")
    parser.add_argument("--task-id", required=True, help="Unique task identifier")
    parser.add_argument(
        "--project-name",
        default="default",
        help="Project subdirectory name (default: default)",
    )
    parser.add_argument(
        "--output-base-dir",
        default="data",
        help="Root data directory (default: data)",
    )
    args = parser.parse_args()

    input_data: MetadataScraperInput = {
        "video_url": args.video_url,
        "task_id": args.task_id,
        "project_name": args.project_name,
        "output_base_dir": args.output_base_dir,
    }

    result_path = scrape_metadata(input_data)
    print(f"\nResult saved to: {result_path}")

    with open(result_path, "r", encoding="utf-8") as f:
        result = json.load(f)

    print(f"  success: {result['success']}")
    if result["metadata"]:
        m = result["metadata"]
        print(f"  platform: {m.get('platform')}")
        print(f"  video_id: {m.get('video_id')}")
        print(f"  author_name: {m.get('author_name')}")
        print(f"  likes: {m.get('likes')}, views: {m.get('views')}, comments: {m.get('comments')}")
        print(f"  followers: {m.get('followers')}, following: {m.get('following')}")
    if result["error"]:
        print(f"  error: {result['error']}")
