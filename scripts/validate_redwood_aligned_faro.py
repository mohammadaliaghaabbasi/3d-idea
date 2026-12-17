#!/usr/bin/env python3
"""Compare the current TSDF mesh with a provenance-checked, FARO-derived metric cloud.

The FARO reference artifact is already transformed into the gravity-aligned room
frame. The TSDF mesh is transformed into that exact frame using the stored
camera trajectory basis and FARO-to-RGB-D rigid transform. No ICP is applied:
the reported distances therefore test the shared metric frame rather than
hiding alignment error through a second unconstrained registration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _unit_vector(value, label: str) -> np.ndarray:
    vector = np.asarray(value, dtype=np.float64)
    if vector.shape != (3,) or not np.isfinite(vector).all():
        raise ValueError(f"{label} must be a finite 3-vector")
    length = float(np.linalg.norm(vector))
    if length < 1e-8:
        raise ValueError(f"{label} has zero length")
    return vector / length


def aligned_frame_transform(geometry_report: dict) -> tuple[np.ndarray, np.ndarray]:
    """Return origin and row-vector rotation mapping RGB-D world -> FARO room frame."""
    frame = geometry_report.get("coordinate_frame")
    floor = geometry_report.get("floor")
    if not isinstance(frame, dict) or not isinstance(floor, dict):
        raise ValueError("geometry report is missing coordinate_frame or floor evidence")

    origin = np.asarray(frame.get("origin_world_m"), dtype=np.float64)
    if origin.shape != (3,) or not np.isfinite(origin).all():
        raise ValueError("origin_world_m must be a finite 3-vector")

    before = np.column_stack([
        _unit_vector(frame.get("basis_right_before_floor_alignment"), "basis_right_before_floor_alignment"),
        _unit_vector(frame.get("basis_up_before_floor_alignment"), "basis_up_before_floor_alignment"),
        _unit_vector(frame.get("basis_forward_before_floor_alignment"), "basis_forward_before_floor_alignment"),
    ])
    after = np.column_stack([
        _unit_vector(frame.get("floor_alignment_right"), "floor_alignment_right"),
        _unit_vector(floor.get("normal_before_alignment"), "floor normal"),
        _unit_vector(frame.get("floor_alignment_forward"), "floor_alignment_forward"),
    ])
    for label, basis in (("trajectory basis", before), ("floor-aligned basis", after)):
        error = float(np.linalg.norm(basis.T @ basis - np.eye(3), ord="fro"))
        determinant = float(np.linalg.det(basis))
        if error > 0.03 or abs(determinant - 1.0) > 0.03:
            raise ValueError(f"{label} is not a proper orthonormal frame (error={error}, det={determinant})")
    return origin, before @ after


def transform_world_points(points: np.ndarray, origin: np.ndarray, rotation: np.ndarray) -> np.ndarray:
    values = np.asarray(points, dtype=np.float64)
    if values.ndim != 2 or values.shape[1] != 3 or not np.isfinite(values).all():
        raise ValueError("points must be a finite Nx3 array")
    return (values - origin[None, :]) @ rotation


def distance_summary(distances: np.ndarray) -> dict:
    d = np.asarray(distances, dtype=np.float64)
    d = d[np.isfinite(d)]
    if not len(d):
        raise ValueError("no finite point distances")
    return {
        "count": int(len(d)),
        "mean_m": float(np.mean(d)),
        "rmse_m": float(np.sqrt(np.mean(d * d))),
        "median_m": float(np.median(d)),
        "p90_m": float(np.percentile(d, 90)),
        "p95_m": float(np.percentile(d, 95)),
        "p99_m": float(np.percentile(d, 99)),
    }


def f_score(a_to_b: np.ndarray, b_to_a: np.ndarray, threshold_m: float) -> dict:
    precision = float(np.mean(a_to_b < threshold_m))
    recall = float(np.mean(b_to_a < threshold_m))
    score = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"threshold_m": threshold_m, "precision": precision, "recall": recall, "f_score": score}


def validate_aligned(
    reference_path: Path,
    geometry_report_path: Path,
    mesh_path: Path,
    output_dir: Path,
    voxel_size_m: float = 0.03,
    mesh_sample_count: int = 1_000_000,
) -> dict:
    try:
        import open3d as o3d
        from scipy.spatial import cKDTree
    except ImportError as exc:
        raise RuntimeError("aligned FARO validation requires Open3D and SciPy") from exc

    report = json.loads(geometry_report_path.read_text(encoding="utf-8"))
    if report.get("geometry_source") != "independent_measured_faro_point_cloud":
        raise ValueError("reference geometry is not identified as independent FARO measurement")
    source_hashes = report.get("source_hashes", {})
    for key in ("faro_ply_sha256", "transform_sha256", "trajectory_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}", str(source_hashes.get(key, ""))):
            raise ValueError(f"missing or invalid source provenance hash: {key}")
    aligned_record = report.get("aligned_point_cloud", {})
    actual_reference_hash = sha256_file(reference_path)
    if actual_reference_hash != aligned_record.get("sha256"):
        raise ValueError("aligned FARO reference hash does not match its geometry report")

    reference = o3d.io.read_point_cloud(str(reference_path))
    mesh = o3d.io.read_triangle_mesh(str(mesh_path))
    if len(reference.points) < 10000:
        raise ValueError("FARO-derived reference cloud is empty or unexpectedly small")
    if not mesh.has_vertices() or not mesh.has_triangles():
        raise ValueError("TSDF input must be a non-empty triangle mesh")

    origin, rotation = aligned_frame_transform(report)
    vertices = np.asarray(mesh.vertices, dtype=np.float64)
    transformed_vertices = transform_world_points(vertices, origin, rotation)
    transformed_mesh = o3d.geometry.TriangleMesh(mesh)
    transformed_mesh.vertices = o3d.utility.Vector3dVector(transformed_vertices)
    o3d.utility.random.seed(20261217)
    sampled = transformed_mesh.sample_points_uniformly(number_of_points=mesh_sample_count)

    faro_down = reference.voxel_down_sample(voxel_size_m)
    mesh_down = sampled.voxel_down_sample(voxel_size_m)
    if len(faro_down.points) < 1000 or len(mesh_down.points) < 1000:
        raise ValueError("downsampled clouds are too small for a meaningful comparison")

    faro_points = np.asarray(faro_down.points, dtype=np.float64)
    mesh_points = np.asarray(mesh_down.points, dtype=np.float64)
    mesh_tree = cKDTree(mesh_points)
    faro_tree = cKDTree(faro_points)
    faro_to_mesh = mesh_tree.query(faro_points, k=1, workers=-1)[0]
    mesh_to_faro = faro_tree.query(mesh_points, k=1, workers=-1)[0]

    output_dir.mkdir(parents=True, exist_ok=True)
    report_out = {
        "dataset": "Redwood Indoor LiDAR-RGBD Bedroom",
        "reference": "independent FARO Focus 3D X330 HDR merged/resampled point cloud",
        "reference_frame": "gravity_aligned_room",
        "alignment_method": "shared stored FARO-to-RGBD rigid transform and camera-trajectory room basis; no ICP",
        "faro_source_sha256": source_hashes["faro_ply_sha256"],
        "faro_aligned_artifact_sha256": actual_reference_hash,
        "transform_sha256": source_hashes["transform_sha256"],
        "trajectory_sha256": source_hashes["trajectory_sha256"],
        "tsdf_mesh_sha256": sha256_file(mesh_path),
        "tsdf_vertices": int(len(mesh.vertices)),
        "tsdf_triangles": int(len(mesh.triangles)),
        "voxel_size_m": voxel_size_m,
        "mesh_sample_count_requested": mesh_sample_count,
        "faro_points_after_downsample": int(len(faro_points)),
        "tsdf_points_after_downsample": int(len(mesh_points)),
        "faro_to_tsdf": distance_summary(faro_to_mesh),
        "tsdf_to_faro": distance_summary(mesh_to_faro),
        "f_scores": [f_score(mesh_to_faro, faro_to_mesh, t) for t in (0.02, 0.05, 0.10)],
        "metric_status": "diagnostic_only_pending_explicit_acceptance_thresholds",
        "walkability_certified": False,
        "note": (
            "Distances are measured in a shared metric frame without ICP refinement. "
            "They quantify reconstruction agreement only; they do not prove doorway topology, "
            "vertical capsule clearance, collision correctness or free-walk."
        ),
    }
    out = output_dir / "redwood_faro_aligned_tsdf_validation_report.json"
    out.write_text(json.dumps(report_out, indent=2) + "\n", encoding="utf-8")
    np.savetxt(output_dir / "rgbd_world_to_faro_room_rotation.txt", rotation, fmt="%.12e")
    (output_dir / "rgbd_world_to_faro_room_origin.txt").write_text(
        " ".join(f"{x:.12e}" for x in origin) + "\n", encoding="utf-8"
    )
    return report_out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--geometry-report", type=Path, required=True)
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--voxel-size", type=float, default=0.03)
    parser.add_argument("--mesh-sample-count", type=int, default=1_000_000)
    args = parser.parse_args()
    try:
        print(json.dumps(validate_aligned(
            args.reference, args.geometry_report, args.mesh, args.output_dir,
            args.voxel_size, args.mesh_sample_count
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
