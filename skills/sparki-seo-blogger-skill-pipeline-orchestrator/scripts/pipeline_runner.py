#!/usr/bin/env python3
"""Self-contained pipeline orchestrator for Sparki SEO Blog Agent.

Orchestrates all 7 pipeline skills in sequence, passing a shared PipelineState
dict between stages. Writes per-stage result JSONs for observability.

Usage:
    python scripts/pipeline_runner.py --video-url <url> [--project-name <name>] \
        [--task-id <id>] [--seo-keywords <comma-separated>]

Pipeline stages:
    download → scrape_metadata → analyze → write_article → qc_check
                                                              ↓ (passed)
                                                            publish
                                                              ↓ (failed, attempts < 2)
                                                            rewrite → qc_check (loop)
"""

import argparse
import json
import logging
import os
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, TypedDict

# =============================================================================
# Storage Paths (inline — no src/ imports)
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


def local_metadata_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "metadata_result" / f"{task_id}_meta.json"


def local_analysis_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "analysis_result" / f"{task_id}_analysis.json"


def local_qc_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "qc" / f"{task_id}_qc.json"


def local_article_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "articles" / f"{task_id}_article.md"


def local_frames_dir(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "frames" / task_id


def local_stage_result_path(data_root: str, project_name: str, task_id: str, stage: str) -> Path:
    return local_base(data_root, project_name) / "pipeline_status" / f"{task_id}_{stage}.json"


def ensure_dirs(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


# =============================================================================
# Config (inline — no src/config imports)
# =============================================================================

GCS_BUCKET = os.environ.get("GCS_BUCKET", "sparki-op-test")
DATA_ROOT = os.environ.get("DATA_ROOT", "data")
SKILL_VIDEO_DOWNLOADER = Path(__file__).parent.parent / "sparki-seo-blogger-skill-video-downloader" / "scripts" / "video_downloader.py"
SKILL_SCRAPE_METADATA = Path(__file__).parent.parent / "sparki-seo-blogger-skill-scrape-metadata" / "scripts" / "metadata_scraper.py"
SKILL_WRITE_ARTICLE = Path(__file__).parent.parent / "sparki-seo-blogger-skill-write-article" / "scripts" / "frame_extractor.py"
SKILL_QC_CHECKER = Path(__file__).parent.parent / "sparki-seo-blogger-skill-qc-checker" / "scripts" / "qc_checker.py"


# =============================================================================
# Pipeline State TypedDicts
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


class KeyMoment(TypedDict):
    timestamp: float
    description: str
    importance: str
    reason: str


class VideoAnalysisResult(TypedDict):
    narrative_structure: str
    key_moments: list[KeyMoment]
    subtitle_summary: str
    music_description: str
    visual_highlights: list[str]
    rhythm_analysis: str
    pacing_notes: str
    recommended_timestamps: list[float]
    extracted_keywords: list[str]
    raw_analysis: str


class Issue(TypedDict):
    location: str
    original: str
    problem: str
    suggestion: str
    revised: str | None


class DimensionResult(TypedDict):
    dimension: str
    score: float
    issues: list[Issue]
    suggestions: list[str]


class QCResult(TypedDict):
    passed: bool
    overall_score: float
    dimensions: list[DimensionResult]
    checked_at: str


class PipelineState(TypedDict):
    task_id: str
    project_name: str
    status: str
    video_url: str
    video_local_path: str
    video_gcs_path: str
    video_metadata: VideoMetadata
    analysis_result: VideoAnalysisResult
    frame_timestamps: list[float]
    frame_local_paths: list[str]
    frame_gcs_paths: list[str]
    article_markdown: str
    article_word_count: int
    qc_result: QCResult | None
    qc_attempts: int
    qc_passed: bool
    revision_needed: bool
    cms_draft_url: str
    logs: list[str]
    errors: list[str]


class PipelineNodeResult(TypedDict):
    success: bool
    task_id: str
    stage: str
    status: str
    progress: float
    message: str
    data: dict | None
    error: str | None
    timestamp: str
    can_retry: bool


# =============================================================================
# Stage Progress Map
# =============================================================================

STAGE_PROGRESS = {
    "download":        (0.05, 0.15),
    "scrape_metadata":  (0.18, 0.25),
    "analyze":         (0.28, 0.45),
    "write_article":   (0.48, 0.65),
    "qc_check":        (0.68, 0.85),
    "rewrite":         (0.78, 0.82),
    "publish":         (0.88, 0.95),
    "done":            (1.00, 1.00),
}


# =============================================================================
# Helpers
# =============================================================================

def default_progress_callback(progress: float, stage: str, message: str) -> None:
    print(f"[{stage}] {message}", file=sys.stderr)


def _report(state: PipelineState, stage: str, message: str) -> None:
    progress = STAGE_PROGRESS.get(stage, (0.0, 1.0))[1]
    callback = state.get("progress_callback") or default_progress_callback
    try:
        callback(progress, stage, message)
    except Exception:
        pass


def _save_stage_result(
    state: PipelineState,
    stage: str,
    success: bool,
    message: str,
    data: dict | None = None,
    error: str | None = None,
    can_retry: bool = True,
) -> None:
    task_id = state["task_id"]
    project_name = state["project_name"]
    progress = STAGE_PROGRESS.get(stage, (0.0, 1.0))[1]
    result_path = local_stage_result_path(DATA_ROOT, project_name, task_id, stage)
    ensure_dirs(result_path)
    result: PipelineNodeResult = {
        "success": success,
        "task_id": task_id,
        "stage": stage,
        "status": "completed" if success else "failed",
        "progress": progress,
        "message": message,
        "data": data or {},
        "error": error,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "can_retry": can_retry,
    }
    with open(result_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)


def _log(state: PipelineState, message: str) -> None:
    state["logs"].append(f"[{datetime.now(timezone.utc).isoformat()}] {message}")


def _run_skill_script(script_path: Path, args: list[str]) -> dict:
    """Run a skill script and return its JSON result."""
    cmd = [sys.executable, str(script_path)] + args
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=600,
    )
    stdout = result.stdout.strip()
    # Scripts write result JSON to stdout or to a well-known path — parse last line as JSON
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                pass
    # Fallback: return success=False with stderr
    return {
        "success": False,
        "error": result.stderr or f"Script exited with code {result.returncode}",
    }


# =============================================================================
# Pipeline Stages
# =============================================================================

def stage_download(state: PipelineState) -> bool:
    """Download video via yt-dlp."""
    task_id = state["task_id"]
    project_name = state["project_name"]
    video_url = state["video_url"]

    _report(state, "download", "开始下载视频...")
    _log(state, "Starting download")

    try:
        result = _run_skill_script(SKILL_VIDEO_DOWNLOADER, [
            "--video-url", video_url,
            "--task-id", task_id,
            "--project-name", project_name,
        ])

        if result.get("success"):
            state["video_local_path"] = result.get("local_video_path", "")
            state["video_gcs_path"] = result.get("gcs_video_path", "")
            _log(state, "Download completed")
            _report(state, "download", f"视频下载完成: {Path(state['video_local_path']).name}")
            _save_stage_result(state, "download", True,
                "Video downloaded successfully",
                data={"local_path": state["video_local_path"], "gcs_path": state["video_gcs_path"]})
            return True
        else:
            state["errors"].append(f"Download failed: {result.get('error')}")
            state["status"] = "failed"
            _log(state, f"Download failed: {result.get('error')}")
            _save_stage_result(state, "download", False,
                f"Download failed: {result.get('error')}",
                error=result.get("error"))
            return False
    except Exception as e:
        state["errors"].append(str(e))
        state["status"] = "failed"
        _log(state, f"Download error: {e}")
        _save_stage_result(state, "download", False, f"Download error: {e}", error=str(e))
        return False


def stage_scrape_metadata(state: PipelineState) -> bool:
    """Scrape video and creator metadata."""
    task_id = state["task_id"]
    project_name = state["project_name"]
    video_url = state["video_url"]

    _report(state, "scrape_metadata", "正在爬取元数据...")
    _log(state, "Starting metadata scraping")

    try:
        result = _run_skill_script(SKILL_SCRAPE_METADATA, [
            "--video-url", video_url,
            "--task-id", task_id,
            "--project-name", project_name,
        ])

        if result.get("success"):
            state["video_metadata"] = result.get("metadata", {})
            author = state["video_metadata"].get("author_name", "unknown")
            _log(state, f"Metadata scraped for @{author}")
            _report(state, "scrape_metadata", f"@{author} 元数据爬取完成")
            _save_stage_result(state, "scrape_metadata", True,
                "Metadata extracted successfully",
                data={"metadata": state["video_metadata"]})
            return True
        else:
            state["errors"].append(f"Metadata scrape failed: {result.get('error')}")
            state["status"] = "failed"
            _log(state, f"Metadata scrape failed: {result.get('error')}")
            _save_stage_result(state, "scrape_metadata", False,
                f"Metadata scrape failed: {result.get('error')}",
                error=result.get("error"))
            return False
    except Exception as e:
        state["errors"].append(str(e))
        state["status"] = "failed"
        _log(state, f"Metadata scrape error: {e}")
        _save_stage_result(state, "scrape_metadata", False, f"Metadata scrape error: {e}", error=str(e))
        return False


def stage_analyze(state: PipelineState) -> bool:
    """Analyze video with Gemini Vertex AI."""
    task_id = state["task_id"]
    project_name = state["project_name"]
    video_gcs_path = state.get("video_gcs_path", "")
    video_local_path = state.get("video_local_path", "")
    video_metadata = state.get("video_metadata", {})

    _report(state, "analyze", "正在分析视频 (Gemini 多模态)...")
    _log(state, "Starting video analysis")

    platform = video_metadata.get("platform", "instagram")
    creator_handle = f"@{video_metadata.get('author_name', 'unknown')}"
    duration = video_metadata.get("video_duration", 60.0)

    try:
        result = _run_skill_script(SKILL_WRITE_ARTICLE, [
            "--video-gcs-path", video_gcs_path,
            "--video-local-path", video_local_path,
            "--platform", platform,
            "--creator-handle", creator_handle,
            "--duration", str(duration),
            "--project-name", project_name,
            "--task-id", task_id,
        ])

        if result.get("success"):
            state["analysis_result"] = result.get("analysis", {})
            state["frame_timestamps"] = result.get("frame_timestamps", [])
            _log(state, f"Video analyzed, {len(state['frame_timestamps'])} key moments")
            _report(state, "analyze", f"分析完成，提取 {len(state['frame_timestamps'])} 个关键时刻")
            _save_stage_result(state, "analyze", True,
                "Video analyzed successfully",
                data={
                    "analysis": state["analysis_result"],
                    "frame_timestamps": state["frame_timestamps"],
                    "cover_timestamps": result.get("cover_image_timestamps", []),
                })
            return True
        else:
            state["errors"].append(f"Video analysis failed: {result.get('error')}")
            state["status"] = "failed"
            _log(state, f"Video analysis failed: {result.get('error')}")
            _save_stage_result(state, "analyze", False,
                f"Video analysis failed: {result.get('error')}",
                error=result.get("error"))
            return False
    except Exception as e:
        state["errors"].append(str(e))
        state["status"] = "failed"
        _log(state, f"Video analysis error: {e}")
        _save_stage_result(state, "analyze", False, f"Video analysis error: {e}", error=str(e))
        return False


def stage_write_article(state: PipelineState) -> bool:
    """Generate blog article with Gemini."""
    task_id = state["task_id"]
    project_name = state["project_name"]
    frame_timestamps = state.get("frame_timestamps", [])
    analysis_result = state.get("analysis_result", {})

    metadata_path = str(local_metadata_path(DATA_ROOT, project_name, task_id))
    analysis_path = str(local_analysis_path(DATA_ROOT, project_name, task_id))

    cover_timestamps = []
    if analysis_result and isinstance(analysis_result, dict):
        cover_timestamps = analysis_result.get("cover_image_timestamps", [])
        if isinstance(cover_timestamps, dict):
            cover_timestamps = cover_timestamps.get("timestamps", [])

    seo_keywords = []
    if analysis_result and isinstance(analysis_result, dict):
        seo_keywords = analysis_result.get("extracted_keywords", [])

    _report(state, "write_article", "正在撰写文章...")
    _log(state, "Starting article writing")

    try:
        args = [
            "--metadata-json-path", metadata_path,
            "--analysis-json-path", analysis_path,
            "--project-name", project_name,
            "--output-base-dir", DATA_ROOT,
            "--task-id", task_id,
        ]
        for ts in frame_timestamps:
            args.extend(["--frame-timestamps", str(ts)])
        for ts in cover_timestamps:
            args.extend(["--cover-image-timestamps", str(ts)])
        for kw in seo_keywords:
            args.extend(["--seo-keywords", kw])

        result = _run_skill_script(SKILL_WRITE_ARTICLE, args)

        if result.get("success"):
            state["article_markdown"] = result.get("article_markdown", "")
            state["article_word_count"] = result.get("word_count", 0)
            _log(state, f"Article written ({state['article_word_count']} words)")
            _report(state, "write_article", f"文章撰写完成 ({state['article_word_count']} 字)")
            _save_stage_result(state, "write_article", True,
                f"Article written successfully ({state['article_word_count']} words)",
                data={
                    "article_markdown": state["article_markdown"],
                    "word_count": state["article_word_count"],
                })
            return True
        else:
            state["errors"].append(f"Article writing failed: {result.get('error')}")
            state["status"] = "failed"
            _log(state, f"Article writing failed: {result.get('error')}")
            _save_stage_result(state, "write_article", False,
                f"Article writing failed: {result.get('error')}",
                error=result.get("error"))
            return False
    except Exception as e:
        state["errors"].append(str(e))
        state["status"] = "failed"
        _log(state, f"Article writing error: {e}")
        _save_stage_result(state, "write_article", False, f"Article writing error: {e}", error=str(e))
        return False


def stage_qc_check(state: PipelineState) -> bool:
    """Quality control check."""
    task_id = state["task_id"]
    project_name = state["project_name"]
    article_markdown = state.get("article_markdown", "")

    metadata_path = str(local_metadata_path(DATA_ROOT, project_name, task_id))
    analysis_path = str(local_analysis_path(DATA_ROOT, project_name, task_id))

    _report(state, "qc_check", "正在质检检查...")
    _log(state, "Starting QC check")

    try:
        result = _run_skill_script(SKILL_QC_CHECKER, [
            "--article-markdown", article_markdown,
            "--metadata-json-path", metadata_path,
            "--analysis-json-path", analysis_path,
            "--project-name", project_name,
            "--task-id", task_id,
        ])

        if result.get("success") and result.get("qc_result"):
            qc_result = result["qc_result"]
            state["qc_result"] = qc_result
            state["qc_attempts"] += 1
            state["qc_passed"] = qc_result.get("passed", False)

            if state["qc_passed"]:
                state["status"] = "publish"
                score = qc_result.get("overall_score", 0)
                _log(state, f"QC passed (score: {score:.1f})")
                _report(state, "qc_check", f"QC 通过 ({score:.0f}/100)")
            else:
                state["status"] = "rewrite"
                score = qc_result.get("overall_score", 0)
                _log(state, f"QC failed (score: {score:.1f}), needs rewrite")
                _report(state, "qc_check", f"QC 未通过 ({score:.0f}/100)，正在重写...")

            _save_stage_result(state, "qc_check", True,
                f"QC check completed: {'passed' if state['qc_passed'] else 'needs rewrite'}",
                data={
                    "qc_result": qc_result,
                    "qc_attempts": state["qc_attempts"],
                    "qc_passed": state["qc_passed"],
                })
            return True
        else:
            state["errors"].append(f"QC check failed: {result.get('error')}")
            state["status"] = "failed"
            _log(state, f"QC check failed: {result.get('error')}")
            _save_stage_result(state, "qc_check", False,
                f"QC check failed: {result.get('error')}",
                error=result.get("error"))
            return False
    except Exception as e:
        state["errors"].append(str(e))
        state["status"] = "failed"
        _log(state, f"QC check error: {e}")
        _save_stage_result(state, "qc_check", False, f"QC check error: {e}", error=str(e))
        return False


def stage_rewrite(state: PipelineState) -> bool:
    """Rewrite article based on QC feedback."""
    task_id = state["task_id"]
    project_name = state["project_name"]
    article_markdown = state.get("article_markdown", "")
    qc_result = state.get("qc_result")

    _report(state, "rewrite", f"正在根据QC反馈重写 (第{state['qc_attempts']}次)...")
    _log(state, f"Starting article rewrite (attempt {state['qc_attempts']})")

    try:
        # Call rewrite via the article writer skill (frame_extractor handles rewrite sub-command)
        result = _run_skill_script(SKILL_WRITE_ARTICLE, [
            "--rewrite",
            "--article-markdown", article_markdown,
            "--qc-result-json", json.dumps(qc_result) if qc_result else "{}",
            "--project-name", project_name,
            "--task-id", task_id,
        ])

        if result.get("success"):
            state["article_markdown"] = result.get("revised_article", article_markdown)
            _log(state, "Article rewritten")
            _report(state, "rewrite", "文章重写完成")
            _save_stage_result(state, "rewrite", True,
                "Article rewritten successfully",
                data={"revisions_applied": result.get("revisions_applied", [])})
            return True
        else:
            state["errors"].append(f"Article rewrite failed: {result.get('error')}")
            # Rewrite failure does not halt pipeline
            _log(state, f"Article rewrite failed but continuing: {result.get('error')}")
            _save_stage_result(state, "rewrite", False,
                f"Article rewrite failed: {result.get('error')}",
                error=result.get("error"),
                can_retry=False)
            return False
    except Exception as e:
        state["errors"].append(str(e))
        _log(state, f"Article rewrite error: {e}")
        _save_stage_result(state, "rewrite", False, f"Article rewrite error: {e}", error=str(e), can_retry=False)
        return False


def stage_publish(state: PipelineState) -> bool:
    """Publish article to Contentful CMS."""
    task_id = state["task_id"]
    project_name = state["project_name"]

    _report(state, "publish", "正在发布到 Contentful...")
    _log(state, "Starting CMS publish")

    try:
        import importlib
        spec = importlib.util.spec_from_file_location(
            "contentful_publisher",
            Path(__file__).parent.parent.parent / "src" / "agents" / "master" / "contentful_publisher.py"
        )
        publisher_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publisher_module)
        get_publisher = publisher_module.get_contentful_publisher
        publisher = get_publisher()

        pub_result = publisher.publish_article(
            article_markdown=state["article_markdown"],
            metadata=state.get("video_metadata", {}),
            project_name=project_name,
            task_id=task_id,
        )

        if pub_result.get("success"):
            state["cms_draft_url"] = pub_result.get("cms_draft_url", "")
            _log(state, f"CMS publish successful: {state['cms_draft_url']}")
            _report(state, "publish", f"发布到 Contentful 完成")
            _save_stage_result(state, "publish", True,
                f"Published to Contentful: {pub_result.get('article_id')}",
                data={
                    "cms_draft_url": state["cms_draft_url"],
                    "article_id": pub_result.get("article_id"),
                })
            return True
        else:
            _log(state, f"CMS publish failed: {pub_result.get('error')}")
            _save_stage_result(state, "publish", False,
                f"CMS publish failed: {pub_result.get('error')}",
                error=pub_result.get("error"))
            return False
    except Exception as e:
        _log(state, f"CMS publish error: {e}")
        _save_stage_result(state, "publish", False, f"CMS publish error: {e}", error=str(e))
        return False


