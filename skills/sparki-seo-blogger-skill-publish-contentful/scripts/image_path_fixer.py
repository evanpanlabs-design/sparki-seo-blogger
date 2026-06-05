#!/usr/bin/env python3
"""Standalone image path rewrite utility.

Rewrites relative image paths in markdown for Contentful compatibility:
- Bare filenames (no "../" prefix) → ../frames/{task_id}/filename
- Stale ../frames/ paths → ../frames/{task_id}/ with current task_id
- Absolute URLs and already-correct relative paths left unchanged.

Usage:
    python scripts/image_path_fixer.py \
        --markdown <path_or_string> \
        --task-id <id> \
        [--dry-run]

Output: rewritten markdown (printed to stdout)
"""

import os
import re
import sys
from pathlib import Path


def rewrite_image_paths(md_text: str, task_id: str) -> str:
    """Rewrite relative image paths for Contentful compatibility.

    Rules:
    - http:// / https:// → left unchanged
    - ../frames/...     → rewritten to ../frames/{task_id}/basename
    - ../*/              → left unchanged (sibling dirs)
    - bare filename      → rewritten to ../frames/{task_id}/filename
    - absolute paths     → left unchanged
    """
    def _replace(match):
        alt_text = match.group(1)
        img_path = match.group(2)

        # Leave remote URLs alone
        if img_path.startswith("http://") or img_path.startswith("https://"):
            return match.group(0)

        # Leave sibling-relative paths (e.g. ../other/) alone
        if img_path.startswith("../") and not img_path.startswith("../frames/"):
            return match.group(0)

        # Leave absolute paths alone
        if os.path.isabs(img_path):
            return match.group(0)

        # Bare filename → ../frames/{task_id}/filename
        if not img_path.startswith("../"):
            return f"![{alt_text}](../frames/{task_id}/{img_path})"

        # ../frames/ path → replace task_id segment
        # e.g. ../frames/old_task/cover.jpg → ../frames/{task_id}/cover.jpg
        if img_path.startswith("../frames/"):
            basename = Path(img_path).name
            return f"![{alt_text}](../frames/{task_id}/{basename})"

        return match.group(0)

    return re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _replace, md_text)


def main():
    import argparse
    import os

    parser = argparse.ArgumentParser(description="Rewrite image paths in markdown")
    parser.add_argument("--markdown", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    md_path = Path(args.markdown)
    if md_path.exists():
        md_text = md_path.read_text(encoding="utf-8")
    else:
        md_text = args.markdown

    rewritten = rewrite_image_paths(md_text, args.task_id)

    if args.dry_run:
        print("=== Original ===")
        print(md_text)
        print("\n=== Rewritten ===")
        print(rewritten)
    else:
        print(rewritten)


if __name__ == "__main__":
    main()