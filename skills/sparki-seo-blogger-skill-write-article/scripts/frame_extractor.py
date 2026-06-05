#!/usr/bin/env python3
"""Frame extraction CLI for Sparki SEO Blog Agent.

Extracts:
- Main frames: 7 per anchor (ts-1.5s to ts+1.5s), named frame_HH-MM-SS-mmm.jpg
- Triplet images: anchor-0.5s, anchor, anchor+0.5s horizontally stacked
- Cover image: 3 cover timestamps horizontally stacked, named cover_{task_id}.jpg

Output dir: {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}/
"""

import argparse
import json
import logging
import subprocess
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def _format_timestamp(seconds: float) -> str:
    """Convert seconds to HH-MM-SS-mmm format."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds % 1) * 1000)
    return f"{hours:02d}-{minutes:02d}-{secs:02d}-{millis:03d}"


def _extract_main_frames(video_local_path: str, timestamps: list[float], output_dir: Path) -> list[str]:
    """Extract 7 frames per timestamp (ts-1.5s to ts+1.5s)."""
    frame_paths = []
    output_dir.mkdir(parents=True, exist_ok=True)
    offsets = [-1.5, -1.0, -0.5, 0, 0.5, 1.0, 1.5]

    for ts in timestamps:
        for offset in offsets:
            ts_actual = ts + offset
            if ts_actual < 0:
                continue

            frame_name = f"frame_{_format_timestamp(ts_actual)}.jpg"
            frame_path = output_dir / frame_name

            if frame_path.exists():
                frame_paths.append(str(frame_path))
                continue

            cmd = [
                "ffmpeg", "-y", "-ss", str(ts_actual), "-i", video_local_path,
                "-vframes", "1", "-q:v", "2", str(frame_path)
            ]

            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if result.returncode == 0 and frame_path.exists():
                    frame_paths.append(str(frame_path))
                    logger.info(f"Extracted main frame: {frame_name}")
            except Exception as e:
                logger.warning(f"Failed at {ts_actual:.3f}s: {e}")

    return frame_paths


def _extract_triplet_images(video_local_path: str, timestamps: list[float], output_dir: Path) -> list[str]:
    """Extract triplet images (anchor-0.5s, anchor, anchor+0.5s) horizontally stacked."""
    triplet_paths = []
    output_dir.mkdir(parents=True, exist_ok=True)
    offsets = [-0.5, 0, 0.5]

    for idx, anchor in enumerate(timestamps):
        triplet_frames = []

        for offset in offsets:
            ts_actual = anchor + offset
            if ts_actual < 0:
                ts_actual = 0

            frame_name = f"triplet_{idx}_{_format_timestamp(ts_actual)}.jpg"
            frame_path = output_dir / frame_name

            if frame_path.exists():
                triplet_frames.append(str(frame_path))
                continue

            cmd = [
                "ffmpeg", "-y", "-ss", str(ts_actual), "-i", video_local_path,
                "-vframes", "1", "-q:v", "2", str(frame_path)
            ]

            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if result.returncode == 0 and frame_path.exists():
                    triplet_frames.append(str(frame_path))
            except Exception as e:
                logger.warning(f"Triplet frame failed at {ts_actual:.3f}s: {e}")

        if len(triplet_frames) >= 2:
            triplet_path = output_dir / f"triplet_{idx}_{anchor:.1f}s.jpg"
            num = len(triplet_frames)
            filter_parts = [f"[{i}:v]null[img{i}]" for i in range(num)]
            if num == 2:
                filter_parts.append("[img0][img1]hstack=inputs=2[out]")
            elif num == 3:
                filter_parts.append("[img0][img1]hstack=inputs=2[left];[left][img2]hstack=inputs=2[out]")

            filter_str = ";".join(filter_parts)
            cmd = ["ffmpeg", "-y"]
            for path in triplet_frames:
                cmd.extend(["-i", path])
            cmd.extend(["-filter_complex", filter_str, "-map", "[out]", "-vframes", "1", "-q:v", "2", str(triplet_path)])

            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                if result.returncode == 0 and triplet_path.exists():
                    triplet_paths.append(str(triplet_path))
                    logger.info(f"Created triplet: {triplet_path.name}")
            except Exception as e:
                logger.warning(f"Triplet stitch failed: {e}")

    return triplet_paths


def _generate_cover_image(frame_paths: list[str], frames_dir: Path, task_id: str) -> str:
    """Generate cover image by stitching 3 frames horizontally."""
    if len(frame_paths) < 3:
        logger.warning(f"Need at least 3 frames for cover, got {len(frame_paths)}")
        return ""

    selected = frame_paths[::max(1, len(frame_paths) // 3)][:3]
    if len(selected) < 2:
        return ""

    cover_path = frames_dir / f"cover_{task_id}.jpg"
    num = len(selected)
    filter_parts = [f"[{i}:v]null[img{i}]" for i in range(num)]

    if num == 2:
        filter_parts.append("[img0][img1]hstack=inputs=2[out]")
    elif num == 3:
        filter_parts.append("[img0][img1]hstack=inputs=2[left];[left][img2]hstack=inputs=2[out]")

    filter_str = ";".join(filter_parts)
    cmd = ["ffmpeg", "-y"]
    for path in selected:
        cmd.extend(["-i", path])
    cmd.extend(["-filter_complex", filter_str, "-map", "[out]", "-vframes", "1", "-q:v", "2", str(cover_path)])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if result.returncode == 0 and cover_path.exists():
            logger.info(f"Cover image created: {cover_path.name}")
            return str(cover_path)
    except Exception as e:
        logger.warning(f"Cover image failed: {e}")

    return ""


def main():
    parser = argparse.ArgumentParser(description="Extract frames from video for SEO blog article")
    parser.add_argument("--video-local-path", required=True, help="Local path to video file")
    parser.add_argument("--task-id", required=True, help="Task ID")
    parser.add_argument("--project-name", required=True, help="Project name")
    parser.add_argument("--frame-timestamps", default="[]", help="JSON list of anchor timestamps")
    parser.add_argument("--cover-timestamps", default="[]", help="JSON list of cover timestamps")
    parser.add_argument("--data-root", default="data", help="Data root directory")

    args = parser.parse_args()

    frame_timestamps = json.loads(args.frame_timestamps)
    cover_timestamps = json.loads(args.cover_timestamps)

    # Output dir: {data_root}/Sparki_SEO_Blog_Agent_V2/{project}/frames/{task_id}/
    frames_dir = Path(args.data_root) / "Sparki_SEO_Blog_Agent_V2" / args.project_name / "frames" / args.task_id
    frames_dir.mkdir(parents=True, exist_ok=True)

    all_frame_paths = []

    # Main frames
    if frame_timestamps:
        main_frames = _extract_main_frames(args.video_local_path, frame_timestamps, frames_dir)
        all_frame_paths.extend(main_frames)
        logger.info(f"Extracted {len(main_frames)} main frames")

    # Triplet images
    triplet_paths = []
    if frame_timestamps:
        triplet_paths = _extract_triplet_images(args.video_local_path, frame_timestamps, frames_dir)
        logger.info(f"Created {len(triplet_paths)} triplet images")

    # Cover image
    cover_path = ""
    if cover_timestamps:
        cover_frames = _extract_main_frames(args.video_local_path, cover_timestamps, frames_dir)
        cover_path = _generate_cover_image(cover_frames, frames_dir, args.task_id)
    elif all_frame_paths:
        cover_path = _generate_cover_image(all_frame_paths[:4], frames_dir, args.task_id)

    result = {
        "frame_paths": all_frame_paths,
        "triplet_paths": triplet_paths,
        "cover_path": cover_path,
        "frames_dir": str(frames_dir),
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
