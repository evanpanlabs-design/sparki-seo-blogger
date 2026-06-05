#!/usr/bin/env python3
"""Self-contained video downloader for Sparki SEO Blog Agent.

Downloads TikTok/Instagram videos via yt-dlp, saves to local storage,
and backs up to GCS. No imports from src/agents/nodes/.

Usage:
    python scripts/video_downloader.py --video-url <url> --task-id <id> --project-name <name>
"""

import argparse
import json
import logging
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

import yt_dlp

# =============================================================================
# Inline StoragePaths-equivalent logic
# =============================================================================

BASE_PREFIX = "Sparki_SEO_Blog_Agent_V2"


def local_base(data_root: str, project_name: str) -> Path:
    return Path(data_root) / BASE_PREFIX / project_name


def gcs_base(bucket_name: str, project_name: str) -> str:
    return f"gs://{bucket_name}/{BASE_PREFIX}/{project_name}"


def local_video_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "raw" / f"{task_id}.mp4"


def gcs_video_path(bucket_name: str, project_name: str, task_id: str) -> str:
    return f"{gcs_base(bucket_name, project_name)}/videos/{task_id}.mp4"


def ensure_dirs(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Inline config reader (no src/ imports)
# =============================================================================

def get_gcs_bucket_name() -> str:
    """Read GCS bucket from config.local.yaml or env var fallback."""
    # Try env var first
    bucket = os.environ.get("GCS_BUCKET_NAME", "")
    if bucket:
        return bucket

    # Try config file
    config_dir = Path(__file__).parent.parent.parent / "configs"
    local_config = config_dir / "config.local.yaml"
    example_config = config_dir / "config.example.yaml"

    config_path = local_config if local_config.exists() else example_config
    if config_path.exists():
        import yaml
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        gcp = cfg.get("gcp", {})
        bucket = gcp.get("gcs_bucket_name", "")

    return bucket or "sparki-op-test"  # ultimate fallback


# =============================================================================
# Type Definitions
# =============================================================================


class VideoDownloaderInput(TypedDict):
    video_url: str
    project_name: str
    output_base_dir: str
    task_id: str


class VideoDownloaderOutput(TypedDict):
    success: bool
    local_video_path: str
    gcs_video_path: str
    error: str | None


# =============================================================================
# Helper Functions
# =============================================================================


def _format_metadata(info: dict) -> dict:
    return {
        "title": info.get("title", ""),
        "duration": info.get("duration", 0.0) or 0.0,
        "uploader": info.get("uploader", info.get("uploader_id", "")),
        "upload_date": info.get("upload_date", ""),
        "description": info.get("description", ""),
        "thumbnail": info.get("thumbnail", ""),
    }


def _upload_to_gcs(local_path: str, gcs_path: str) -> bool:
    try:
        from google.cloud import storage

        if not gcs_path.startswith("gs://"):
            logging.error(f"Invalid GCS path format: {gcs_path}")
            return False

        path_parts = gcs_path[5:].split("/", 1)
        bucket_name = path_parts[0]
        blob_path = path_parts[1] if len(path_parts) > 1 else ""

        client = storage.Client()
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(blob_path)
        blob.upload_from_filename(local_path)
        logging.info(f"Uploaded to GCS: {gcs_path}")
        return True

    except Exception as e:
        logging.error(f"Failed to upload to GCS: {e}")
        return False


def _parse_download_error(error: str) -> str:
    error_lower = error.lower()

    if any(p in error_lower for p in [
        "ip address is blocked", "blocked from accessing", "geo", "country", "region",
    ]):
        return "IP被封禁或地区受限，请检查代理设置"

    if any(p in error_lower for p in [
        "is not a valid url", "video id", "no video found", "cannot decode",
        "not found", "unable to extract",
    ]):
        return "请检查URL，该视频可能不存在、已删除或无法访问"

    if any(p in error_lower for p in [
        "connection", "timeout", "network", "ssl", "certificate",
    ]):
        return "网络连接失败，请检查网络或代理设置"

    if any(p in error_lower for p in [
        "login", "private", "age", "sign in", "authentication",
    ]):
        return "该视频需要登录或为私密内容，请检查URL"

    return "下载失败，请检查URL或网络连接"


def _save_result_json(result: dict, output_base_dir: str, project_name: str, task_id: str) -> str:
    result_dir = local_base(output_base_dir, project_name) / "download_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    result_path = result_dir / f"{task_id}_result.json"
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    return str(result_path)


# =============================================================================
# Main Download Function
# =============================================================================


def download_video(input: VideoDownloaderInput) -> VideoDownloaderOutput:
    video_url = input["video_url"]
    project_name = input["project_name"]
    output_base_dir = input["output_base_dir"]
    task_id = input["task_id"]

    bucket_name = get_gcs_bucket_name()
    logging.info(f"Using GCS bucket: {bucket_name}")

    # Determine output paths
    local_video_path_str = str(local_video_path(output_base_dir, project_name, task_id))
    gcs_video_path_str = gcs_video_path(bucket_name, project_name, task_id)

    # Ensure output directory exists
    local_path_obj = local_video_path(output_base_dir, project_name, task_id)
    ensure_dirs(local_path_obj)

    # Configure yt-dlp options
    ydl_opts = {
        "format": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": local_video_path_str,
        "quiet": False,
        "no_warnings": False,
        "extract_flat": False,
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 60,
    }

    # Result template
    result: VideoDownloaderOutput = {
        "success": False,
        "local_video_path": "",
        "gcs_video_path": "",
        "error": None,
    }

    try:
        logging.info(f"Downloading: {video_url}")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(video_url, download=True)

        if not os.path.exists(local_video_path_str):
            error_msg = f"Download completed but file not found: {local_video_path_str}"
            logging.error(error_msg)
            result["error"] = error_msg
            return result

        file_size = os.path.getsize(local_video_path_str)
        logging.info(f"Download complete. File size: {file_size} bytes")

        # Upload to GCS
        upload_success = _upload_to_gcs(local_video_path_str, gcs_video_path_str)
        if not upload_success:
            logging.warning("GCS upload failed, continuing with local file")

        result["success"] = True
        result["local_video_path"] = local_video_path_str
        result["gcs_video_path"] = gcs_video_path_str if upload_success else ""

        logging.info("Video download completed successfully")
        return result

    except yt_dlp.utils.DownloadError as e:
        error_msg = _parse_download_error(str(e))
        logging.error(f"Download failed: {error_msg}")
        result["error"] = error_msg
        return result

    except Exception as e:
        error_msg = f"Unexpected error during download: {str(e)}"
        logging.error(error_msg)
        result["error"] = error_msg
        return result


# =============================================================================
# CLI Entry Point
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Download TikTok/Instagram videos via yt-dlp with GCS backup."
    )
    parser.add_argument("--video-url", required=True, help="TikTok or Instagram video URL")
    parser.add_argument("--task-id", required=True, help="Unique task identifier")
    parser.add_argument(
        "--project-name", default="default",
        help="Project namespace (default: default)"
    )
    parser.add_argument(
        "--output-base-dir", default="data",
        help="Local data root (default: data)"
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        stream=sys.stderr,
    )

    input_data: VideoDownloaderInput = {
        "video_url": args.video_url,
        "project_name": args.project_name,
        "output_base_dir": args.output_base_dir,
        "task_id": args.task_id,
    }

    output = download_video(input_data)

    # Write result JSON
    result_path = _save_result_json(
        {
            **output,
            "task_id": args.task_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        args.output_base_dir,
        args.project_name,
        args.task_id,
    )

    # Print result to stderr
    logging.info(f"Result JSON written to: {result_path}")
    logging.info(
        f"success={output['success']}, "
        f"local={output['local_video_path']}, "
        f"gcs={output['gcs_video_path']}, "
        f"error={output['error']}"
    )

    # Exit with non-zero on failure
    sys.exit(0 if output["success"] else 1)


if __name__ == "__main__":
    main()
