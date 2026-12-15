#!/usr/bin/env python3
"""Render a Redwood reconstructed room mesh into a dense equirectangular depth map.

The mesh is an RGB-D reconstruction product, not the independent FARO scan.
This creates a dense visual/geometry candidate; all output remains uncertified
until compared with the FARO reference and passed through walkability gates.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from align_erp_gravity import estimate_floor_plane
from redwood_rgbd_to_erp import camera_to_world, make_room_basis, read_trajectory


def erp_ray_directions(width: int, height: int) -> np.ndarray:
    rows, cols = np.mgrid[0:height, 0:width]
    theta = ((cols + 0.5) / width) * (2.0 * np.pi) - np.pi
    phi = np.pi / 2.0 - ((rows + 0.5) / height) * np.pi
    cos_phi = np.cos(phi)
    return np.stack([
        cos_phi * np.sin(theta),
        np.sin(phi),
        cos_phi * np.cos(theta),
    ], axis=-1).astype(np.float32)


def render_mesh_to_erp(
    mesh_path: Path,
    trajectory_path: Path,
    output_dir: Path,
    width: int = 1024,
    height: int = 512,
    pose_direction: str = "camera-to-world",
) -> dict:
    try:
        import open3d as o3d
    except ImportError as exc:
        raise RuntimeError("mesh ERP rendering requires Open3D") from exc

    trajectory = read_trajectory(trajectory_path)
    poses = [camera_to_world(pose, pose_direction) for _, pose in trajectory]
    center, right0, up0, forward0 = make_room_basis(poses)

    source_mesh = o3d.io.read_triangle_mesh(str(mesh_path), enable_post_processing=False)
    if not source_mesh.has_vertices() or not source_mesh.has_triangles():
        raise ValueError("Redwood PLY must contain a triangle mesh, not only a point cloud")
    vertices_world = np.asarray(source_mesh.vertices, dtype=np.float64)
    triangles = np.asarray(source_mesh.triangles, dtype=np.int32)
    relative = vertices_world - center[None, :]
    vertices_local = np.stack([
        relative @ right0,
        relative @ up0,
        relative @ forward0,
    ], axis=1)

    floor = estimate_floor_plane(vertices_local, up_hint=np.asarray([0.0, 1.0, 0.0]))
    up = floor["normal"]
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

    vertices_aligned = np.stack([
        vertices_local @ right,
        vertices_local @ up,
        vertices_local @ forward,
    ], axis=1)
    mesh = o3d.geometry.TriangleMesh()
    mesh.vertices = o3d.utility.Vector3dVector(vertices_aligned)
    mesh.triangles = o3d.utility.Vector3iVector(triangles)
    has_colors = source_mesh.has_vertex_colors()
    if has_colors:
        mesh.vertex_colors = source_mesh.vertex_colors
    mesh.compute_triangle_normals()

    tensor_mesh = o3d.t.geometry.TriangleMesh.from_legacy(mesh)
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(tensor_mesh)

    directions = erp_ray_directions(width, height).reshape(-1, 3)
    origins = np.zeros_like(directions)
    rays = np.concatenate([origins, directions], axis=1).astype(np.float32)
    answer = scene.cast_rays(o3d.core.Tensor(rays, dtype=o3d.core.Dtype.Float32))
    t_hit = answer["t_hit"].numpy()
    primitive_ids = answer["primitive_ids"].numpy()
    primitive_uvs = answer["primitive_uvs"].numpy()

    valid = np.isfinite(t_hit) & (t_hit > 0.05) & (t_hit < 30.0)
    depth = t_hit.reshape(height, width).astype(np.float32)
    depth[~valid.reshape(height, width)] = np.nan

    rgb = np.zeros((height * width, 3), dtype=np.uint8)
    if has_colors and np.any(valid):
        vertex_colors = np.asarray(mesh.vertex_colors, dtype=np.float64)
        hit_triangles = triangles[primitive_ids[valid].astype(np.int64)]
        uv = primitive_uvs[valid].astype(np.float64)
        w0 = 1.0 - uv[:, 0] - uv[:, 1]
        colors = (
            vertex_colors[hit_triangles[:, 0]] * w0[:, None]
            + vertex_colors[hit_triangles[:, 1]] * uv[:, 0, None]
            + vertex_colors[hit_triangles[:, 2]] * uv[:, 1, None]
        )
        rgb[valid] = np.clip(colors * 255.0, 0, 255).astype(np.uint8)
    else:
        rgb[valid] = 160
    rgb = rgb.reshape(height, width, 3)

    output_dir.mkdir(parents=True, exist_ok=True)
    depth_path = output_dir / "redwood_bedroom_mesh_depth_erp.npy"
    color_path = output_dir / "redwood_bedroom_mesh_rgb_erp.png"
    np.save(depth_path, depth)
    Image.fromarray(rgb).save(color_path)
    report = {
        "source_mesh": str(mesh_path),
        "source_mesh_sha256": hashlib.sha256(mesh_path.read_bytes()).hexdigest(),
        "trajectory_sha256": hashlib.sha256(trajectory_path.read_bytes()).hexdigest(),
        "vertices": int(len(vertices_world)),
        "triangles": int(len(triangles)),
        "mesh_has_vertex_colors": bool(has_colors),
        "pose_direction": pose_direction,
        "room_origin_world": [round(float(x), 6) for x in center],
        "floor_plane_from_mesh": {
            "normal_local": [round(float(x), 7) for x in floor["normal"]],
            "camera_to_floor_m": round(float(floor["offset"]), 6),
            "inlier_count": floor["inlier_count"],
            "inlier_fraction": round(floor["inlier_fraction"], 6),
            "rms_m": round(floor["rms_m"], 6),
        },
        "erp_size": [width, height],
        "ray_hit_fraction": round(float(valid.mean()), 6),
        "depth_units": "metres",
        "geometry_source": "estimated_from_redwood_rgbd_reconstruction_mesh",
        "faro_ground_truth_compared": False,
        "walkability_certified": False,
        "note": (
            "Dense raycast from the dataset reconstruction mesh. This is not the FARO scan "
            "and does not independently certify scale, topology, collision or free-walk."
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
    (output_dir / "redwood_bedroom_mesh_erp_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mesh", type=Path, required=True)
    parser.add_argument("--trajectory", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=512)
    parser.add_argument("--pose-direction", choices=("camera-to-world", "world-to-camera"),
                        default="camera-to-world")
    args = parser.parse_args()
    try:
        print(json.dumps(render_mesh_to_erp(
            args.mesh, args.trajectory, args.output_dir,
            args.width, args.height, args.pose_direction
        ), indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
