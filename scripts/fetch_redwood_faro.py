#!/usr/bin/env python3
"""Fetch the public-domain Redwood Bedroom merged/resampled FARO PLY from Google Drive."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

FILE_ID = "0B-ePgl6HF260N0tCdzA2Zm5JdTQ"
RESOURCE_KEY = "0-JMwfqI8eYnmH0Dzyg20Lew"
URL = (
    "https://drive.usercontent.google.com/download"
    f"?id={FILE_ID}&export=download&confirm=t&resourcekey={RESOURCE_KEY}"
)
USER_AGENT = "panodrome-redwood-ground-truth/1.0 (research dataset validation)"
CHUNK = 1 << 20


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def safe_extract_ply(archive_path: Path, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        candidates = []
        for info in archive.infolist():
            member = PurePosixPath(info.filename)
            if member.is_absolute() or ".." in member.parts:
                raise ValueError(f"unsafe archive path: {info.filename}")
            if info.is_dir():
                continue
            if member.suffix.lower() == ".ply":
                candidates.append(info)
        if len(candidates) != 1:
            raise ValueError(f"expected exactly one PLY in FARO archive, found {len(candidates)}")
        info = candidates[0]
        output_path = output_dir / "bedroom_faro_merged_resampled.ply"
        with archive.open(info) as source, output_path.open("wb") as target:
            while chunk := source.read(CHUNK):
                target.write(chunk)
    with output_path.open("rb") as stream:
        header = stream.read(512)
    if not header.startswith(b"ply"):
        raise ValueError("extracted file does not have a PLY header")
    return output_path


def fetch(output_dir: Path, timeout: int = 600) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    archive_path = output_dir / "bedroom_lidar_resampled.zip"
    request = urllib.request.Request(URL, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get("Content-Type", "")
        if "text/html" in content_type.lower():
            raise RuntimeError("Google Drive returned HTML instead of the FARO archive")
        expected = response.headers.get("Content-Length")
        with archive_path.open("wb") as target:
            while chunk := response.read(CHUNK):
                target.write(chunk)
    if not zipfile.is_zipfile(archive_path):
        raise RuntimeError("downloaded FARO archive is not a valid ZIP")
    ply_path = safe_extract_ply(archive_path, output_dir)
    report = {
        "dataset": "Redwood Indoor LiDAR-RGBD — Bedroom",
        "ground_truth": "FARO Focus 3D X330 HDR merged and resampled point cloud",
        "official_source_page": "https://www.redwood-data.org/indoor_lidar_rgbd/download.html",
        "download_locator": "Google Drive file ID and resource key referenced by public Redwood dataset tooling",
        "file_id": FILE_ID,
        "resource_key": RESOURCE_KEY,
        "download_url": URL,
        "content_type": content_type,
        "content_length_header": int(expected) if expected and expected.isdigit() else None,
        "archive_bytes": archive_path.stat().st_size,
        "archive_sha256": sha256_file(archive_path),
        "archive_path": str(archive_path),
        "ply_member": ply_path.name,
        "ply_bytes": ply_path.stat().st_size,
        "ply_sha256": sha256_file(ply_path),
        "license": "public domain with attribution",
        "attribution": "Park, Zhou & Koltun, Colored Point Cloud Registration Revisited, ICCV 2017",
    }
    (output_dir / "faro_download_manifest.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=600)
    args = parser.parse_args()
    try:
        print(json.dumps(fetch(args.output_dir, args.timeout), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
