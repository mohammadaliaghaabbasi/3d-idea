#!/usr/bin/env python3
"""Fuse Redwood Bedroom metric RGB-D frames into a pristine equirectangular depth/color pair.

This projects measured uint16-millimetre depth samples through the supplied
camera-to-world trajectory. It does not invent or fill missing surfaces.
Camera-pose uncertainty is recorded separately from sensor-depth provenance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def read_trajectory(path: Path) -> list[tuple[list[int], np.ndarray]]:
    lines = path.read_text(encoding="utf-8", errors="strict").splitlines()
    records: list[tuple[list[int], np.ndarray]] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        if not line or line.startswith("#"):
            continue
        try:
            metadata = [int(v) for v in line.split()]
        except ValueError as exc:
            raise ValueError(f"invalid trajectory metadata line: {line!r}") from exc
        if len(metadata) != 3:
            raise ValueError(f"expected 3 integer metadata values, got {metadata}")
        if i + 4 > len(lines):
            raise ValueError("trajectory ends before the 4x4 pose matrix is complete")
        matrix = []
        for row in range(4):
            values = [float(v) for v in lines[i].split()]
            i += 1
            if len(values) != 4:
                raise ValueError(f"trajectory pose row {row} does not contain four values")
            matrix.append(values)
        pose = np.asarray(matrix, dtype=np.float64)
        if not np.isfinite(pose).all() or not np.allclose(pose[3], [0, 0, 0, 1], atol=1e-4):
            raise ValueError("trajectory contains a non-finite or malformed homogeneous pose")
        records.append((metadata, pose))
    if not records:
        raise ValueError("trajectory contains no poses")
    return records


def camera_to_world(pose: np.ndarray, direction: str) -> np.ndarray:
    if direction == "camera-to-world":
        return pose
    return np.linalg.inv(pose)


def make_room_basis(poses_c2w: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    centers = np.stack([p[:3, 3] for p in poses_c2w])
    center = np.median(centers, axis=0)
    ups = np.stack([-p[:3, 1] for p in poses_c2w])
    up = np.mean(ups, axis=0)
    up /= np.linalg.norm(up) + 1e-12

    forwards = np.stack([p[:3, 2] for p in poses_c2w])
    horizontal = forwards - np.outer(forwards @ up, up)
    lengths = np.linalg.norm(horizontal, axis=1)
    forward = horizontal[int(np.argmax(lengths))]
    forward /= np.linalg.norm(forward) + 1e-12

    right = np.cross(up, forward)
    right /= np.linalg.norm(right) + 1e-12
    forward = np.cross(right, up)
    forward /= np.linalg.norm(forward) + 1e-12
    return center, right, up, forward


def project_world_points_to_erp(
    world_points: np.ndarray,
    colors: np.ndarray,
    center: np.ndarray,
    right: np.ndarray,
    up: np.ndarray,
    forward: np.ndarray,
    depth_erp: np.ndarray,
    color_erp: np.ndarray,
) -> None:
    rel = world_points - center[None, :]
    x = rel @ right
    y = rel @ up
    z = rel @ forward
    radius = np.sqrt(x * x + y * y + z * z)
    valid = np.isfinite(radius) & (radius > 0.05) & (radius < 30.0)
    if not np.any(valid):
        return
    x, y, z, radius, colors = x[valid], y[valid], z[valid], radius[valid], colors[valid]

    theta = np.arctan2(x, z)
    phi = np.arcsin(np.clip(y / radius, -1.0, 1.0))
    h, w = depth_erp.shape
    cols = np.floor((theta + np.pi) / (2.0 * np.pi) * w).astype(np.int64) % w
    rows = np.floor((np.pi / 2.0 - phi) / np.pi * h).astype(np.int64)
    rows = np.clip(rows, 0, h - 1)
    indices = rows * w + cols

    # Sort by pixel then radial distance; the first point in each pixel is its
    # nearest observed surface. No hole filling or synthetic geometry is applied.
    order = np.lexsort((radius, indices))
    sorted_indices = indices[order]
    first = np.r_[True, sorted_indices[1:] != sorted_indices[:-1]]
    chosen = order[first]
    chosen_indices = indices[chosen]
    chosen_radius = radius[chosen]
    flat_depth = depth_erp.reshape(-1)
    nearer = chosen_radius < flat_depth[chosen_indices]
    chosen_indices = chosen_indices[nearer]
    chosen = chosen[nearer]
    flat_depth[chosen_indices] = radius[chosen]
    color_erp.reshape(-1, 3)[chosen_indices] = colors[chosen]


def frame_id(path: Path) -> int:
    match = re.search(r"(\d+)$", path.stem)
    if not match:
        raise ValueError(f"cannot parse frame number from {path.name}")
    return int(match.group(1))


def fuse_dataset(
    root: Path,
    output_dir: Path,
    frame_stride: int = 20,
    pixel_stride: int = 2,
    width: int = 1024,
    height: int = 512,
    pose_direction: str = "camera-to-world",
    max_frames: int | None = None,
) -> dict:
    color_dir, depth_dir = root / "image", root / "depth"
    colors = {frame_id(p): p for p in color_dir.glob("*.jpg")}
    depths = {frame_id(p): p for p in depth_dir.glob("*.png")}
    common = sorted(set(colors) & set(depths))
    if not common:
        raise ValueError("no matching RGB/depth frames found")
    if len(colors) != len(depths) or len(common) != len(colors):
        raise ValueError("RGB and depth frame inventories do not match")

    trajectory = read_trajectory(root / "bedroom.log")
    if len(trajectory) != len(common):
        raise ValueError(
            f"pose/frame count mismatch: {len(trajectory)} poses vs {len(common)} RGB-D frames"
        )
    poses_c2w = [camera_to_world(pose, pose_direction) for _, pose in trajectory]
    selected_indices = list(range(0, len(common), max(1, frame_stride)))
    if max_frames is not None:
        selected_indices = selected_indices[:max_frames]
    selected_poses = [poses_c2w[i] for i in selected_indices]
    center, right, up, forward = make_room_basis(selected_poses)

    depth_erp = np.full((height, width), np.inf, dtype=np.float32)
    color_erp = np.zeros((height, width, 3), dtype=np.uint8)
    intr = {"fx": 525.0, "fy": 525.0, "cx": 319.5, "cy": 239.5}
    frame_count = 0
    valid_depth_samples = 0

    for sequence_index in selected_indices:
        fid = common[sequence_index]
        depth_mm = np.asarray(Image.open(depths[fid]), dtype=np.uint16)
        rgb = np.asarray(Image.open(colors[fid]).convert("RGB"), dtype=np.uint8)
        if depth_mm.shape != (480, 640) or rgb.shape[:2] != (480, 640):
            raise ValueError(f"unexpected RGB-D dimensions for frame {fid}")
        d = depth_mm[::pixel_stride, ::pixel_stride].astype(np.float32) / 1000.0
        rgb = rgb[::pixel_stride, ::pixel_stride]
        v = np.arange(0, 480, pixel_stride, dtype=np.float32)
        u = np.arange(0, 640, pixel_stride, dtype=np.float32)
        uu, vv = np.meshgrid(u, v)
        valid = np.isfinite(d) & (d > 0.15) & (d < 8.0)
        if not np.any(valid):
            continue
        z = d[valid]
        cam = np.stack([
            (uu[valid] - intr["cx"]) * z / intr["fx"],
            (vv[valid] - intr["cy"]) * z / intr["fy"],
            z,
        ], axis=1)
        pose = poses_c2w[sequence_index]
        world = cam @ pose[:3, :3].T + pose[:3, 3]
        project_world_points_to_erp(
            world, rgb[valid], center, right, up, forward, depth_erp, color_erp
        )
        valid_depth_samples += int(valid.sum())
        frame_count += 1

    finite = np.isfinite(depth_erp)
    coverage = float(finite.mean())
    depth_erp[~finite] = np.nan
    output_dir.mkdir(parents=True, exist_ok=True)
    depth_path = output_dir / "redwood_bedroom_depth_erp.npy"
    color_path = output_dir / "redwood_bedroom_rgb_erp.png"
    np.save(depth_path, depth_erp)
    Image.fromarray(color_erp, mode="RGB").save(color_path)

    pose_file = root / "bedroom.log"
    report = {
        "dataset": "Redwood Indoor LiDAR-RGBD — Bedroom",
        "input_root": str(root),
        "rgbd_sensor": "Asus Xtion Live",
        "depth_units": "metres (source uint16 millimetres)",
        "depth_provenance": "sensor_measured",
        "pose_provenance": "dataset_camera_trajectory_estimated",
        "pose_direction": pose_direction,
        "camera_intrinsics": intr,
        "source_rgbd_frames": len(common),
        "fused_frames": frame_count,
        "frame_stride": frame_stride,
        "pixel_stride": pixel_stride,
        "valid_depth_samples": valid_depth_samples,
        "erp_size": [width, height],
        "coverage_fraction": round(coverage, 6),
        "room_origin_world": [round(float(v), 6) for v in center],
        "basis_right": [round(float(v), 6) for v in right],
        "basis_up": [round(float(v), 6) for v in up],
        "basis_forward": [round(float(v), 6) for v in forward],
        "depth_file": {"path": str(depth_path), "sha256": hashlib.sha256(depth_path.read_bytes()).hexdigest()},
        "color_file": {"path": str(color_path), "sha256": hashlib.sha256(color_path.read_bytes()).hexdigest()},
        "pose_file_sha256": hashlib.sha256(pose_file.read_bytes()).hexdigest(),
        "faro_ground_truth_compared": False,
        "walkability_certified": False,
        "note": (
            "Metric depth samples were fused using estimated camera poses. "
            "This is a reconstruction input, not a FARO-certified room model. "
            "Missing ERP pixels remain NaN; no synthetic hole filling is performed."
        ),
    }
    report_path = output_dir / "redwood_bedroom_erp_report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--frame-stride", type=int, default=20)
    parser.add_argument("--pixel-stride", type=int, default=2)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=512)
    parser.add_argument("--pose-direction", choices=("camera-to-world", "world-to-camera"),
                        default="camera-to-world")
    parser.add_argument("--max-frames", type=int)
    args = parser.parse_args()
    try:
        report = fuse_dataset(
            args.input_root, args.output_dir, args.frame_stride, args.pixel_stride,
            args.width, args.height, args.pose_direction, args.max_frames
        )
        print(json.dumps(report, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