# =============================================================================
# Pipeline Orchestrator
# =============================================================================

MAX_QC_LOOPS = 1  # rewrite → qc_check loop cap


def run_pipeline(
    video_url: str,
    project_name: str = "default",
    task_id: str | None = None,
    seo_keywords: list[str] | None = None,
    progress_callback: Callable[[float, str, str], None] | None = None,
) -> PipelineState:
    """Run the complete video-to-blog pipeline."""

    if not task_id:
        task_id = str(uuid.uuid4())[:8]

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        stream=sys.stderr,
    )
    logger = logging.getLogger("pipeline_runner")

    state: PipelineState = {
        "task_id": task_id,
        "project_name": project_name,
        "status": "pending",
        "video_url": video_url,
        "video_local_path": "",
        "video_gcs_path": "",
        "video_metadata": {},
        "analysis_result": {},
        "frame_timestamps": [],
        "frame_local_paths": [],
        "frame_gcs_paths": [],
        "article_markdown": "",
        "article_word_count": 0,
        "qc_result": None,
        "qc_attempts": 0,
        "qc_passed": False,
        "revision_needed": False,
        "cms_draft_url": "",
        "logs": [f"[{datetime.now(timezone.utc).isoformat()}] Pipeline started"],
        "errors": [],
        "progress_callback": progress_callback,
    }

    logger.info(f"[{task_id}] Starting pipeline for {video_url}")

    # ---- download ----
    if state["status"] == "failed":
        return _finish(state)
    if not stage_download(state):
        return _finish(state)

    # ---- scrape_metadata ----
    if state["status"] == "failed":
        return _finish(state)
    if not stage_scrape_metadata(state):
        return _finish(state)

    # ---- analyze ----
    if state["status"] == "failed":
        return _finish(state)
    if not stage_analyze(state):
        return _finish(state)

    # ---- write_article ----
    if state["status"] == "failed":
        return _finish(state)
    if not stage_write_article(state):
        return _finish(state)

    # ---- qc_check (with optional rewrite loop) ----
    if state["status"] == "failed":
        return _finish(state)
    if not stage_qc_check(state):
        return _finish(state)

    # QC → rewrite loop (max 1 iteration)
    qc_loop_count = 0
    while not state["qc_passed"] and state["qc_attempts"] <= MAX_QC_LOOPS and state["status"] == "rewrite":
        qc_loop_count += 1
        logger.info(f"[{task_id}] QC rewrite loop iteration {qc_loop_count}")

        if not stage_rewrite(state):
            # Rewrite failed — continue to publish anyway per contract
            break

        # Re-run QC check after rewrite
        if not stage_qc_check(state):
            break

        if state["qc_passed"]:
            break

    # ---- publish ----
    if not stage_publish(state):
        # Publish failure does not mark pipeline as failed per contract
        pass

    return _finish(state)


