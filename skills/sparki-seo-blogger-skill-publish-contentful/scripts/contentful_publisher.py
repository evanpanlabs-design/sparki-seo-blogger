#!/usr/bin/env python3
"""Contentful publisher CLI — publishes blog articles to Contentful CMS.

Usage:
    python scripts/contentful_publisher.py \
        --article-markdown <path_or_string> \
        --metadata-json <path> \
        --task-id <id> \
        --project-name <name> \
        --contentful-space-id <id> \
        --contentful-token <token> \
        --contentful-env <env>
"""

import base64
import json
import logging
import os
import re
import subprocess
import sys
import time
import uuid
import urllib.error
import urllib.request
from pathlib import Path

# Add project root to path to import storage_paths
sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from src.storage.storage_paths import StoragePaths

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

LOCALE = "en-US"
CALL_INTERVAL = 0.15
_last_call = 0.0

# External script dependency — documented in SKILL.md
CONTENTFUL_PUBLISH_EXTERNAL = Path("E:/2027_GET_A_JOB/Get_An_AI_Job/视界Sparki/09_ContentfulAuto/contentful_publish.py")


def _api_request(url, method="GET", data=None, headers=None, timeout=30, token=None):
    """Make a Contentful API request with rate limiting."""
    global _last_call
    elapsed = time.time() - _last_call
    if elapsed < CALL_INTERVAL:
        time.sleep(CALL_INTERVAL - elapsed)

    token = token or os.environ.get("CONTENTFUL_ACCESS_TOKEN", "")
    hdrs = {"Authorization": f"Bearer {token}"}
    if headers:
        hdrs.update(headers)

    body = None
    if data is not None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8") if isinstance(data, (dict, list)) else data
        if "Content-Type" not in hdrs:
            hdrs["Content-Type"] = "application/vnd.contentful.management.v1+json"

    req = urllib.request.Request(url, data=body, method=method, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _last_call = time.time()
            if resp.status == 204:
                return {"_status": 204}
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        _last_call = time.time()
        err_body = e.read().decode("utf-8")
        raise RuntimeError(f"HTTP {e.code} on {method} {url}: {err_body}") from e


class ContentfulPublisher:
    """Manages Contentful publishing with credentials."""

    def __init__(self, space_id: str, env: str, token: str):
        self.space_id = space_id
        self.env = env
        self.token = token
        self.locale = LOCALE
        self.api_base = f"https://api.contentful.com/spaces/{space_id}/environments/{env}"
        self.upload_base = f"https://upload.contentful.com/spaces/{space_id}"

    def _upload_cover_asset(self, cover_local_path: str) -> str | None:
        """Upload a local cover image to Contentful and return the asset ID.

        Steps: Upload binary → Create Asset → Process → Publish → Return asset ID.
        """
        path = Path(cover_local_path)
        if not path.exists():
            logger.warning(f"Cover image not found: {cover_local_path}")
            return None

        file_name = path.name
        content_type = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        asset_id = f"cov_{uuid.uuid4().hex[:12]}"

        # Step 1: Upload binary
        upload_url = f"{self.upload_base}/uploads"
        req = urllib.request.Request(
            upload_url,
            data=path.read_bytes(),
            method="POST",
            headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/octet-stream"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                upload_result = json.loads(resp.read().decode("utf-8"))
                upload_id = upload_result["sys"]["id"]
        except Exception as e:
            logger.error(f"Cover image upload failed: {e}")
            return None

        # Step 2: Create Asset entity
        asset_body = {
            "fields": {
                "title": {"en-US": file_name},
                "description": {"en-US": file_name},
                "file": {
                    "en-US": {
                        "contentType": content_type,
                        "fileName": file_name,
                        "uploadFrom": {"sys": {"type": "Link", "linkType": "Upload", "id": upload_id}},
                    }
                },
            }
        }
        try:
            _api_request(
                f"{self.api_base}/assets/{asset_id}",
                method="PUT",
                data=asset_body,
                token=self.token,
            )
        except Exception as e:
            logger.error(f"Failed to create cover asset entity: {e}")
            return None

        # Step 3: Trigger processing
        time.sleep(1)
        try:
            _api_request(
                f"{self.api_base}/assets/{asset_id}/files/{LOCALE}/process",
                method="PUT",
                token=self.token,
            )
        except Exception:
            pass

        # Step 4: Wait for processing then publish
        for _ in range(10):
            time.sleep(2)
            try:
                asset = _api_request(f"{self.api_base}/assets/{asset_id}", token=self.token)
                if asset.get("fields", {}).get("file", {}).get(LOCALE, {}).get("url"):
                    version = asset["sys"]["version"]
                    _api_request(
                        f"{self.api_base}/assets/{asset_id}/published",
                        method="PUT",
                        headers={"X-Contentful-Version": str(version)},
                        token=self.token,
                    )
                    logger.info(f"Cover asset uploaded and published: {asset_id}")
                    return asset_id
            except Exception:
                pass

        logger.warning(f"Cover asset {asset_id} created but processing timed out")
        return asset_id

    def _parse_markdown(self, md_text: str) -> tuple[dict, str]:
        """Parse markdown file into metadata dict and body text."""
        meta = {}
        text = md_text

        if md_text.startswith("---"):
            parts = md_text.split("---", 2)
            if len(parts) >= 3:
                fm_text = parts[1].strip()
                text = parts[2].strip()
                for line in fm_text.splitlines():
                    if ":" in line:
                        key, val = line.split(":", 1)
                        val = val.strip().strip('"').strip("'")
                        if val.startswith("[") and val.endswith("]"):
                            val = [v.strip().strip('"').strip("'") for v in val[1:-1].split(",")]
                        meta[key.strip()] = val

        if "title" not in meta:
            if "seoTitle" in meta:
                meta["title"] = meta["seoTitle"]
            else:
                m = re.match(r"^#\s+(.+)", text, re.MULTILINE)
                if m:
                    meta["title"] = m.group(1).strip()

        if "slug" not in meta:
            slug = meta.get("title", "untitled").lower()
            slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
            slug = slug[:80]
            meta["slug"] = slug

        meta.setdefault("author", "Sparki Team")
        meta.setdefault("publishDate", time.strftime("%Y-%m-%dT00:00+08:00"))
        meta.setdefault("category", "Video Editing")
        meta.setdefault("tags", [])
        meta.setdefault("seoTitle", meta.get("title", ""))
        meta.setdefault("seoDescription", "")
        meta.setdefault("seoKeywords", [])
        meta.setdefault("excerpt", "")

        if not meta["excerpt"]:
            paragraphs = re.split(r"\n{2,}", text)
            for p in paragraphs:
                p_clean = re.sub(r"^[#>\-|].*", "", p.strip(), flags=re.MULTILINE).strip()
                p_clean = re.sub(r"!\[.*?\]\(.*?\)", "", p_clean).strip()
                p_clean = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", p_clean).strip()
                p_clean = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", p_clean).strip()
                if len(p_clean) > 30:
                    meta["excerpt"] = p_clean[:300]
                    break

        return meta, text

    def publish_article(
        self,
        article_markdown: str,
        task_id: str,
        project_name: str,
    ) -> dict:
        """Publish article to Contentful. Returns result dict."""
        try:
            # Fix image paths: bare filenames → ../frames/{task_id}/filename
            def _fix_image_path(match):
                alt_text, img_path = match.group(1), match.group(2)
                if img_path.startswith("http"):
                    return f"![{alt_text}]({img_path})"
                if not img_path.startswith("../") and not os.path.isabs(img_path):
                    return f"![{alt_text}](../frames/{task_id}/{img_path})"
                if img_path.startswith("../frames/"):
                    return f"![{alt_text}](../frames/{task_id}/{Path(img_path).name})"
                return f"![{alt_text}]({img_path})"

            article_markdown = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _fix_image_path, article_markdown)

            # Ensure frontmatter has 'title' field
            if article_markdown.startswith("---"):
                parts = article_markdown.split("---", 2)
                if len(parts) >= 3:
                    fm_text = parts[1]
                    body_text = parts[2]

                    if not any(line.strip().startswith("title:") for line in fm_text.splitlines()):
                        for line in fm_text.splitlines():
                            if line.strip().startswith("seoTitle:"):
                                title = line.split("seoTitle:", 1)[1].strip().strip('"').strip("'")
                                fm_text = fm_text.rstrip() + f'\ntitle: "{title}"\n'
                                break

                    # Fix seoKeywords: convert comma-separated string to YAML array
                    new_fm_lines = []
                    for line in fm_text.splitlines():
                        if line.strip().startswith("seoKeywords:"):
                            val = line.split("seoKeywords:", 1)[1].strip()
                            if val.startswith('"') or val.startswith("'"):
                                keywords = val.strip().strip('"').strip("'")
                                keyword_list = [k.strip() for k in keywords.split(",")]
                                yaml_array = "[" + ", ".join(f'"{k}"' for k in keyword_list) + "]"
                                line = f"seoKeywords: {yaml_array}"
                        new_fm_lines.append(line)
                    fm_text = "\n".join(new_fm_lines)

                    article_markdown = f"---{fm_text}---{body_text}"

            # Write temp markdown
            article_dir = str(StoragePaths.local_base("data", project_name) / "articles")
            os.makedirs(article_dir, exist_ok=True)
            temp_md_path = os.path.abspath(os.path.join(article_dir, f"_temp_{task_id}_publish.md"))
            with open(temp_md_path, "w", encoding="utf-8") as f:
                f.write(article_markdown)

            # Check external dependency
            if not CONTENTFUL_PUBLISH_EXTERNAL.exists():
                return {
                    "success": False,
                    "article_id": None,
                    "cms_draft_url": None,
                    "error": f"Required external dependency not found: {CONTENTFUL_PUBLISH_EXTERNAL}",
                }

            # Call external contentful_publish.py
            result = subprocess.run(
                ["python", str(CONTENTFUL_PUBLISH_EXTERNAL), temp_md_path],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=str(CONTENTFUL_PUBLISH_EXTERNAL.parent),
            )

            # Clean up temp file
            if task_id and os.path.exists(temp_md_path):
                os.remove(temp_md_path)

            # Parse output for Entry ID
            entry_id = None
            draft_url = None
            for line in result.stdout.split("\n"):
                if "Entry ID:" in line:
                    entry_id = line.split("Entry ID:", 1)[1].strip()
                    draft_url = (
                        f"https://app.contentful.com/spaces/{self.space_id}"
                        f"/environments/{self.env}/entries/{entry_id}"
                    )

            if entry_id:
                # Upload cover image via CMA API directly
                cover_local_path = str(
                    StoragePaths.local_frames_dir("data", project_name, task_id)
                    / f"cover_{task_id}.jpg"
                )
                cover_asset_id = self._upload_cover_asset(cover_local_path)

                if cover_asset_id:
                    logger.info(f"Setting coverImage: {cover_asset_id}")
                    get_resp = _api_request(
                        f"{self.api_base}/entries/{entry_id}", token=self.token
                    )
                    version = get_resp["sys"]["version"]
                    entry_fields = get_resp.get("fields", {})
                    entry_fields["coverImage"] = {
                        self.locale: {
                            "sys": {"type": "Link", "linkType": "Asset", "id": cover_asset_id}
                        }
                    }
                    _api_request(
                        f"{self.api_base}/entries/{entry_id}",
                        method="PUT",
                        data={"fields": entry_fields},
                        headers={"X-Contentful-Version": str(version)},
                        token=self.token,
                    )
                    logger.info(f"coverImage set on entry {entry_id}")

                return {
                    "success": True,
                    "article_id": entry_id,
                    "cms_draft_url": draft_url,
                    "error": None,
                }
            else:
                return {
                    "success": False,
                    "article_id": None,
                    "cms_draft_url": None,
                    "error": result.stdout + result.stderr,
                }

        except Exception as e:
            logger.error(f"Contentful publish failed: {e}")
            return {
                "success": False,
                "article_id": None,
                "cms_draft_url": None,
                "error": str(e),
            }


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Publish article to Contentful CMS")
    parser.add_argument("--article-markdown", required=True)
    parser.add_argument("--metadata-json", required=True)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--project-name", required=True)
    parser.add_argument("--contentful-space-id", required=True)
    parser.add_argument("--contentful-token", required=True)
    parser.add_argument("--contentful-env", default="master")
    args = parser.parse_args()

    # Load metadata from JSON
    with open(args.metadata_json, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    # Load article markdown (path or inline)
    md_path = Path(args.article_markdown)
    if md_path.exists():
        article_markdown = md_path.read_text(encoding="utf-8")
    else:
        article_markdown = args.article_markdown

    publisher = ContentfulPublisher(
        space_id=args.contentful_space_id,
        env=args.contentful_env,
        token=args.contentful_token,
    )

    result = publisher.publish_article(
        article_markdown=article_markdown,
        task_id=args.task_id,
        project_name=args.project_name,
    )

    # Write stage status
    stage_dir = Path("pipeline_status")
    stage_dir.mkdir(parents=True, exist_ok=True)
    stage_file = stage_dir / f"{args.task_id}_publish.json"
    with open(stage_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(json.dumps(result, indent=2))
    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()