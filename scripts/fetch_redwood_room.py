#!/usr/bin/env python3
"""Fetch the official Redwood Indoor LiDAR-RGBD Bedroom benchmark assets.

The official download page is parsed at runtime so asset URLs are never guessed.
Large source archives are kept outside the repository and accompanied by hashes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

PAGE_URL = "https://www.redwood-data.org/indoor_lidar_rgbd/download.html"
LICENSE_URL = "https://redwood-data.org/indoor_lidar_rgbd/license.html"


class DownloadTableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[list[dict[str, Any]]] = []
        self.row: list[dict[str, Any]] | None = None
        self.cell: dict[str, Any] | None = None
        self.anchor: dict[str, str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        attrs = dict(attrs)
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = {"text": [], "links": []}
            self.row.append(self.cell)
        elif tag == "a" and self.cell is not None:
            href = attrs.get("href")
            if href:
                self.anchor = {"href": href, "text": ""}
                self.cell["links"].append(self.anchor)

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell["text"].append(data)
        if self.anchor is not None:
            self.anchor["text"] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self.anchor = None
        elif tag in ("td", "th"):
            self.cell = None
        elif tag == "tr":
            if self.row:
                self.rows.append(self.row)
            self.row = None


def parse_bedroom_assets(html: str, page_url: str = PAGE_URL) -> dict[str, dict[str, str]]:
    parser = DownloadTableParser()
    parser.feed(html)
    bedroom = None
    for row in parser.rows:
        if row and re.sub(r"\s+", " ", "".join(row[0]["text"])).strip().lower() == "bedroom":
            bedroom = row
            break
    if bedroom is None or len(bedroom) < 7:
        raise ValueError("Could not locate the Bedroom row and its seven expected columns")

    def link(cell_index: int, link_index: int = 0) -> dict[str, str]:
        links = bedroom[cell_index]["links"]
        if len(links) <= link_index:
            raise ValueError(f"Bedroom table cell {cell_index} is missing link {link_index}")
        item = links[link_index]
        return {
            "url": urllib.parse.urljoin(page_url, item["href"]),
            "label": re.sub(r"\s+", " ", item["text"]).strip(),
        }

    lidar_links = bedroom[2]["links"]
    if len(lidar_links) < 3:
        raise ValueError("Bedroom LiDAR cell does not expose raw, merged and resampled links")
    return {
        "lidar_merged_resampled": {
            "url": urllib.parse.urljoin(page_url, lidar_links[-1]["href"]),
            "label": re.sub(r"\s+", " ", lidar_links[-1]["text"]).strip(),
        },
        "rgbd_sequence": link(3),
        "dataset_reconstruction": link(5),
        "camera_poses": link(6),
    }


def fetch_page() -> str:
    request = urllib.request.Request(
        PAGE_URL, headers={"User-Agent": "PanodromeBenchmarkFetcher/1.0"}
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        return response.read().decode("utf-8", errors="replace")


def download_asset(name: str, url: str, output_dir: Path) -> dict[str, Any]:
    filename = Path(urllib.parse.urlparse(url).path).name or f"{name}.bin"
    destination = output_dir / filename
    if destination.exists() and destination.stat().st_size > 0:
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        return {"name": name, "url": url, "path": str(destination), "bytes": destination.stat().st_size,
                "sha256": digest, "status": "already_present"}

    request = urllib.request.Request(
        url, headers={"User-Agent": "PanodromeBenchmarkFetcher/1.0"}
    )
    fd, temp_name = tempfile.mkstemp(prefix=f".{filename}.", dir=output_dir)
    os.close(fd)
    digest = hashlib.sha256()
    total = 0
    try:
        with urllib.request.urlopen(request, timeout=90) as response, open(temp_name, "wb") as out:
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" in content_type:
                raise ValueError(f"{name}: server returned HTML instead of a data file")
            while True:
                chunk = response.read(8 * 1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                digest.update(chunk)
                total += len(chunk)
        if total == 0:
            raise ValueError(f"{name}: downloaded file is empty")
        os.replace(temp_name, destination)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise
    return {"name": name, "url": url, "path": str(destination), "bytes": total,
            "sha256": digest.hexdigest(), "status": "downloaded"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--assets", default="lidar_merged_resampled,camera_poses,dataset_reconstruction,rgbd_sequence",
                        help="comma-separated: lidar_merged_resampled,camera_poses,dataset_reconstruction,rgbd_sequence")
    parser.add_argument("--list-only", action="store_true", help="print official URLs without downloading")
    args = parser.parse_args()

    try:
        html = fetch_page()
        assets = parse_bedroom_assets(html)
        selected = [name.strip() for name in args.assets.split(",") if name.strip()]
        unknown = sorted(set(selected) - set(assets))
        if unknown:
            raise ValueError(f"unknown assets: {', '.join(unknown)}")
        selection = {name: assets[name] for name in selected}
        if args.list_only:
            print(json.dumps(selection, indent=2))
            return 0

        args.output_dir.mkdir(parents=True, exist_ok=True)
        manifest = {
            "dataset": "Redwood Indoor LiDAR-RGBD",
            "scene": "Bedroom",
            "scene_area_m2": 21.01,
            "dataset_page": PAGE_URL,
            "license_url": LICENSE_URL,
            "license_note": "Public domain; attribution and paper citation requested.",
            "assets": [],
        }
        for name, item in selection.items():
            print(f"Downloading {name}: {item['url']}", flush=True)
            result = download_asset(name, item["url"], args.output_dir)
            result["label"] = item["label"]
            manifest["assets"].append(result)
            print(json.dumps(result), flush=True)
        manifest_path = args.output_dir / "redwood-bedroom-manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Manifest: {manifest_path}")
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
