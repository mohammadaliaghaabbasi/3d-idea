#!/usr/bin/env python3
"""Download and verify the real Redwood Bedroom RGB-D sequence mirrored by Open3D.

The five ZIP assets and MD5 hashes are pinned from Open3D's
BedroomRGBDImages.cpp data descriptors. The source is the real Redwood Bedroom
RGB-D sequence, not Open3D's synthetic Augmented ICL-NUIM living-room sample.
The resulting bedroom.ply is Redwood's reconstruction output, NOT the separate
FARO ground-truth scan.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

BASE = "https://github.com/isl-org/open3d_downloads/releases/download/20220301-data/"
ASSETS = {
    "bedroom01.zip": "2d1018ceeb72680f5d16b2f419da9bb1",
    "bedroom02.zip": "5e6ffbccc0907dc5acc374aa76a79081",
    "bedroom03.zip": "ebf13b89ec364b1788dd492c27b9b800",
    "bedroom04.zip": "94c0e6c862a54588582b06520946fb15",
    "bedroom05.zip": "54b927edb6fd61838025bc66ed767408",
}
SOURCE = "https://github.com/isl-org/Open3D/blob/main/cpp/open3d/data/dataset/BedroomRGBDImages.cpp"


def md5_file(path: Path) -> str:
    digest = hashlib.md5()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_verified(name: str, expected_md5: str, output_dir: Path) -> dict:
    destination = output_dir / name
    if destination.exists() and md5_file(destination) == expected_md5:
        return {"file": name, "md5": expected_md5, "status": "cached_verified",
                "bytes": destination.stat().st_size}
    if destination.exists():
        destination.unlink()

    url = BASE + name
    request = Request(url, headers={"User-Agent": "Panodrome-Redwood-Benchmark/1.0"})
    fd, temp_name = tempfile.mkstemp(prefix=f".{name}.", dir=output_dir)
    os.close(fd)
    digest = hashlib.md5()
    total = 0
    try:
        with urlopen(request, timeout=120) as response, open(temp_name, "wb") as target:
            while True:
                chunk = response.read(8 * 1024 * 1024)
                if not chunk:
                    break
                target.write(chunk)
                digest.update(chunk)
                total += len(chunk)
        actual = digest.hexdigest()
        if actual != expected_md5:
            raise ValueError(f"{name}: MD5 mismatch: expected {expected_md5}, got {actual}")
        os.replace(temp_name, destination)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise
    return {"file": name, "url": url, "md5": expected_md5, "status": "downloaded_verified",
            "bytes": total}


def safe_extract(archive: Path, destination: Path) -> int:
    extracted = 0
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError(f"{archive.name}: corrupt member {bad}")
        for member in zf.infolist():
            target = (destination / member.filename).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f"{archive.name}: unsafe archive path {member.filename}")
        zf.extractall(destination)
        extracted = len(zf.infolist())
    return extracted


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download-dir", type=Path, required=True)
    parser.add_argument("--extract-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        args.download_dir.mkdir(parents=True, exist_ok=True)
        args.extract_dir.mkdir(parents=True, exist_ok=True)
        downloads = []
        extracted_counts = {}
        for name, md5 in ASSETS.items():
            print(f"Fetching {name} ...", flush=True)
            record = download_verified(name, md5, args.download_dir)
            downloads.append(record)
            print(f"Verified {name}: {record['bytes']} bytes ({record['status']})", flush=True)
            extracted_counts[name] = safe_extract(args.download_dir / name, args.extract_dir)

        color_dir = args.extract_dir / "image"
        depth_dir = args.extract_dir / "depth"
        colors = sorted(color_dir.glob("*.jpg")) if color_dir.exists() else []
        depths = sorted(depth_dir.glob("*.png")) if depth_dir.exists() else []
        mesh = args.extract_dir / "bedroom.ply"
        poses = args.extract_dir / "bedroom.log"
        if not colors or not depths or not mesh.is_file() or not poses.is_file():
            raise ValueError(
                "Extracted dataset is incomplete: expected image/*.jpg, depth/*.png, "
                "bedroom.ply and bedroom.log"
            )
        report = {
            "dataset": "Redwood Indoor LiDAR-RGBD — Bedroom",
            "scene_area_m2": 21.01,
            "rgbd_sensor": "Asus Xtion Live",
            "depth_encoding": "registered uint16 PNG, millimetres",
            "image_resolution": [640, 480],
            "frame_rate_hz": 30,
            "intrinsics": {"fx": 525.0, "fy": 525.0, "cx": 319.5, "cy": 239.5},
            "open3d_source": SOURCE,
            "download_release": "https://github.com/isl-org/open3d_downloads/releases/tag/20220301-data",
            "license_note": "Redwood dataset public domain; cite Park, Zhou, Koltun, ICCV 2017.",
            "downloads": downloads,
            "extracted_members_by_archive": extracted_counts,
            "color_frames": len(colors),
            "depth_frames": len(depths),
            "color_depth_count_match": len(colors) == len(depths),
            "reconstruction_mesh": {"path": str(mesh), "bytes": mesh.stat().st_size,
                                    "sha256": hashlib.sha256(mesh.read_bytes()).hexdigest()},
            "camera_poses": {"path": str(poses), "bytes": poses.stat().st_size,
                             "sha256": hashlib.sha256(poses.read_bytes()).hexdigest()},
            "faro_ground_truth_included": False,
            "important": (
                "bedroom.ply is the dataset reconstruction output, not the separate "
                "FARO reference scan. Do not use it as independent ground truth."
            ),
        }
        out = args.extract_dir / "redwood-bedroom-inventory.json"
        out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: report[k] for k in (
            "color_frames", "depth_frames", "color_depth_count_match",
            "reconstruction_mesh", "camera_poses", "faro_ground_truth_included"
        )}, indent=2), flush=True)
        print(f"Inventory: {out}", flush=True)
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
