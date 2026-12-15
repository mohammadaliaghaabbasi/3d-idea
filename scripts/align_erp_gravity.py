#!/usr/bin/env python3
"""Estimate the floor plane from an ERP depth cloud and gravity-align it.

This is a rigid coordinate correction only. It does not change radial distances,
fill holes, invent surfaces, or claim survey accuracy. The floor plane is estimated
from the already fused measured-depth samples and must still be checked against FARO.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def erp_to_points(depth: np.ndarray, color: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    if depth.ndim != 2 or color.shape != (*depth.shape, 3):
        raise ValueError("depth must be HxW and color must be matching HxWx3")
    h, w = depth.shape
    rows, cols = np.nonzero(np.isfinite(depth) & (depth > 0.05))
    if len(rows) < 1000:
        raise ValueError("not enough valid ERP depth samples to estimate a floor")
    radius = depth[rows, cols].astype(np.float64)
    theta = ((cols + 0.5) / w) * (2.0 * np.pi) - np.pi
    phi = np.pi / 2.0 - ((rows + 0.5) / h) * np.pi
    cos_phi = np.cos(phi)
    points = np.stack([
        radius * cos_phi * np.sin(theta),
        radius * np.sin(phi),
        radius * cos_phi * np.cos(theta),
    ], axis=1)
    return points, color[rows, cols].astype(np.uint8)


def estimate_floor_plane(
    points: np.ndarray,
    up_hint: np.ndarray | None = None,
    threshold_m: float = 0.025,
    iterations: int = 900,
    max_tilt_deg: float = 35.0,
    min_origin_height_m: float = 1.00,
    sample_size: int = 50000,
    seed: int = 20261215,
) -> dict:
    if points.ndim != 2 or points.shape[1] != 3 or len(points) < 1000:
        raise ValueError("floor estimation requires at least 1000 3D points")
    points = points[np.isfinite(points).all(axis=1)]
    if len(points) < 1000:
        raise ValueError("too few finite 3D points")
    up = np.asarray(up_hint if up_hint is not None else [0.0, 1.0, 0.0], dtype=np.float64)
    up /= np.linalg.norm(up) + 1e-12
    rng = np.random.default_rng(seed)
    if len(points) > sample_size:
        sample = points[rng.choice(len(points), sample_size, replace=False)]
    else:
        sample = points
    min_alignment = math.cos(math.radians(max_tilt_deg))
    best = None
    best_count = 0

    for _ in range(iterations):
        tri = sample[rng.choice(len(sample), 3, replace=False)]
        normal = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        norm = np.linalg.norm(normal)
        if norm < 1e-8:
            continue
        normal /= norm
        if np.dot(normal, up) < 0:
            normal = -normal
        if np.dot(normal, up) < min_alignment:
            continue
        offset = -float(np.dot(normal, tri[0]))
        if offset < min_origin_height_m:
            continue
        distances = np.abs(sample @ normal + offset)
        count = int(np.count_nonzero(distances < threshold_m))
        if count > best_count:
            best_count = count
            best = (normal.copy(), offset)

    if best is None or best_count < max(500, int(len(sample) * 0.015)):
        raise ValueError("no dominant floor-like plane found in ERP point cloud")

    normal, offset = best
    inliers = np.abs(points @ normal + offset) < threshold_m * 1.5
    fit_points = points[inliers]
    if len(fit_points) < 500:
        raise ValueError("floor plane refinement has too few inliers")
    centroid = fit_points.mean(axis=0)
    _, _, vh = np.linalg.svd(fit_points - centroid, full_matrices=False)
    refined = vh[-1]
    if np.dot(refined, up) < 0:
        refined = -refined
    refined /= np.linalg.norm(refined) + 1e-12
    refined_offset = -float(np.dot(refined, centroid))
    if refined_offset < min_origin_height_m:
        raise ValueError("refined plane is not below the ERP origin; refusing ceiling/wall fit")
    residuals = fit_points @ refined + refined_offset
    rms = float(np.sqrt(np.mean(residuals * residuals)))
    return {
        "normal": refined,
        "offset": refined_offset,
        "inlier_count": int(len(fit_points)),
        "inlier_fraction": float(len(fit_points) / len(points)),
        "rms_m": rms,
        "tilt_from_up_hint_deg": float(math.degrees(math.acos(np.clip(np.dot(refined, up), -1, 1)))),
    }


def align_points_to_floor(
    points: np.ndarray, colors: np.ndarray, floor_normal: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    up = np.asarray(floor_normal, dtype=np.float64)
    up /= np.linalg.norm(up) + 1e-12
    forward = np.asarray([0.0, 0.0, 1.0], dtype=np.float64)
    forward -= np.dot(forward, up) * up
    if np.linalg.norm(forward) < 1e-5:
        forward = np.asarray([1.0, 0.0, 0.0], dtype=np.float64)
        forward -= np.dot(forward, up) * up
    forward /= np.linalg.norm(forward) + 1e-12
    right = np.cross(up, forward)
    right /= np.linalg.norm(right) + 1e-12
    forward = np.cross(right, up)
    forward /= np.linalg.norm(forward) + 1e-12
    aligned = np.stack([points @ right, points @ up, points @ forward], axis=1)
    return aligned, colors, right, forward


def points_to_erp(
    points: np.ndarray, colors: np.ndarray, width: int, height: int
) -> tuple[np.ndarray, np.ndarray]:
    radius = np.linalg.norm(points, axis=1)
    valid = np.isfinite(radius) & (radius > 0.05) & (radius < 30.0)
    points, colors, radius = points[valid], colors[valid], radius[valid]
    theta = np.arctan2(points[:, 0], points[:, 2])
    phi = np.arcsin(np.clip(points[:, 1] / radius, -1.0, 1.0))
    cols = np.floor((theta + np.pi) / (2.0 * np.pi) * width).astype(np.int64) % width
    rows = np.clip(
        np.floor((np.pi / 2.0 - phi) / np.pi * height).astype(np.int64),
        0, height - 1,
    )
    indices = rows * width + cols
    order = np.lexsort((radius, indices))
    sorted_indices = indices[order]
    first = np.r_[True, sorted_indices[1:] != sorted_indices[:-1]]
    chosen = order[first]
    chosen_indices = indices[chosen]
    depth = np.full((height, width), np.nan, dtype=np.float32)
    rgb = np.zeros((height, width, 3), dtype=np.uint8)
    depth.reshape(-1)[chosen_indices] = radius[chosen].astype(np.float32)
    rgb.reshape(-1, 3)[chosen_indices] = colors[chosen]
    return depth, rgb


def estimate_floor_from_reconstruction_ply(
    ply_path: Path, trajectory_path: Path, pose_direction: str = "camera-to-world"
) -> dict:
    try:
        from plyfile import PlyData
    except ImportError as exc:
        raise RuntimeError("PLY-based floor alignment requires the 'plyfile' package") from exc

    from redwood_rgbd_to_erp import camera_to_world, make_room_basis, read_trajectory

    trajectory = read_trajectory(trajectory_path)
    poses = [camera_to_world(pose, pose_direction) for _, pose in trajectory]
    center, right, up, forward = make_room_basis(poses)

    ply = PlyData.read(str(ply_path))
    if "vertex" not in ply:
        raise ValueError("reconstruction PLY has no vertex element")
    vertices = ply["vertex"].data
    required = {"x", "y", "z"}
    if not required.issubset(vertices.dtype.names or ()):
        raise ValueError("reconstruction PLY vertices do not contain x/y/z")
    world = np.column_stack((vertices["x"], vertices["y"], vertices["z"])).astype(np.float64)
    rel = world - center[None, :]
    local = np.stack([rel @ right, rel @ up, rel @ forward], axis=1)
    plane = estimate_floor_plane(local, up_hint=np.asarray([0.0, 1.0, 0.0]))
    plane["reference"] = "Redwood bedroom.ply reconstruction mesh (not FARO ground truth)"
    plane["pose_direction"] = pose_direction
    plane["camera_origin_world"] = [float(x) for x in center]
    plane["mesh_vertex_count"] = int(len(world))
    return plane


def align_erp(
    input_depth: Path, input_color: Path, output_dir: Path,
    ply_path: Path | None = None, trajectory_path: Path | None = None,
    pose_direction: str = "camera-to-world",
) -> dict:
    depth = np.load(input_depth).astype(np.float32)
    color = np.asarray(Image.open(input_color).convert("RGB"), dtype=np.uint8)
    points, colors = erp_to_points(depth, color)
    if (ply_path is None) != (trajectory_path is None):
        raise ValueError("--ply and --trajectory must be provided together")
    if ply_path is not None and trajectory_path is not None:
        plane = estimate_floor_from_reconstruction_ply(ply_path, trajectory_path, pose_direction)
    else:
        plane = estimate_floor_plane(points)
        plane["reference"] = "ERP point cloud"
    aligned, colors, right, forward = align_points_to_floor(points, colors, plane["normal"])
    out_depth, out_color = points_to_erp(aligned, colors, depth.shape[1], depth.shape[0])

    output_dir.mkdir(parents=True, exist_ok=True)
    depth_path = output_dir / "redwood_bedroom_depth_erp_floor_aligned.npy"
    color_path = output_dir / "redwood_bedroom_rgb_erp_floor_aligned.png"
    np.save(depth_path, out_depth)
    Image.fromarray(out_color).save(color_path)
    report = {
        "method": "floor-plane RANSAC + rigid ERP rotation",
        "floor_reference": plane.get("reference", "unknown"),
        "source_depth_sha256": hashlib.sha256(input_depth.read_bytes()).hexdigest(),
        "source_color_sha256": hashlib.sha256(input_color.read_bytes()).hexdigest(),
        "floor_plane": {
            "normal_before_alignment": [round(float(x), 7) for x in plane["normal"]],
            "offset_m": round(plane["offset"], 6),
            "inlier_count": plane["inlier_count"],
            "inlier_fraction": round(plane["inlier_fraction"], 6),
            "rms_m": round(plane["rms_m"], 6),
            "tilt_from_original_up_deg": round(plane["tilt_from_up_hint_deg"], 4),
        },
        "new_basis_in_old_erp": {
            "right": [round(float(x), 7) for x in right],
            "up": [round(float(x), 7) for x in plane["normal"]],
            "forward": [round(float(x), 7) for x in forward],
        },
        "input_coverage": round(float(np.isfinite(depth).mean()), 6),
        "output_coverage": round(float(np.isfinite(out_depth).mean()), 6),
        "depth_units": "metres",
        "source": "Redwood Asus Xtion Live sensor depth fused with estimated camera poses",
        "faro_ground_truth_compared": False,
        "walkability_certified": False,
        "note": "Only a rigid rotation is applied. No holes are filled. The output remains uncertified until comparison with the independent FARO scan.",
        "depth_file": {
            "path": str(depth_path),
            "sha256": hashlib.sha256(depth_path.read_bytes()).hexdigest(),
        },
        "color_file": {
            "path": str(color_path),
            "sha256": hashlib.sha256(color_path.read_bytes()).hexdigest(),
        },
    }
    (output_dir / "redwood_bedroom_floor_alignment_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth", type=Path, required=True)
    parser.add_argument("--color", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--ply", type=Path, help="optional Redwood reconstruction PLY for floor-plane estimation")
    parser.add_argument("--trajectory", type=Path, help="matching camera trajectory log")
    parser.add_argument("--pose-direction", choices=("camera-to-world", "world-to-camera"),
                        default="camera-to-world")
    args = parser.parse_args()
    try:
        print(json.dumps(align_erp(
            args.depth, args.color, args.output_dir, args.ply, args.trajectory, args.pose_direction
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
