#!/usr/bin/env python3
"""Extract diagnostic room geometry directly from metric FARO points (never ERP pixels)."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from align_erp_gravity import estimate_floor_plane, align_points_to_floor
from redwood_rgbd_to_erp import camera_to_world, make_room_basis, read_trajectory


def hull_xz(points: np.ndarray) -> np.ndarray:
    """Return a deterministic counter-clockwise convex hull in room XZ."""
    p = np.asarray(points, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 2 or len(p) < 3:
        raise ValueError("floor boundary needs at least three XZ points")
    p = np.unique(p[np.isfinite(p).all(axis=1)], axis=0)
    if len(p) < 3:
        raise ValueError("floor boundary has fewer than three unique points")
    p = p[np.lexsort((p[:, 1], p[:, 0]))]

    def cross(o: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
        return float((a[0] - o[0]) * (b[1] - o[1]) -
                     (a[1] - o[1]) * (b[0] - o[0]))

    lower: list[np.ndarray] = []
    for point in p:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], point) <= 0:
            lower.pop()
        lower.append(point)
    upper: list[np.ndarray] = []
    for point in p[::-1]:
        while len(upper) >= 2 and cross(upper[-2], upper[-1], point) <= 0:
            upper.pop()
        upper.append(point)
    out = np.asarray(lower[:-1] + upper[:-1], dtype=np.float64)
    if len(out) < 3 or polygon_area(out) <= 1e-8:
        raise ValueError("floor support is collinear or has zero area")
    return out


def polygon_area(poly: np.ndarray) -> float:
    p = np.asarray(poly, dtype=np.float64)
    return float(abs(np.sum(p[:, 0] * np.roll(p[:, 1], -1) -
                             p[:, 1] * np.roll(p[:, 0], -1))) * 0.5)



def wall_envelope_from_planes(planes: list[dict], min_inliers: int = 7000,
                              min_vertical_extent_m: float = 3.0,
                              parallel_tolerance_deg: float = 5.0,
                              offset_tolerance_m: float = 0.18) -> dict:
    """Intersect the two dominant pairs of full-height wall planes.

    This is a room-envelope candidate only. It does not infer doors or certify
    that the interior of the envelope is unobstructed.
    """
    candidates = []
    for plane in planes:
        if plane["kind"] != "wall_candidate":
            continue
        if plane["inlier_count"] < min_inliers:
            continue
        if plane["extent_xyz_m"][1] < min_vertical_extent_m:
            continue
        nx, ny, nz = map(float, plane["normal"])
        length = float(np.hypot(nx, nz))
        if length < 1e-8:
            continue
        nx, nz = nx / length, nz / length
        offset = float(plane["offset_m"]) / length
        if nx < 0:
            nx, nz, offset = -nx, -nz, -offset
        candidates.append({
            "normal_xz": [nx, nz],
            "offset_m": offset,
            "inlier_count": int(plane["inlier_count"]),
            "tilt_deg": float(plane["wall_tilt_from_vertical_deg"]),
        })

    cosine_limit = float(np.cos(np.deg2rad(parallel_tolerance_deg)))
    families: list[list[dict]] = []
    for candidate in sorted(candidates, key=lambda p: -p["inlier_count"]):
        n = np.asarray(candidate["normal_xz"])
        family = next((f for f in families
                       if abs(float(np.dot(n, f[0]["normal_xz"]))) >= cosine_limit), None)
        if family is None:
            families.append([candidate])
        else:
            family.append(candidate)

    line_families = []
    for family in families:
        clusters: list[list[dict]] = []
        for candidate in sorted(family, key=lambda p: p["offset_m"]):
            cluster = next((g for g in clusters
                            if abs(candidate["offset_m"] - g[0]["offset_m"]) <= offset_tolerance_m), None)
            if cluster is None:
                clusters.append([candidate])
            else:
                cluster.append(candidate)
        representatives = [max(group, key=lambda p: p["inlier_count"]) for group in clusters]
        if len(representatives) >= 2:
            representatives.sort(key=lambda p: p["offset_m"])
            line_families.append(representatives)
    if len(line_families) != 2 or any(len(f) != 2 for f in line_families):
        return {
            "valid": False,
            "reason": "expected exactly two dominant wall directions with two boundary planes each",
            "candidate_wall_count": len(candidates),
            "direction_family_count": len(line_families),
            "polygon_xz_m": [],
            "area_m2": None,
        }

    corners = []
    for first in line_families[0]:
        for second in line_families[1]:
            a, b = first["normal_xz"]
            c, d = second["normal_xz"]
            det = a * d - b * c
            if abs(det) < 1e-4:
                return {"valid": False, "reason": "wall directions are nearly parallel",
                        "candidate_wall_count": len(candidates),
                        "direction_family_count": 2, "polygon_xz_m": [], "area_m2": None}
            e, f = -first["offset_m"], -second["offset_m"]
            x = (e * d - b * f) / det
            z = (a * f - e * c) / det
            corners.append([x, z])
    polygon = np.asarray(corners, dtype=np.float64)
    centre = polygon.mean(axis=0)
    order = np.argsort(np.arctan2(polygon[:, 1] - centre[1], polygon[:, 0] - centre[0]))
    polygon = polygon[order]
    signed = np.sum(polygon[:, 0] * np.roll(polygon[:, 1], -1) -
                    polygon[:, 1] * np.roll(polygon[:, 0], -1))
    if signed < 0:
        polygon = polygon[::-1]
    return {
        "valid": True,
        "reason": "four dominant wall planes intersect in a closed room envelope",
        "candidate_wall_count": len(candidates),
        "direction_family_count": 2,
        "polygon_xz_m": [[round(float(x), 5), round(float(z), 5)] for x, z in polygon],
        "area_m2": round(polygon_area(polygon), 4),
        "selected_wall_planes": line_families,
    }

def extract_planes(points: np.ndarray, voxel_m: float = 0.04) -> list[dict]:
    """RANSAC plane candidates from a downsampled metric cloud in gravity-aligned frame."""
    try:
        import open3d as o3d
    except ImportError as exc:
        raise RuntimeError("plane extraction requires open3d") from exc
    # Fix Open3D's RANSAC sampling seed so plane selection is reproducible.
    o3d.utility.random.seed(20261215)
    cloud = o3d.geometry.PointCloud()
    cloud.points = o3d.utility.Vector3dVector(np.asarray(points, dtype=np.float64))
    cloud = cloud.voxel_down_sample(voxel_m)
    remaining = cloud
    planes: list[dict] = []
    for _ in range(20):
        if len(remaining.points) < 500:
            break
        model, indices = remaining.segment_plane(
            distance_threshold=0.025, ransac_n=3, num_iterations=3000
        )
        if len(indices) < 500:
            break
        normal = np.asarray(model[:3], dtype=np.float64)
        normal /= np.linalg.norm(normal) + 1e-12
        if normal[1] < 0:
            normal = -normal
            model = [-v for v in model]
        vertical_component = float(abs(normal[1]))
        if vertical_component < np.sin(np.deg2rad(8.0)):
            kind = "wall_candidate"
        elif vertical_component > np.cos(np.deg2rad(8.0)):
            kind = "horizontal_candidate"
        else:
            kind = "slanted_candidate"
        points_on_plane = np.asarray(remaining.select_by_index(indices).points)
        centre = points_on_plane.mean(axis=0)
        extent = np.ptp(points_on_plane, axis=0)
        planes.append({
            "kind": kind,
            "normal": [round(float(v), 7) for v in normal],
            "offset_m": round(float(model[3]), 6),
            "inlier_count": int(len(indices)),
            "centroid_xyz_m": [round(float(v), 5) for v in centre],
            "extent_xyz_m": [round(float(v), 5) for v in extent],
            "wall_tilt_from_vertical_deg": (
                round(float(np.degrees(np.arcsin(vertical_component))), 4)
                if kind == "wall_candidate" else None
            ),
        })
        remaining = remaining.select_by_index(indices, invert=True)
    return planes


def extract_metric_geometry(faro_path: Path, transform_path: Path,
                            trajectory_path: Path, output_dir: Path,
                            voxel_m: float = 0.04) -> dict:
    try:
        import open3d as o3d
    except ImportError as exc:
        raise RuntimeError("FARO geometry extraction requires open3d") from exc

    cloud = o3d.io.read_point_cloud(str(faro_path))
    if len(cloud.points) < 10000:
        raise ValueError("FARO cloud is empty or unexpectedly small")
    transform = np.loadtxt(transform_path)
    if transform.shape != (4, 4) or not np.isfinite(transform).all():
        raise ValueError("FARO-to-RGBD transform must be a finite 4x4 matrix")
    rotation = transform[:3, :3]
    if not np.allclose(rotation.T @ rotation, np.eye(3), atol=2e-2):
        raise ValueError("FARO transform rotation is not orthonormal")
    if not np.isclose(np.linalg.det(rotation), 1.0, atol=2e-2):
        raise ValueError("FARO transform must be a proper rotation (determinant +1)")

    cloud.transform(transform)
    poses = [camera_to_world(pose, "camera-to-world")
             for _, pose in read_trajectory(trajectory_path)]
    origin, right, up, forward = make_room_basis(poses)
    world = np.asarray(cloud.points, dtype=np.float64)
    relative = world - origin[None, :]
    local = np.column_stack((relative @ right, relative @ up, relative @ forward))

    # Gravity is fitted on original metric 3D points; ERP is not involved.
    floor = estimate_floor_plane(local, up_hint=np.array([0.0, 1.0, 0.0]))
    aligned, _, basis_right, basis_forward = align_points_to_floor(
        local, np.zeros((len(local), 3), dtype=np.uint8), floor["normal"]
    )
    floor_y = -float(floor["offset"])
    floor_mask = np.abs(aligned[:, 1] - floor_y) <= 0.035
    floor_points = aligned[floor_mask]
    if len(floor_points) < 500:
        raise ValueError("insufficient measured FARO floor support")
    # Convex hull is a measured-support envelope, not a certified free-walk polygon.
    polygon = hull_xz(floor_points[:, [0, 2]][::max(1, len(floor_points) // 150000)])
    planes = extract_planes(aligned, voxel_m)
    horizontal = [p for p in planes if p["kind"] == "horizontal_candidate"
                  and p["centroid_xyz_m"][1] > floor_y + 1.8]
    wall = [p for p in planes if p["kind"] == "wall_candidate"]
    structural_wall = [p for p in wall if p["inlier_count"] >= 7000
                       and p["extent_xyz_m"][1] >= 3.0]
    wall_envelope = wall_envelope_from_planes(planes)
    ceiling_y = max((p["centroid_xyz_m"][1] for p in horizontal), default=None)
    wall_tilts = [p["wall_tilt_from_vertical_deg"] for p in structural_wall]
    area = polygon_area(polygon)
    area_delta_pct = (
        abs(wall_envelope["area_m2"] - area) / max(area, 1e-9) * 100.0
        if wall_envelope["valid"] else None
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    aligned_path = output_dir / "redwood_faro_gravity_aligned_metric.ply"
    aligned_cloud = o3d.geometry.PointCloud()
    aligned_cloud.points = o3d.utility.Vector3dVector(aligned)
    o3d.io.write_point_cloud(str(aligned_path), aligned_cloud, write_ascii=False)
    report = {
        "schema": "panodrome.metric_room_geometry/0.1",
        "dataset": "Redwood Indoor LiDAR-RGBD Bedroom",
        "geometry_source": "independent_measured_faro_point_cloud",
        "units": "metres",
        "reconstruction_parameters": {
            "voxel_size_m": voxel_m,
            "plane_distance_threshold_m": 0.025,
            "plane_ransac_iterations": 3000,
            "plane_ransac_seed": 20261215,
            "floor_ransac_seed": 20261215,
            "erp_input_used": False,
        },
        "coordinate_frame": {
            "name": "gravity_aligned_room",
            "axes": {"x": "room_right", "y": "gravity_up", "z": "room_forward"},
            "origin_world_m": [round(float(v), 7) for v in origin],
            "faro_to_rgbd_transform_direction": "FARO source coordinates -> RGB-D world coordinates",
            "trajectory_pose_direction": "camera-to-world",
            "floor_alignment": "rigid rotation only; no scale fitting",
            "basis_right_before_floor_alignment": [round(float(v), 7) for v in right],
            "basis_up_before_floor_alignment": [round(float(v), 7) for v in up],
            "basis_forward_before_floor_alignment": [round(float(v), 7) for v in forward],
            "floor_alignment_right": [round(float(v), 7) for v in basis_right],
            "floor_alignment_forward": [round(float(v), 7) for v in basis_forward],
        },
        "source_hashes": {
            "faro_ply_sha256": hashlib.sha256(faro_path.read_bytes()).hexdigest(),
            "transform_sha256": hashlib.sha256(transform_path.read_bytes()).hexdigest(),
            "trajectory_sha256": hashlib.sha256(trajectory_path.read_bytes()).hexdigest(),
        },
        "input_point_count": int(len(world)),
        "floor": {
            "normal_before_alignment": [round(float(v), 8) for v in floor["normal"]],
            "offset_m": round(float(floor["offset"]), 6),
            "rms_m": round(float(floor["rms_m"]), 6),
            "inlier_count": int(floor["inlier_count"]),
            "inlier_fraction": round(float(floor["inlier_fraction"]), 6),
            "support_point_count": int(len(floor_points)),
            "support_area_convex_hull_m2": round(area, 4),
            "support_polygon_xz_m": [[round(float(x), 5), round(float(z), 5)]
                                      for x, z in polygon],
        },
        "ceiling": {
            "height_above_floor_m": round(float(ceiling_y - floor_y), 4)
            if ceiling_y is not None else None,
            "candidate_plane_count": len(horizontal),
        },
        "walls": {
            "candidate_plane_count": len(wall),
            "structural_boundary_plane_count": len(structural_wall),
            "structural_tilt_median_deg": round(float(np.median(wall_tilts)), 4) if wall_tilts else None,
            "structural_tilt_max_deg": round(float(np.max(wall_tilts)), 4) if wall_tilts else None,
            "all_candidate_tilt_median_deg": round(float(np.median(
                [p["wall_tilt_from_vertical_deg"] for p in wall]
            )), 4) if wall else None,
            "wall_envelope": wall_envelope,
            "floor_support_vs_wall_envelope_area_delta_pct": (
                round(float(area_delta_pct), 4) if area_delta_pct is not None else None
            ),
        },
        "plane_candidates": planes,
        "aligned_point_cloud": {
            "path": aligned_path.name,
            "sha256": hashlib.sha256(aligned_path.read_bytes()).hexdigest(),
        },
        "navigation": {
            "navmesh_generated": False,
            "collision_mesh_generated": False,
            "walkability_certified": False,
            "reason": "A floor-support convex hull can bridge occlusions; openings, obstacles, coverage and connectivity still require explicit validation.",
        },
        "status": "metric_geometry_diagnostic_only",
    }
    (output_dir / "redwood_metric_geometry_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--faro", type=Path, required=True)
    parser.add_argument("--transform", type=Path, required=True)
    parser.add_argument("--trajectory", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--voxel-size", type=float, default=0.04)
    args = parser.parse_args()
    try:
        print(json.dumps(extract_metric_geometry(
            args.faro, args.transform, args.trajectory, args.output_dir, args.voxel_size
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