def _finish(state: PipelineState) -> PipelineState:
    state["status"] = "done" if state["status"] != "failed" else "failed"
    state["logs"].append(f"[{datetime.now(timezone.utc).isoformat()}] Pipeline completed with status={state['status']}")
    _report(state, "done", "全部完成")
    _save_stage_result(state, "done", state["status"] == "done",
        f"Pipeline completed with status={state['status']}",
        data={"final_status": state["status"]})
    return state


# =============================================================================
# CLI Entry Point
# =============================================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sparki SEO Blog Pipeline Orchestrator")
    parser.add_argument("--video-url", required=True, help="Video URL (TikTok or Instagram)")
    parser.add_argument("--project-name", default="default", help="Project namespace")
    parser.add_argument("--task-id", help="Task ID (auto-generated if omitted)")
    parser.add_argument("--seo-keywords", help="Comma-separated SEO keywords")
    parser.add_argument("--log-level", default="INFO", help="Logging level")

    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    seo_kw = []
    if args.seo_keywords:
        seo_kw = [kw.strip() for kw in args.seo_keywords.split(",") if kw.strip()]

    result = run_pipeline(
        video_url=args.video_url,
        project_name=args.project_name,
        task_id=args.task_id,
        seo_keywords=seo_kw,
    )

    print("\n" + "=" * 60)
    print("PIPELINE RESULT")
    print("=" * 60)
    print(f"Task ID:     {result['task_id']}")
    print(f"Status:      {result['status']}")
    print(f"QC Passed:   {result['qc_passed']}")
    print(f"QC Attempts: {result['qc_attempts']}")
    print(f"Word Count:  {result['article_word_count']}")
    print(f"Errors:      {len(result['errors'])}")
    print(f"CMS URL:     {result['cms_draft_url']}")

    if result["errors"]:
        print("\nErrors:")
        for err in result["errors"]:
            print(f"  - {err}")

    print("\nLogs:")
    for log in result["logs"]:
        print(f"  {log}")