#!/usr/bin/env python3
"""Render the independent Redwood FARO point cloud into a metric equirectangular depth map."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from align_erp_gravity import align_points_to_floor, estimate_floor_plane, points_to_erp
from redwood_rgbd_to_erp import camera_to_world, make_room_basis, read_trajectory


def convex_hull_area_2d(points: np.ndarray) -> float:
    points = np.unique(np.asarray(points, dtype=np.float64), axis=0)
    if len(points) < 3:
        return 0.0
    points = points[np.lexsort((points[:, 1], points[:, 0]))]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for point in points:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    upper = []
    for point in points[::-1]:
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    hull = np.asarray(lower[:-1] + upper[:-1])
    x, z = hull[:, 0], hull[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(z, -1)) - np.dot(z, np.roll(x, -1))))


def analyze_faro_planes(
    points_aligned: np.ndarray, floor_offset: float, voxel_size: float = 0.05
) -> dict:
    import open3d as o3d

    floor_mask = np.abs(points_aligned[:, 1] + floor_offset) < 0.03
    floor_points = points_aligned[floor_mask]
    floor_area = convex_hull_area_2d(floor_points[:, [0, 2]][::max(1, len(floor_points) // 100000)])
    floor_zero = points_aligned.copy()
    floor_zero[:, 1] += floor_offset

    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(floor_zero)
    cloud = cloud.voxel_down_sample(voxel_size)
    pts = np.asarray(cloud.points)
    remaining_mask = np.abs(pts[:, 1]) > 0.05
    remaining = o3d.geometry.PointCloud()
    remaining.points = o3d.utility.Vector3dVector(pts[remaining_mask])

    planes = []
    for _ in range(12):
        if len(remaining.points) < 2000:
            break
        model, inliers = remaining.segment_plane(
            distance_threshold=0.03, ransac_n=3, num_iterations=5000
        )
        if len(inliers) < 2000:
            break
        normal = np.asarray(model[:3], dtype=np.float64)
        normal /= np.linalg.norm(normal) + 1e-12
        if normal[1] < 0:
            normal = -normal
            model = [-x for x in model]
        vertical_component = float(np.clip(abs(normal[1]), 0.0, 1.0))
        tilt = float(np.degrees(np.arcsin(vertical_component)))
        if vertical_component < 0.35:
            kind = "wall"
        elif vertical_component > 0.85:
            kind = "horizontal"
        else:
            kind = "slanted"
        height = None
        if kind == "horizontal" and abs(normal[1]) > 1e-6:
            height = float(-model[3] / normal[1])
        planes.append({
            "kind": kind,
            "normal": [round(float(x), 7) for x in normal],
            "tilt_from_vertical_deg": round(tilt, 4) if kind == "wall" else None,
            "height_above_floor_m": round(height, 4) if height is not None else None,
            "inlier_count": int(len(inliers)),
        })
        remaining = remaining.select_by_index(inliers, invert=True)

    wall_tilts = [p["tilt_from_vertical_deg"] for p in planes if p["kind"] == "wall"]
    ceiling_candidates = [
        p["height_above_floor_m"] for p in planes
        if p["kind"] == "horizontal" and p["height_above_floor_m"] is not None
        and p["height_above_floor_m"] > 1.8
    ]
    return {
        "floor_point_count": int(len(floor_points)),
        "floor_convex_hull_area_m2": round(floor_area, 4),
        "plane_candidates": planes,
        "wall_tilt_median_deg": round(float(np.median(wall_tilts)), 4) if wall_tilts else None,
        "wall_tilt_max_deg": round(float(np.max(wall_tilts)), 4) if wall_tilts else None,
        "ceiling_height_candidates_m": sorted(round(float(x), 4) for x in ceiling_candidates),
    }


def render_faro_to_erp(
    faro_path: Path,
    transform_path: Path,
    trajectory_path: Path,
    output_dir: Path,
    width: int = 1024,
    height: int = 512,
    max_range_m: float = 12.0,
) -> dict:
    try:
        import open3d as o3d
    except ImportError as exc:
        raise RuntimeError("FARO ERP rendering requires Open3D") from exc

    cloud = o3d.io.read_point_cloud(str(faro_path))
    if len(cloud.points) < 10000:
        raise ValueError("FARO scan is empty or unexpectedly small")
    transform = np.loadtxt(transform_path)
    if transform.shape != (4, 4):
        raise ValueError("FARO-to-RGBD transform must be 4x4")
    cloud.transform(transform)

    trajectory = read_trajectory(trajectory_path)
    poses = [camera_to_world(pose, "camera-to-world") for _, pose in trajectory]
    center, right0, up0, forward0 = make_room_basis(poses)

    points_world = np.asarray(cloud.points, dtype=np.float64)
    relative = points_world - center[None, :]
    points_local = np.stack([
        relative @ right0,
        relative @ up0,
        relative @ forward0,
    ], axis=1)
    if cloud.has_colors():
        colors = np.clip(np.asarray(cloud.colors) * 255.0, 0, 255).astype(np.uint8)
    else:
        colors = np.full((len(points_local), 3), 160, dtype=np.uint8)

    range_mask = np.linalg.norm(points_local, axis=1) <= max_range_m
    points_local = points_local[range_mask]
    colors = colors[range_mask]
    floor = estimate_floor_plane(points_local, up_hint=np.asarray([0.0, 1.0, 0.0]))
    aligned, colors, right, forward = align_points_to_floor(
        points_local, colors, floor["normal"]
    )
    plane_analysis = analyze_faro_planes(aligned, floor["offset"])
    depth, rgb = points_to_erp(aligned, colors, width, height)

    output_dir.mkdir(parents=True, exist_ok=True)
    depth_path = output_dir / "redwood_bedroom_faro_depth_erp.npy"
    color_path = output_dir / "redwood_bedroom_faro_rgb_erp.png"
    np.save(depth_path, depth)
    Image.fromarray(rgb).save(color_path)
    report = {
        "source": "Redwood Bedroom FARO Focus 3D X330 HDR merged and resampled point cloud",
        "source_sha256": hashlib.sha256(faro_path.read_bytes()).hexdigest(),
        "transform_sha256": hashlib.sha256(transform_path.read_bytes()).hexdigest(),
        "trajectory_sha256": hashlib.sha256(trajectory_path.read_bytes()).hexdigest(),
        "input_points": int(len(cloud.points)),
        "points_within_range": int(len(points_local)),
        "max_range_m": max_range_m,
        "room_origin_world": [round(float(x), 6) for x in center],
        "floor_plane": {
            "normal_before_alignment": [round(float(x), 7) for x in floor["normal"]],
            "camera_to_floor_m": round(float(floor["offset"]), 6),
            "inlier_count": floor["inlier_count"],
            "inlier_fraction": round(floor["inlier_fraction"], 6),
            "rms_m": round(floor["rms_m"], 6),
            "tilt_from_original_up_deg": round(floor["tilt_from_up_hint_deg"], 4),
        },
        "independent_plane_analysis": plane_analysis,
        "erp_size": [width, height],
        "depth_units": "metres",
        "depth_coverage": round(float(np.isfinite(depth).mean()), 6),
        "geometry_source": "measured_faro_ground_truth",
        "faro_ground_truth": True,
        "walkability_certified": False,
        "note": (
            "Direct z-buffer projection of the independent FARO scan. No surfaces are filled. "
            "This is metric reference geometry; runtime collision and navmesh still require validation."
        ),
        "depth_file": {
            "path": str(depth_path),
            "sha256": hashlib.sha256(depth_path.read_bytes()).hexdigest(),
        },
        "color_file": {
            "path": str(color_path),
            "sha256": hashlib.sha256(color_path.read_bytes()).hexdigest(),
        },
    }
    (output_dir / "redwood_bedroom_faro_erp_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--faro", type=Path, required=True)
    parser.add_argument("--transform", type=Path, required=True)
    parser.add_argument("--trajectory", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=512)
    parser.add_argument("--max-range", type=float, default=12.0)
    args = parser.parse_args()
    try:
        print(json.dumps(render_faro_to_erp(
            args.faro, args.transform, args.trajectory, args.output_dir,
            args.width, args.height, args.max_range
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
