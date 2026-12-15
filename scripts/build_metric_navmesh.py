#!/usr/bin/env python3
"""Build a conservative, diagnostic walk-region grid from metric FARO points.

Only cells with observed floor support are candidates. Cells containing measured
points in the standing-body volume are blocked, then both unknown boundaries
and obstacles are inflated by the requested capsule radius. This is a grid
navigation surface, not a release certification: door/opening semantics,
vertical clearance completeness and scan coverage still need independent gates.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np


def _indices(points: np.ndarray, origin: np.ndarray, cell: float) -> np.ndarray:
    # Floating-point samples on exact cell boundaries must not fall into the
    # preceding cell because of representation error (e.g. 0.08 m spacing).
    return np.floor((points[:, [0, 2]] - origin) / cell + 1e-7).astype(np.int64)


def _edt_1d(values: np.ndarray) -> np.ndarray:
    """Exact squared Euclidean distance transform of a 1D cost array."""
    f = np.asarray(values, dtype=np.float64)
    n = len(f)
    finite = np.flatnonzero(np.isfinite(f))
    out = np.full(n, np.inf, dtype=np.float64)
    if not len(finite):
        return out
    sites = np.zeros(len(finite), dtype=np.int64)
    cuts = np.empty(len(finite) + 1, dtype=np.float64)
    k = 0
    sites[0] = finite[0]
    cuts[0], cuts[1] = -np.inf, np.inf
    for q in finite[1:]:
        s = ((f[q] + q * q) - (f[sites[k]] + sites[k] * sites[k])) / (2.0 * (q - sites[k]))
        while s <= cuts[k]:
            k -= 1
            s = ((f[q] + q * q) - (f[sites[k]] + sites[k] * sites[k])) / (2.0 * (q - sites[k]))
        k += 1
        sites[k] = q
        cuts[k], cuts[k + 1] = s, np.inf
    k = 0
    for q in range(n):
        while cuts[k + 1] < q:
            k += 1
        delta = q - sites[k]
        out[q] = delta * delta + f[sites[k]]
    return out


def _distance_to_blocked(mask: np.ndarray, cell_size_m: float) -> np.ndarray:
    """Exact Euclidean distance to False cells, with an explicit false border."""
    padded = np.pad(mask, 1, mode="constant", constant_values=False)
    costs = np.where(padded, np.inf, 0.0)
    vertical = np.empty_like(costs)
    for x in range(costs.shape[1]):
        vertical[:, x] = _edt_1d(costs[:, x])
    squared = np.empty_like(vertical)
    for z in range(vertical.shape[0]):
        squared[z, :] = _edt_1d(vertical[z, :])
    return np.sqrt(squared[1:-1, 1:-1]) * cell_size_m


def _label_components(mask: np.ndarray) -> tuple[np.ndarray, int]:
    """Four-neighbour connected components without optional binary dependencies."""
    from collections import deque
    labels = np.zeros(mask.shape, dtype=np.int32)
    component = 0
    nz, nx = mask.shape
    for z, x in zip(*np.where(mask)):
        if labels[z, x] != 0:
            continue
        component += 1
        labels[z, x] = component
        queue = deque([(int(z), int(x))])
        while queue:
            cz, cx = queue.popleft()
            for zz, xx in ((cz - 1, cx), (cz + 1, cx), (cz, cx - 1), (cz, cx + 1)):
                if 0 <= zz < nz and 0 <= xx < nx and mask[zz, xx] and labels[zz, xx] == 0:
                    labels[zz, xx] = component
                    queue.append((zz, xx))
    return labels, component


def _inside_polygon_grid(origin: np.ndarray, nx: int, nz: int,
                        cell_size_m: float, polygon: list[list[float]]) -> np.ndarray:
    """Rasterize a metric XZ polygon at grid-cell centres (even/odd rule)."""
    if len(polygon) < 3:
        raise ValueError("room polygon requires at least three points")
    x = origin[0] + (np.arange(nx) + 0.5) * cell_size_m
    z = origin[1] + (np.arange(nz) + 0.5) * cell_size_m
    xx, zz = np.meshgrid(x, z)
    inside = np.zeros((nz, nx), dtype=bool)
    poly = np.asarray(polygon, dtype=np.float64)
    for i in range(len(poly)):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % len(poly)]
        crosses = (z1 > zz) != (z2 > zz)
        denom = z2 - z1
        if abs(denom) < 1e-12:
            continue
        x_cross = x1 + (zz - z1) * (x2 - x1) / denom
        inside ^= crosses & (xx < x_cross)
    return inside


def build_walk_grid(points: np.ndarray, floor_y: float, *,
                    cell_size_m: float = 0.08,
                    player_radius_m: float = 0.30,
                    floor_band_m: float = 0.035,
                    body_min_m: float = 0.12,
                    body_max_m: float = 1.85,
                    min_floor_points: int = 1,
                    min_obstacle_points: int = 1,
                    min_component_area_m2: float = 1.0,
                    reference_floor_area_m2: float | None = None,
                    room_polygon_xz_m: list[list[float]] | None = None) -> dict:
    p = np.asarray(points, dtype=np.float64)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 10:
        raise ValueError("expected at least ten XYZ metric points")
    if not np.isfinite(p).all():
        p = p[np.isfinite(p).all(axis=1)]
    if not np.isfinite([floor_y, cell_size_m, player_radius_m]).all():
        raise ValueError("grid parameters must be finite")
    if cell_size_m <= 0 or player_radius_m < 0:
        raise ValueError("cell size must be positive and radius non-negative")

    floor = p[np.abs(p[:, 1] - floor_y) <= floor_band_m]
    if len(floor) < 10:
        raise ValueError("insufficient measured floor points for navigation grid")
    lower = floor[:, [0, 2]].min(axis=0)
    upper = floor[:, [0, 2]].max(axis=0)
    if room_polygon_xz_m is not None:
        polygon = np.asarray(room_polygon_xz_m, dtype=np.float64)
        if polygon.ndim != 2 or polygon.shape[1] != 2 or not np.isfinite(polygon).all():
            raise ValueError("room polygon must be a finite Nx2 metric XZ array")
        lower = np.minimum(lower, polygon.min(axis=0))
        upper = np.maximum(upper, polygon.max(axis=0))
    origin = np.floor(lower / cell_size_m) * cell_size_m
    dims = np.ceil((upper - origin) / cell_size_m).astype(int) + 1
    # Guard against corrupt scale / runaway allocation.
    if np.any(dims <= 0) or int(dims[0]) * int(dims[1]) > 4_000_000:
        raise ValueError("navigation grid dimensions exceed safety limit")
    nx, nz = map(int, dims)
    floor_idx = _indices(floor, origin, cell_size_m)
    floor_count = np.zeros((nz, nx), dtype=np.uint32)
    np.add.at(floor_count, (floor_idx[:, 1], floor_idx[:, 0]), 1)

    body = p[(p[:, 1] > floor_y + body_min_m) &
             (p[:, 1] < floor_y + body_max_m)]
    body_idx = _indices(body, origin, cell_size_m)
    obstacle_count = np.zeros((nz, nx), dtype=np.uint32)
    max_obstacle_h = np.zeros((nz, nx), dtype=np.float32)
    if len(body_idx):
        inside = ((body_idx[:, 0] >= 0) & (body_idx[:, 0] < nx) &
                  (body_idx[:, 1] >= 0) & (body_idx[:, 1] < nz))
        bi = body_idx[inside]
        bh = (body[inside, 1] - floor_y).astype(np.float32)
        np.add.at(obstacle_count, (bi[:, 1], bi[:, 0]), 1)
        np.maximum.at(max_obstacle_h, (bi[:, 1], bi[:, 0]), bh)

    if room_polygon_xz_m is None:
        room_mask = np.ones((nz, nx), dtype=bool)
    else:
        room_mask = _inside_polygon_grid(origin, nx, nz, cell_size_m, room_polygon_xz_m)
    observed_floor = (floor_count >= int(min_floor_points)) & room_mask
    occupied = (obstacle_count >= int(min_obstacle_points)) & room_mask
    measured_surface = observed_floor | occupied
    unknown_cells = room_mask & ~measured_surface
    raw_free = observed_floor & ~occupied & room_mask

    # Conservative Euclidean clearance from every blocked or unobserved cell.
    # EDT measures centre-to-centre distance. Subtract the blocked cell's
    # half-diagonal so the capsule clears the entire blocked square, not only
    # its centre (conservative for walls, obstacles and unknown scan holes).
    clearance = np.maximum(
        0.0, _distance_to_blocked(raw_free, cell_size_m) - cell_size_m * np.sqrt(2.0) / 2.0
    )
    walkable = raw_free & (clearance + 1e-9 >= player_radius_m)
    labels, component_count = _label_components(walkable)
    counts = np.bincount(labels.ravel())[1:] if component_count else np.array([])
    component_areas = sorted((float(n * cell_size_m ** 2) for n in counts), reverse=True)
    largest_area = component_areas[0] if component_areas else 0.0
    # Export only the largest connected region: isolated scan fragments must
    # never become separately teleportable islands in the navigation surface.
    if component_count:
        largest_label = int(np.argmax(counts)) + 1
        walkable = labels == largest_label
    else:
        walkable = np.zeros_like(raw_free, dtype=bool)
    candidate_valid = largest_area >= min_component_area_m2
    observed_floor_area = float(observed_floor.sum() * cell_size_m ** 2)
    floor_coverage_ratio = (
        observed_floor_area / reference_floor_area_m2
        if reference_floor_area_m2 and reference_floor_area_m2 > 0 else None
    )
    measured_coverage_ratio = (
        float(measured_surface.sum()) / float(room_mask.sum())
        if int(room_mask.sum()) > 0 else None
    )

    # Triangulate each accepted grid cell as two metric triangles.
    vertices: list[list[float]] = []
    triangles: list[list[int]] = []
    vertex_ids: dict[tuple[int, int], int] = {}
    for iz, ix in zip(*np.where(walkable)):
        corners = [(ix, iz), (ix + 1, iz), (ix + 1, iz + 1), (ix, iz + 1)]
        ids = []
        for gx, gz in corners:
            key = (int(gx), int(gz))
            if key not in vertex_ids:
                vertex_ids[key] = len(vertices)
                vertices.append([float(origin[0] + gx * cell_size_m),
                                 float(floor_y),
                                 float(origin[1] + gz * cell_size_m)])
            ids.append(vertex_ids[key])
        triangles.extend([[ids[0], ids[2], ids[1]], [ids[0], ids[3], ids[2]]])

    # Export occupied cells as metric vertical collision prisms, row-run compressed.
    collision_runs = []
    for iz in range(nz):
        xs = np.flatnonzero(occupied[iz])
        if not len(xs):
            continue
        start = prev = int(xs[0])
        max_h = float(max_obstacle_h[iz, start])
        for raw_x in xs[1:]:
            x = int(raw_x)
            if x == prev + 1:
                max_h = max(max_h, float(max_obstacle_h[iz, x]))
                prev = x
                continue
            collision_runs.append({
                "min_x": float(origin[0] + start * cell_size_m),
                "max_x": float(origin[0] + (prev + 1) * cell_size_m),
                "min_z": float(origin[1] + iz * cell_size_m),
                "max_z": float(origin[1] + (iz + 1) * cell_size_m),
                "height_m": round(max_h, 3),
            })
            start = prev = x
            max_h = float(max_obstacle_h[iz, x])
        collision_runs.append({
            "min_x": float(origin[0] + start * cell_size_m),
            "max_x": float(origin[0] + (prev + 1) * cell_size_m),
            "min_z": float(origin[1] + iz * cell_size_m),
            "max_z": float(origin[1] + (iz + 1) * cell_size_m),
            "height_m": round(max_h, 3),
        })

    return {
        "schema": "panodrome.metric_navigation_grid/0.1",
        "units": "metres",
        "coordinate_frame": "gravity_aligned_room",
        "grid": {"origin_xz_m": origin.tolist(), "cell_size_m": cell_size_m,
                 "width_cells": nx, "height_cells": nz,
                 "walkable_cell_indices": [
                     int(iz * nx + ix) for iz, ix in zip(*np.where(walkable))
                 ]},
        "agent": {"player_radius_m": player_radius_m,
                  "body_min_m": body_min_m, "body_max_m": body_max_m},
        "evidence": {"floor_point_count": int(len(floor)),
                     "body_volume_point_count": int(len(body)),
                     "observed_floor_cells": int(observed_floor.sum()),
                     "observed_floor_area_m2": round(observed_floor_area, 3),
                     "reference_floor_hull_area_m2": reference_floor_area_m2,
                     "floor_coverage_ratio": round(float(floor_coverage_ratio), 4)
                     if floor_coverage_ratio is not None else None,
                     "floor_coverage_gate_pass": (
                         bool(floor_coverage_ratio >= 0.90)
                         if floor_coverage_ratio is not None else None
                     ),
                     "room_polygon_cells": int(room_mask.sum()),
                     "measured_surface_cells": int(measured_surface.sum()),
                     "unknown_room_cells": int(unknown_cells.sum()),
                     "measured_surface_coverage_ratio": round(float(measured_coverage_ratio), 4)
                     if measured_coverage_ratio is not None else None,
                     "measured_surface_coverage_gate_pass": (
                         bool(measured_coverage_ratio >= 0.90)
                         if measured_coverage_ratio is not None else None
                     ),
                     "blocked_obstacle_cells": int(occupied.sum()),
                     "walkable_cells": int(walkable.sum()),
                     "component_count_before_filter": int(component_count),
                     "discarded_component_count": max(0, int(component_count) - 1),
                     "component_areas_m2": component_areas,
                     "largest_component_area_m2": round(largest_area, 3)},
        "navmesh_candidate": {"vertices_xyz_m": vertices,
                              "triangles": triangles,
                              "triangle_count": len(triangles),
                              "candidate_valid": bool(candidate_valid)},
        "collision_prisms": collision_runs,
        "certification": {"walkability_certified": False,
                          "reason": "Diagnostic grid only: openings, vertical clearance, occlusion completeness, scan coverage and collision mesh validation are not yet proven."},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--points-npy", type=Path, help="N x 3 metric points")
    source.add_argument("--ply", type=Path, help="Open3D-readable metric point cloud")
    parser.add_argument("--report", type=Path,
                        help="Extractor JSON report; supplies measured floor offset")
    parser.add_argument("--floor-y", type=float)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cell-size", type=float, default=0.08)
    parser.add_argument("--sweep-cells", type=float, nargs="+",
                        help="Also evaluate these cell sizes using the same point cloud")
    parser.add_argument("--sweep-tolerance", type=float, default=0.25)
    parser.add_argument("--player-radius", type=float, default=0.30)
    args = parser.parse_args()
    if args.points_npy:
        points = np.load(args.points_npy)
    else:
        try:
            import open3d as o3d
        except ImportError as exc:
            raise RuntimeError("--ply input requires open3d") from exc
        cloud = o3d.io.read_point_cloud(str(args.ply))
        points = np.asarray(cloud.points, dtype=np.float64)
    floor_y = args.floor_y
    reference_floor_area = None
    room_polygon = None
    if args.report:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        if floor_y is None:
            floor_y = -float(report["floor"]["offset_m"])
        reference_floor_area = float(report["walls"]["wall_envelope"]["area_m2"])
        room_polygon = report["walls"]["wall_envelope"]["polygon_xz_m"]
    if floor_y is None:
        parser.error("provide --floor-y or --report")
    result = build_walk_grid(points, floor_y, cell_size_m=args.cell_size,
                             player_radius_m=args.player_radius,
                             reference_floor_area_m2=reference_floor_area,
                             room_polygon_xz_m=room_polygon)
    if args.sweep_cells:
        sweep = []
        for cell in args.sweep_cells:
            candidate = result if abs(cell - args.cell_size) < 1e-9 else build_walk_grid(
                points, floor_y, cell_size_m=cell,
                player_radius_m=args.player_radius,
                reference_floor_area_m2=reference_floor_area,
                room_polygon_xz_m=room_polygon)
            sweep.append({
                "cell_size_m": cell,
                "largest_component_area_m2": candidate["evidence"]["largest_component_area_m2"],
                "component_count_before_filter": candidate["evidence"]["component_count_before_filter"],
                "walkable_cells": candidate["evidence"]["walkable_cells"],
                "floor_coverage_ratio": candidate["evidence"]["floor_coverage_ratio"],
                "measured_surface_coverage_ratio": candidate["evidence"]["measured_surface_coverage_ratio"],
                "unknown_room_cells": candidate["evidence"]["unknown_room_cells"],
                "candidate_valid": candidate["navmesh_candidate"]["candidate_valid"],
            })
        areas = [item["largest_component_area_m2"] for item in sweep]
        median_area = float(np.median(areas)) if areas else 0.0
        spread = ((max(areas) - min(areas)) / median_area) if median_area > 0 else None
        result["resolution_sweep"] = {
            "results": sweep,
            "relative_area_spread": round(float(spread), 4) if spread is not None else None,
            "tolerance": args.sweep_tolerance,
            "stable": bool(spread is not None and spread <= args.sweep_tolerance),
            "note": "The sweep uses the same metric FARO points and gravity frame; it does not depend on ERP render resolution.",
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("navmesh_candidate", "collision_prisms")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
