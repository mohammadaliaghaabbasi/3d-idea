#!/usr/bin/env python3
"""Validate the Redwood RGB-D TSDF mesh against the independent FARO bedroom scan."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def estimate_scale_from_correspondences(source_aligned: np.ndarray, target: np.ndarray) -> float:
    """Least-squares scalar after rigid alignment; input arrays are paired Nx3."""
    if source_aligned.shape != target.shape or source_aligned.ndim != 2 or source_aligned.shape[1] != 3:
        raise ValueError("paired point arrays must have identical Nx3 shape")
    if len(source_aligned) < 3:
        raise ValueError("at least three correspondences are required")
    src = source_aligned - source_aligned.mean(axis=0)
    dst = target - target.mean(axis=0)
    denom = float(np.sum(src * src))
    if denom <= 1e-12:
        raise ValueError("source correspondences have zero variance")
    return float(np.sum(src * dst) / denom)


def distance_summary(distances: np.ndarray) -> dict:
    d = distances[np.isfinite(distances)]
    if len(d) == 0:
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


def f_score(precision_dist: np.ndarray, recall_dist: np.ndarray, threshold: float) -> dict:
    precision = float(np.mean(precision_dist < threshold))
    recall = float(np.mean(recall_dist < threshold))
    score = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "threshold_m": threshold,
        "precision": precision,
        "recall": recall,
        "f_score": score,
    }


def validate_against_faro(
    faro_path: Path,
    tsdf_mesh_path: Path,
    initial_transform_path: Path,
    output_dir: Path,
    voxel_size: float = 0.03,
    mesh_sample_count: int = 1_000_000,
) -> dict:
    try:
        import open3d as o3d
        from scipy.spatial import cKDTree
    except ImportError as exc:
        raise RuntimeError("FARO validation requires Open3D and SciPy") from exc

    faro = o3d.io.read_point_cloud(str(faro_path))
    if len(faro.points) < 10000:
        raise ValueError("FARO point cloud is empty or unexpectedly small")
    mesh = o3d.io.read_triangle_mesh(str(tsdf_mesh_path))
    if not mesh.has_vertices() or not mesh.has_triangles():
        raise ValueError("TSDF input must be a triangle mesh")
    transform = np.loadtxt(initial_transform_path)
    if transform.shape != (4, 4):
        raise ValueError("initial transform must be 4x4")

    source = faro.voxel_down_sample(voxel_size)
    sampled_mesh = mesh.sample_points_uniformly(number_of_points=mesh_sample_count)
    target = sampled_mesh.voxel_down_sample(voxel_size)
    if len(source.points) < 1000 or len(target.points) < 1000:
        raise ValueError("downsampled clouds are too small for ICP")

    source.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=voxel_size * 2.5, max_nn=40))
    target.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=voxel_size * 2.5, max_nn=40))

    schedule = (1.0, 0.5, 0.25, 0.10, 0.05)
    current = transform.copy()
    icp_log = []
    for threshold in schedule:
        result = o3d.pipelines.registration.registration_icp(
            source,
            target,
            threshold,
            current,
            o3d.pipelines.registration.TransformationEstimationPointToPlane(),
            o3d.pipelines.registration.ICPConvergenceCriteria(max_iteration=80),
        )
        current = result.transformation
        icp_log.append({
            "threshold_m": threshold,
            "fitness": float(result.fitness),
            "inlier_rmse_m": float(result.inlier_rmse),
        })

    aligned_source = o3d.geometry.PointCloud(source)
    aligned_source.transform(current)
    precision_dist = np.asarray(aligned_source.compute_point_cloud_distance(target), dtype=np.float64)
    recall_dist = np.asarray(target.compute_point_cloud_distance(aligned_source), dtype=np.float64)

    source_points = np.asarray(aligned_source.points)
    target_points = np.asarray(target.points)
    tree = cKDTree(target_points)
    nearest_distance, nearest_index = tree.query(source_points, k=1, workers=-1)
    correspondence_mask = nearest_distance < 0.10
    scale_estimate = estimate_scale_from_correspondences(
        source_points[correspondence_mask],
        target_points[nearest_index[correspondence_mask]],
    ) if int(correspondence_mask.sum()) >= 100 else None

    rotation = current[:3, :3]
    orthogonality_error = float(np.linalg.norm(rotation.T @ rotation - np.eye(3), ord="fro"))
    determinant = float(np.linalg.det(rotation))

    output_dir.mkdir(parents=True, exist_ok=True)
    refined_transform_path = output_dir / "bedroom_faro_to_tsdf_refined_transform.txt"
    np.savetxt(refined_transform_path, current, fmt="%.12e")
    report = {
        "faro_source": str(faro_path),
        "faro_sha256": hashlib.sha256(faro_path.read_bytes()).hexdigest(),
        "tsdf_mesh_source": str(tsdf_mesh_path),
        "tsdf_mesh_sha256": hashlib.sha256(tsdf_mesh_path.read_bytes()).hexdigest(),
        "initial_transform_source": str(initial_transform_path),
        "initial_transform_sha256": hashlib.sha256(initial_transform_path.read_bytes()).hexdigest(),
        "faro_points_original": int(len(faro.points)),
        "tsdf_vertices": int(len(mesh.vertices)),
        "tsdf_triangles": int(len(mesh.triangles)),
        "voxel_size_m": voxel_size,
        "mesh_sample_count_requested": mesh_sample_count,
        "source_points_after_downsample": int(len(source.points)),
        "target_points_after_downsample": int(len(target.points)),
        "icp_schedule": icp_log,
        "refined_transform": current.tolist(),
        "refined_transform_file": str(refined_transform_path),
        "rotation_determinant": determinant,
        "rotation_orthogonality_error": orthogonality_error,
        "scale_estimate_after_rigid_alignment": scale_estimate,
        "scale_correspondence_count": int(correspondence_mask.sum()),
        "faro_to_tsdf": distance_summary(precision_dist),
        "tsdf_to_faro": distance_summary(recall_dist),
        "f_scores": [f_score(precision_dist, recall_dist, t) for t in (0.02, 0.05, 0.10)],
        "independent_ground_truth": "FARO Focus 3D X330 HDR merged and resampled bedroom point cloud",
        "metric_status": "pending_acceptance_thresholds",
        "walkability_certified": False,
        "note": (
            "FARO is the independent ground-truth scan. ICP refinement is reported, not silently "
            "treated as proof. Compare the scale estimate and bidirectional distance metrics against "
            "explicit release tolerances before enabling unrestricted walking."
        ),
    }
    (output_dir / "redwood_faro_validation_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--faro", type=Path, required=True)
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--initial-transform", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--voxel-size", type=float, default=0.03)
    parser.add_argument("--mesh-sample-count", type=int, default=1_000_000)
    args = parser.parse_args()
    try:
        print(json.dumps(validate_against_faro(
            args.faro, args.mesh, args.initial_transform, args.output_dir,
            args.voxel_size, args.mesh_sample_count
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
