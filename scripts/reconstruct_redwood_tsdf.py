#!/usr/bin/env python3
"""Reconstruct the Redwood Bedroom from metric RGB-D frames using Open3D TSDF fusion."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from redwood_rgbd_to_erp import camera_to_world, frame_id, read_trajectory


def select_frame_indices(frame_count: int, stride: int, max_frames: int | None = None) -> list[int]:
    if frame_count <= 0 or stride <= 0:
        raise ValueError("frame_count and stride must be positive")
    indices = list(range(0, frame_count, stride))
    return indices[:max_frames] if max_frames is not None else indices


def to_world_to_camera(pose: np.ndarray, pose_direction: str = "camera-to-world") -> np.ndarray:
    if pose_direction == "camera-to-world":
        return np.linalg.inv(pose)
    if pose_direction == "world-to-camera":
        return pose
    raise ValueError(f"unsupported pose direction: {pose_direction}")


def reconstruct_tsdf(
    input_root: Path,
    output_dir: Path,
    frame_stride: int = 10,
    voxel_length: float = 0.02,
    sdf_trunc: float = 0.06,
    depth_trunc: float = 8.0,
    pose_direction: str = "camera-to-world",
    max_frames: int | None = None,
) -> dict:
    try:
        import open3d as o3d
    except ImportError as exc:
        raise RuntimeError("TSDF reconstruction requires Open3D") from exc

    colors = {frame_id(p): p for p in (input_root / "image").glob("*.jpg")}
    depths = {frame_id(p): p for p in (input_root / "depth").glob("*.png")}
    common = sorted(set(colors) & set(depths))
    if not common or len(common) != len(colors) or len(common) != len(depths):
        raise ValueError("RGB and depth frame inventories are missing or mismatched")
    trajectory = read_trajectory(input_root / "bedroom.log")
    if len(trajectory) != len(common):
        raise ValueError(f"pose/frame count mismatch: {len(trajectory)} vs {len(common)}")

    indices = select_frame_indices(len(common), frame_stride, max_frames)
    intrinsic = o3d.camera.PinholeCameraIntrinsic(
        640, 480, 525.0, 525.0, 319.5, 239.5
    )
    volume = o3d.pipelines.integration.ScalableTSDFVolume(
        voxel_length=float(voxel_length),
        sdf_trunc=float(sdf_trunc),
        color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
    )

    integrated = 0
    for sequence_index in indices:
        fid = common[sequence_index]
        color = o3d.io.read_image(str(colors[fid]))
        depth = o3d.io.read_image(str(depths[fid]))
        rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
            color,
            depth,
            depth_scale=1000.0,
            depth_trunc=float(depth_trunc),
            convert_rgb_to_intensity=False,
        )
        pose = camera_to_world(trajectory[sequence_index][1], pose_direction)
        extrinsic = to_world_to_camera(pose, "camera-to-world")
        volume.integrate(rgbd, intrinsic, extrinsic)
        integrated += 1

    mesh = volume.extract_triangle_mesh()
    if not mesh.has_vertices() or not mesh.has_triangles():
        raise ValueError("TSDF integration produced no triangle mesh")
    mesh.compute_vertex_normals()
    output_dir.mkdir(parents=True, exist_ok=True)
    mesh_path = output_dir / "redwood_bedroom_tsdf_mesh.ply"
    if not o3d.io.write_triangle_mesh(str(mesh_path), mesh, write_vertex_colors=True):
        raise RuntimeError("failed to write TSDF mesh")

    vertices = np.asarray(mesh.vertices)
    bounds_min = vertices.min(axis=0)
    bounds_max = vertices.max(axis=0)
    report = {
        "dataset": "Redwood Indoor LiDAR-RGBD — Bedroom",
        "reconstruction": "Open3D ScalableTSDFVolume",
        "rgbd_sensor": "Asus Xtion Live",
        "depth_units": "millimetres converted to metres by depth_scale=1000",
        "pose_direction": pose_direction,
        "camera_intrinsics": {"width": 640, "height": 480, "fx": 525.0, "fy": 525.0,
                              "cx": 319.5, "cy": 239.5},
        "source_frame_count": len(common),
        "integrated_frame_count": integrated,
        "frame_stride": frame_stride,
        "voxel_length_m": voxel_length,
        "sdf_trunc_m": sdf_trunc,
        "depth_trunc_m": depth_trunc,
        "vertices": int(len(mesh.vertices)),
        "triangles": int(len(mesh.triangles)),
        "bounds_min_world_m": [round(float(x), 5) for x in bounds_min],
        "bounds_max_world_m": [round(float(x), 5) for x in bounds_max],
        "source_trajectory_sha256": hashlib.sha256((input_root / "bedroom.log").read_bytes()).hexdigest(),
        "mesh": {"path": str(mesh_path), "bytes": mesh_path.stat().st_size,
                 "sha256": hashlib.sha256(mesh_path.read_bytes()).hexdigest()},
        "faro_ground_truth_compared": False,
        "walkability_certified": False,
        "note": "TSDF mesh reconstructed from metric RGB-D with estimated camera poses; not the independent FARO scan.",
    }
    (output_dir / "redwood_bedroom_tsdf_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--frame-stride", type=int, default=10)
    parser.add_argument("--voxel-length", type=float, default=0.02)
    parser.add_argument("--sdf-trunc", type=float, default=0.06)
    parser.add_argument("--depth-trunc", type=float, default=8.0)
    parser.add_argument("--pose-direction", choices=("camera-to-world", "world-to-camera"),
                        default="camera-to-world")
    parser.add_argument("--max-frames", type=int)
    args = parser.parse_args()
    try:
        print(json.dumps(reconstruct_tsdf(
            args.input_root, args.output_dir, args.frame_stride, args.voxel_length,
            args.sdf_trunc, args.depth_trunc, args.pose_direction, args.max_frames
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
