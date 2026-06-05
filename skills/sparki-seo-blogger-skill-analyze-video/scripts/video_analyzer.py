"""Self-contained video analyzer using Gemini Vertex AI.

No imports from src/agents/nodes/ — fully portable skill script.

Input:
    VideoAnalyzerInput with video_gcs_path, video_local_path, platform,
    creator_handle, duration, project_name, output_base_dir, task_id

Output:
    JSON file at {data_root}/Sparki_SEO_Blog_Agent_V2/{project_name}/analysis_result/{task_id}_analysis.json
"""

import argparse
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

logger = logging.getLogger(__name__)


# =============================================================================
# Type Definitions
# =============================================================================


class VideoAnalyzerInput(TypedDict):
    """Input schema for video analyzer."""

    video_gcs_path: str       # GCS path for Gemini (e.g., gs://bucket/videos/task_id.mp4)
    video_local_path: str     # Local path for ffmpeg (not sent to Gemini)
    platform: str           # 'tiktok', 'instagram', or 'youtube'
    creator_handle: str     # e.g., '@urmom_sushi'
    duration: float          # Video duration in seconds
    project_name: str = "default"
    output_base_dir: str = "data"
    task_id: str


class VideoAnalyzerOutput(TypedDict):
    """Output schema for video analyzer."""

    success: bool
    analysis: dict | None
    frame_timestamps: list[float]
    cover_image_timestamps: list[float]
    error: str | None


# =============================================================================
# Prompt Loading
# =============================================================================


def _load_prompt_template() -> str:
    """Load video analysis prompt template from assets/prompts/video_analysis.txt."""
    # Resolve relative to this file: skills/sparki-seo-blogger-skill-analyze-video/scripts/video_analyzer.py
    # Go up to skill root: ../../
    skill_root = Path(__file__).parent.parent
    prompt_path = skill_root / "assets" / "prompts" / "video_analysis.txt"
    if not prompt_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {prompt_path}")
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


def _format_prompt(template: str, video_uri: str, platform: str, creator: str, duration: float) -> str:
    """Fill in prompt template with video info."""
    return template.format(
        video_uri=video_uri,
        platform=platform,
        creator_handle=creator,
        duration=int(duration)
    )


# =============================================================================
# Output Path Construction
# =============================================================================


BASE_PREFIX = "Sparki_SEO_Blog_Agent_V2"


def _local_analysis_dir(data_root: str, project_name: str) -> Path:
    return Path(data_root) / BASE_PREFIX / project_name / "analysis_result"


def _save_result_json(result: dict, output_base_dir: str, project_name: str, task_id: str) -> str:
    """Save result as JSON file."""
    result_dir = _local_analysis_dir(output_base_dir, project_name)
    result_dir.mkdir(parents=True, exist_ok=True)
    result_path = result_dir / f"{task_id}_analysis.json"
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    logger.info(f"Result saved to: {result_path}")
    return str(result_path)


# =============================================================================
# JSON Parsing with 3-Level Repair
# =============================================================================


