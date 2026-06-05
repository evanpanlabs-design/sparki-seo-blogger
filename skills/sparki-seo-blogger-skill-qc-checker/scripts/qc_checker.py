#!/usr/bin/env python3
"""Self-contained QC checker for Sparki SEO Blog articles.

Performs quality control on generated blog articles across 6 dimensions.
NO imports from src/agents/nodes/ - fully self-contained.
"""

import argparse
import json
import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Type Definitions (inline to avoid src/ imports)
# =============================================================================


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


class QCCheckerOutput(TypedDict):
    success: bool
    qc_result: QCResult | None
    error: str | None


# =============================================================================
# Storage Paths (minimal reimplementation)
# =============================================================================


BASE_PREFIX = "Sparki_SEO_Blog_Agent_V2"


def local_base(data_root: str, project_name: str) -> Path:
    return Path(data_root) / BASE_PREFIX / project_name


def local_qc_path(data_root: str, project_name: str, task_id: str) -> Path:
    return local_base(data_root, project_name) / "qc" / f"{task_id}_qc.json"


# =============================================================================
# JSON Response Parsing
# =============================================================================


def parse_json_response(response_text: str) -> dict:
    """Extract and parse JSON from LLM response text."""
    try:
        text = response_text.strip()
        if text.startswith("```json"):
            text = text[7:]
        if text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]

        parsed = json.loads(text.strip())
        logger.info(f"QC JSON parsed successfully, keys: {list(parsed.keys())}")

        validated = validate_qc_result(parsed)
        return validated
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse JSON response: {e}")
        logger.error(f"Response text was: {response_text[:500]}")
        return {
            "passed": False,
            "overall_score": 0.0,
            "dimensions": []
        }


def validate_qc_result(result: dict) -> dict:
    """Validate and normalize QC result to match expected schema."""
    required_dims = ["metadata", "seo_keywords", "fluency", "factuality", "non_generic", "replication_table"]

    validated = {
        "passed": result.get("passed", False),
        "overall_score": result.get("overall_score", 0.0),
        "dimensions": []
    }

    for dim_name in required_dims:
        dim_found = None
        for dim in result.get("dimensions", []):
            if dim.get("dimension") == dim_name:
                dim_found = dim
                break

        if dim_found:
            validated["dimensions"].append({
                "dimension": dim_name,
                "score": dim_found.get("score", 0.0),
                "issues": dim_found.get("issues", []),
                "suggestions": dim_found.get("suggestions", [])
            })
        else:
            validated["dimensions"].append({
                "dimension": dim_name,
                "score": 0.0,
                "issues": [],
                "suggestions": [f"Dimension {dim_name} was not evaluated"]
            })

    # Recalculate passed based on all dimensions >= 7.0
    all_passed = all(d["score"] >= 7.0 for d in validated["dimensions"])
    validated["passed"] = all_passed

    # Recalculate overall score as average
    if validated["dimensions"]:
        validated["overall_score"] = sum(d["score"] for d in validated["dimensions"]) / len(validated["dimensions"])

    return validated


# =============================================================================
# Prompt Loading
# =============================================================================


def load_prompt_template(prompt_path: Path) -> str:
    """Load QC prompt template from file."""
    with open(prompt_path, "r", encoding="utf-8") as f:
        return f.read()


def format_prompt(prompt_template: str, blog_content: str, metadata: dict, analysis_result: dict) -> str:
    """Format the prompt template with actual content."""
    metadata_str = json.dumps(metadata, indent=2, ensure_ascii=False)
    analysis_str = json.dumps(analysis_result, indent=2, ensure_ascii=False)

    formatted = prompt_template.replace("{blog_content}", blog_content)
    formatted = formatted.replace("{metadata}", metadata_str)
    formatted = formatted.replace("{analysis_result}", analysis_str)
    return formatted


# =============================================================================
# Gemini LLM Call
# =============================================================================


def call_gemini_llm(formatted_prompt: str) -> dict:
    """Call Gemini LLM for QC check."""
    try:
        from google import genai

        # Try to get GCP project from environment or use default
        project_id = os.environ.get("GCP_PROJECT_ID", "sparki-op")

        client = genai.Client(
            vertexai=True,
            project=project_id,
            location="global",
        )

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[formatted_prompt],
            config={
                "response_mime_type": "application/json",
            }
        )

        return parse_json_response(response.text)

    except Exception as e:
        logger.error(f"Gemini LLM call failed: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        raise


# =============================================================================
# Main QC Check Logic
# =============================================================================


def qc_check(
    article_markdown: str,
    metadata_json_path: str,
    analysis_json_path: str,
    project_name: str,
    task_id: str,
    data_root: str = "data",
) -> QCCheckerOutput:
    """Perform quality control on a blog article.

    Args:
        article_markdown: Path to article file OR inline markdown string
        metadata_json_path: Path to metadata JSON file
        analysis_json_path: Path to video analysis JSON file
        project_name: Project name (e.g., "test_instagram")
        task_id: Unique task identifier
        data_root: Root data directory (default: "data")

    Returns:
        QCCheckerOutput with success flag and qc_result
    """
    logger.info(f"Starting QC check for task {task_id}")

    # Resolve article_markdown (could be a file path or inline content)
    article_path = Path(article_markdown)
    if article_path.exists():
        logger.info(f"Loading article from file: {article_path}")
        with open(article_path, "r", encoding="utf-8") as f:
            article_content = f.read()
    else:
        logger.info("Using article_markdown as inline content")
        article_content = article_markdown

    # Load metadata and analysis
    try:
        with open(metadata_json_path, "r", encoding="utf-8") as f:
            metadata = json.load(f)
    except Exception as e:
        logger.error(f"Failed to load metadata: {e}")
        return QCCheckerOutput(
            success=False,
            qc_result=None,
            error=f"Failed to load metadata: {e}"
        )

    try:
        with open(analysis_json_path, "r", encoding="utf-8") as f:
            analysis_result = json.load(f)
    except Exception as e:
        logger.error(f"Failed to load analysis result: {e}")
        return QCCheckerOutput(
            success=False,
            qc_result=None,
            error=f"Failed to load analysis result: {e}"
        )

    # Load QC prompt template
    script_dir = Path(__file__).parent
    prompt_path = script_dir / "assets" / "prompts" / "qc_check_unified.txt"

    if not prompt_path.exists():
        # Fallback to project root location
        project_root = script_dir.parent.parent
        prompt_path = project_root / "assets" / "prompts" / "qc_check_unified.txt"

    try:
        qc_prompt = load_prompt_template(prompt_path)
    except Exception as e:
        logger.error(f"Failed to load QC prompt: {e}")
        return QCCheckerOutput(
            success=False,
            qc_result=None,
            error=f"Failed to load QC prompt: {e}"
        )

    # Format the prompt with actual content
    formatted_prompt = format_prompt(qc_prompt, article_content, metadata, analysis_result)

    # Call LLM for QC check
    try:
        qc_result = call_gemini_llm(formatted_prompt)
    except Exception as e:
        return QCCheckerOutput(
            success=False,
            qc_result=None,
            error=f"QC check failed: {e}"
        )

    # Enrich the QC result with timestamp
    qc_result["checked_at"] = datetime.now(timezone.utc).isoformat()

    # Determine if revision is needed
    revision_needed = not qc_result.get("passed", False)

    logger.info(
        f"QC check completed for task {task_id}: "
        f"passed={qc_result.get('passed')}, "
        f"overall_score={qc_result.get('overall_score'):.1f}, "
        f"revision_needed={revision_needed}"
    )

    # Save QC result to file
    try:
        qc_output_dir = local_base(data_root, project_name) / "qc"
        qc_output_dir.mkdir(parents=True, exist_ok=True)

        output_path = qc_output_dir / f"{task_id}_qc.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump({
                "task_id": task_id,
                "success": True,
                "qc_result": qc_result,
                "revision_needed": revision_needed
            }, f, indent=2, ensure_ascii=False)

        logger.info(f"QC result saved to {output_path}")

    except Exception as e:
        logger.error(f"Failed to save QC result: {e}")

    return QCCheckerOutput(
        success=True,
        qc_result=qc_result,
        error=None
    )


# =============================================================================
# CLI Entry Point
# =============================================================================


def main():
    parser = argparse.ArgumentParser(
        description="QC Checker for Sparki SEO Blog articles"
    )
    parser.add_argument(
        "--article-markdown",
        required=True,
        help="Path to article markdown file OR inline markdown string",
    )
    parser.add_argument(
        "--metadata-json-path",
        required=True,
        help="Path to metadata JSON file",
    )
    parser.add_argument(
        "--analysis-json-path",
        required=True,
        help="Path to video analysis JSON file",
    )
    parser.add_argument(
        "--task-id",
        required=True,
        help="Unique task identifier",
    )
    parser.add_argument(
        "--project-name",
        required=True,
        help="Project name (e.g., test_instagram)",
    )
    parser.add_argument(
        "--data-root",
        default="data",
        help="Root data directory (default: data)",
    )

    args = parser.parse_args()

    result = qc_check(
        article_markdown=args.article_markdown,
        metadata_json_path=args.metadata_json_path,
        analysis_json_path=args.analysis_json_path,
        project_name=args.project_name,
        task_id=args.task_id,
        data_root=args.data_root,
    )

    print(json.dumps(result, indent=2, ensure_ascii=False))

    # Exit with error code if QC failed
    if not result["success"] or not result["qc_result"]["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()