def _parse_json_with_repair(text: str) -> dict:
    """Parse JSON with 3-level repair strategy.

    Level 1: Remove trailing commas before closing braces/brackets
    Level 2: Remove control characters (\x00-\x1f\x7f)
    Level 3: Slice from first '{' to last '}'
    """
    # Strip markdown code blocks if present
    cleaned = text.strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()

    strategies = [
        # Level 0: direct parse
        lambda t: json.loads(t),
        # Level 1: remove trailing commas
        lambda t: json.loads(re.sub(r',(\s*[}\]])', r'\1', t)),
        # Level 2: remove control characters
        lambda t: json.loads(re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', t)),
        # Level 3: slice from first '{' to last '}'
        lambda t: json.loads(_json_slice(t)),
    ]

    last_error = None
    for strategy in strategies:
        try:
            return strategy(cleaned)
        except json.JSONDecodeError as e:
            last_error = e
            continue

    raise ValueError(f"JSON parse failed after all repair attempts: {last_error}")


def _json_slice(text: str) -> str:
    """Extract JSON by slicing from first '{' to last '}'."""
    first_brace = text.find('{')
    last_brace = text.rfind('}')
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return text[first_brace:last_brace + 1]
    raise ValueError("Could not find JSON bounds")


# =============================================================================
# Timestamp Extraction
# =============================================================================


def _extract_frame_timestamps(analysis: dict, max_duration: float) -> tuple[list[float], list[float]]:
    """Extract recommended frame timestamps and cover image timestamps.

    Args:
        analysis: Parsed JSON from Gemini response
        max_duration: Maximum valid timestamp (video duration in seconds)

    Returns:
        Tuple of (frame_timestamps, cover_image_timestamps)
    """
    frame_timestamps = []
    cover_timestamps = []

    try:
        frames = analysis.get("recommended_frames", {}).get("frames", [])
        for frame in frames:
            ts = frame.get("timestamp")
            if ts is not None:
                try:
                    ts_float = float(ts)
                    ts_float = max(0.0, min(ts_float, max_duration))
                    frame_timestamps.append(ts_float)
                except (ValueError, TypeError):
                    pass

        cover_data = analysis.get("recommended_frames", {}).get("cover_image_timestamps", {})
        if cover_data:
            cover_list = cover_data.get("timestamps", [])
            for item in cover_list:
                ts = item.get("timestamp")
                if ts is not None:
                    try:
                        ts_float = float(ts)
                        ts_float = max(0.0, min(ts_float, max_duration))
                        cover_timestamps.append(ts_float)
                    except (ValueError, TypeError):
                        pass
    except Exception as e:
        logger.warning(f"Failed to extract frame timestamps: {e}")

    # Deduplicate and sort
    frame_timestamps = sorted(set(frame_timestamps))
    cover_timestamps = sorted(set(cover_timestamps))
    logger.info(f"Extracted {len(frame_timestamps)} frame timestamps, {len(cover_timestamps)} cover timestamps (clipped to {max_duration}s)")
    return frame_timestamps, cover_timestamps


# =============================================================================
# Gemini Call
# =============================================================================


def _call_gemini(video_gcs_path: str, prompt: str) -> dict:
    """Call Gemini via Vertex AI with video URI."""
    from google import genai

    client = genai.Client(
        vertexai=True,
        project=os.environ.get("GCP_PROJECT_ID", "sparki-op"),
        location="global",
    )

    response = client.models.generate_content(
        model="gemini-3-flash-preview",
        contents=[
            genai.types.Part.from_uri(file_uri=video_gcs_path, mime_type="video/mp4"),
            prompt,
        ],
    )
    return response


# =============================================================================
# Main Analyzer
# =============================================================================


def analyze_video(input: VideoAnalyzerInput) -> str:
    """Analyze video using Gemini via Vertex AI.

    Args:
        input: VideoAnalyzerInput dict

    Returns:
        Path to JSON result file
    """
    video_gcs_path = input["video_gcs_path"]
    platform = input["platform"]
    creator_handle = input["creator_handle"]
    duration = input["duration"]
    project_name = input.get("project_name", "default")
    output_base_dir = input.get("output_base_dir", "data")
    task_id = input["task_id"]

    logger.info(f"Starting video analysis: {video_gcs_path}")

    result = {
        "success": False,
        "analysis": None,
        "frame_timestamps": [],
        "cover_image_timestamps": [],
        "error": None,
        "task_id": task_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

    try:
        # Load and format prompt
        prompt_template = _load_prompt_template()
        prompt = _format_prompt(prompt_template, video_gcs_path, platform, creator_handle, duration)

        logger.info(f"Calling Gemini with video URI: {video_gcs_path}")

        # Call Gemini
        response = _call_gemini(video_gcs_path, prompt)
        response_text = response.text

        # Parse JSON with repair
        analysis = _parse_json_with_repair(response_text)
        logger.info("Gemini analysis successful")

        # Extract timestamps (clip to video duration)
        frame_timestamps, cover_timestamps = _extract_frame_timestamps(analysis, max_duration=duration)

        result["success"] = True
        result["analysis"] = analysis
        result["frame_timestamps"] = frame_timestamps
        result["cover_image_timestamps"] = cover_timestamps

        logger.info(f"Video analysis completed. {len(frame_timestamps)} frame timestamps, {len(cover_timestamps)} cover timestamps")

    except json.JSONDecodeError as e:
        error_msg = f"Failed to parse Gemini response as JSON: {str(e)}"
        logger.error(error_msg)
        result["error"] = error_msg

    except Exception as e:
        error_msg = f"Video analysis failed: {str(e)}"
        logger.error(error_msg)
        result["error"] = error_msg

    return _save_result_json(result, output_base_dir, project_name, task_id)


# =============================================================================
# CLI Entry Point
# =============================================================================


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    parser = argparse.ArgumentParser(description="Analyze video with Gemini Vertex AI")
    parser.add_argument("--video-gcs-path", required=True, help="GCS URI for the video")
    parser.add_argument("--video-local-path", required=True, help="Local path for the video")
    parser.add_argument("--platform", required=True, choices=["tiktok", "instagram", "youtube"], help="Video platform")
    parser.add_argument("--creator-handle", required=True, help="Creator handle (e.g., @urmom_sushi)")
    parser.add_argument("--duration", required=True, type=float, help="Video duration in seconds")
    parser.add_argument("--task-id", required=True, help="Unique task identifier")
    parser.add_argument("--project-name", default="default", help="Project name")
    parser.add_argument("--output-base-dir", default="data", help="Base output directory")

    args = parser.parse_args()

    input_dict = VideoAnalyzerInput(
        video_gcs_path=args.video_gcs_path,
        video_local_path=args.video_local_path,
        platform=args.platform,
        creator_handle=args.creator_handle,
        duration=args.duration,
        project_name=args.project_name,
        output_base_dir=args.output_base_dir,
        task_id=args.task_id,
    )

    result_path = analyze_video(input_dict)
    print(f"Result saved to: {result_path}")

    with open(result_path, "r", encoding="utf-8") as f:
        result = json.load(f)
    print(f"  success: {result['success']}")
    if result["analysis"]:
        analysis = result["analysis"]
        hook = analysis.get("hook_opening", {})
        print(f"  hook_opening.first_frame_description: {hook.get('first_frame_description', '')[:80]}...")
        frames = analysis.get("recommended_frames", {}).get("frames", [])
        print(f"  recommended_frames.count: {len(frames)}")
    print(f"  frame_timestamps: {result['frame_timestamps'][:5]}{'...' if len(result['frame_timestamps']) > 5 else ''}")
    print(f"  cover_image_timestamps: {result['cover_image_timestamps']}")
    if result["error"]:
        print(f"  error: {result['error']}")


if __name__ == "__main__":
    import os
    main()