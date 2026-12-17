#!/usr/bin/env python3
"""Extract conservative, human-reviewable doorway candidates from FARO wall evidence.

An empty wall raster is only a candidate opening: occlusion and incomplete scan
coverage can create identical gaps. This tool never approves an opening or
certifies navigation. Every emitted candidate has review_required status.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_xyz_ply(path: Path) -> np.ndarray:
    """Read the binary little-endian XYZ-only PLY emitted by the FARO geometry job."""
    with path.open("rb") as stream:
        header = []
        while True:
            line = stream.readline()
            if not line:
                raise ValueError("PLY header is truncated")
            header.append(line.decode("ascii").strip())
            if header[-1] == "end_header":
                break
        if "format binary_little_endian 1.0" not in header:
            raise ValueError("expected binary_little_endian PLY")
        if not all(x in header for x in ("property double x", "property double y", "property double z")):
            raise ValueError("expected double-precision XYZ PLY vertices")
        vertex_line = next((x for x in header if x.startswith("element vertex ")), None)
        if vertex_line is None:
            raise ValueError("PLY vertex count is missing")
        count = int(vertex_line.split()[-1])
        dtype = np.dtype([("x", "<f8"), ("y", "<f8"), ("z", "<f8")])
        records = np.fromfile(stream, dtype=dtype, count=count)
        if len(records) != count:
            raise ValueError("PLY vertex payload is truncated")
        return np.column_stack((records["x"], records["y"], records["z"]))


def _components(mask: np.ndarray) -> list[np.ndarray]:
    """Eight-connected components using only the Python standard library."""
    from collections import deque
    occupied = np.asarray(mask, dtype=bool)
    visited = np.zeros(occupied.shape, dtype=bool)
    components = []
    height, width = occupied.shape
    for y, x in zip(*np.where(occupied)):
        if visited[y, x]:
            continue
        visited[y, x] = True
        queue = deque([(int(y), int(x))])
        cells = []
        while queue:
            cy, cx = queue.popleft()
            cells.append((cy, cx))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    ny, nx = cy + dy, cx + dx
                    if (0 <= ny < height and 0 <= nx < width
                            and occupied[ny, nx] and not visited[ny, nx]):
                        visited[ny, nx] = True
                        queue.append((ny, nx))
        components.append(np.asarray(cells, dtype=np.int64))
    return components


def _wall_raster(points: np.ndarray, normal_xz: np.ndarray, offset: float,
                 floor_y: float, ceiling_y: float, cell: float,
                 tolerance: float, min_points: int = 500) -> tuple[np.ndarray, float, float]:
    tangent = np.array([-normal_xz[1], normal_xz[0]], dtype=np.float64)
    signed = points[:, 0] * normal_xz[0] + points[:, 2] * normal_xz[1] + offset
    selected = points[np.abs(signed) <= tolerance]
    if len(selected) < min_points:
        return np.zeros((0, 0), dtype=bool), 0.0, 0.0
    u = selected[:, [0, 2]] @ tangent
    u_min = float(np.min(u))
    u_max = float(np.max(u))
    y_min, y_max = floor_y, ceiling_y
    nu = max(1, int(np.floor((u_max - u_min) / cell)) + 1)
    ny = max(1, int(np.floor((y_max - y_min) / cell)) + 1)
    iu = np.floor((u - u_min) / cell).astype(int)
    iy = np.floor((selected[:, 1] - y_min) / cell).astype(int)
    valid = (iu >= 0) & (iu < nu) & (iy >= 0) & (iy < ny)
    counts = np.zeros((ny, nu), dtype=np.uint16)
    np.add.at(counts, (iy[valid], iu[valid]), 1)
    # A bin needs at least one measured point; no interpolation across unknown bins.
    return counts > 0, u_min, y_min


def extract_candidates(point_cloud_path: Path, geometry_report_path: Path,
                       output_dir: Path, cell_m: float = 0.05,
                       wall_tolerance_m: float = 0.045) -> dict:
    report = json.loads(geometry_report_path.read_text(encoding="utf-8"))
    if report.get("geometry_source") != "independent_measured_faro_point_cloud":
        raise ValueError("input geometry is not independent FARO measurement")
    if report.get("status") != "metric_geometry_diagnostic_only":
        raise ValueError("unexpected FARO geometry report status")
    wall_data = report.get("walls", {}).get("wall_envelope", {})
    if not wall_data.get("valid") or len(wall_data.get("selected_wall_planes", [])) != 2:
        raise ValueError("four-wall envelope evidence is incomplete")
    floor = report.get("floor", {})
    ceiling = report.get("ceiling", {})
    floor_y = -float(floor["offset_m"])
    ceiling_height = float(ceiling["height_above_floor_m"])
    ceiling_y = floor_y + ceiling_height
    points = read_xyz_ply(point_cloud_path)
    if len(points) < 10000 or not np.isfinite(points).all():
        raise ValueError("FARO aligned point cloud is empty or invalid")

    candidates = []
    wall_reports = []
    wall_index = 0
    # Each selected family contains two opposing boundary planes.
    for family in wall_data["selected_wall_planes"]:
        for plane in family:
            nx, nz = map(float, plane["normal_xz"])
            normal = np.array([nx, nz], dtype=np.float64)
            normal /= np.linalg.norm(normal)
            offset = float(plane["offset_m"])
            raster, u_min, y_min = _wall_raster(
                points, normal, offset, floor_y, ceiling_y, cell_m, wall_tolerance_m
            )
            if raster.size == 0:
                wall_reports.append({"wall_id": wall_index, "status": "insufficient_observed_points"})
                wall_index += 1
                continue
            # Empty bins are not automatically free. Restrict candidates to gaps
            # surrounded by observed wall material on both sides and above.
            observed_density = float(np.mean(raster))
            missing = ~raster
            gap_diagnostics = []
            for component in _components(missing):
                y0, x0 = component.min(axis=0)
                y1, x1 = component.max(axis=0) + 1
                width = (x1 - x0) * cell_m
                height = (y1 - y0) * cell_m
                bottom = y_min + y0 * cell_m
                top = y_min + y1 * cell_m
                gap_box = missing[y0:y1, x0:x1]
                box_fill = float(np.mean(gap_box)) if gap_box.size else 0.0
                jamb_bins = max(1, int(round(0.10 / cell_m)))
                header_bins = max(1, int(round(0.10 / cell_m)))
                left = raster[y0:y1, max(0, x0-jamb_bins):x0]
                right = raster[y0:y1, x1:min(raster.shape[1], x1+jamb_bins)]
                header = raster[y1:min(raster.shape[0], y1+header_bins), x0:x1]
                left_support = float(np.mean(left)) if left.size else 0.0
                right_support = float(np.mean(right)) if right.size else 0.0
                header_support = float(np.mean(header)) if header.size else 0.0
                reasons = []
                if not (0.65 <= width <= 1.8):
                    reasons.append("width_outside_door_range")
                if not (1.9 <= height <= 2.8):
                    reasons.append("height_outside_door_range")
                if abs(bottom - floor_y) > 0.20:
                    reasons.append("gap_not_floor_connected")
                if top > floor_y + 2.85:
                    reasons.append("gap_top_above_candidate_range")
                if box_fill < 0.60:
                    reasons.append("irregular_or_fragmented_gap")
                if min(left_support, right_support) < 0.20:
                    reasons.append("jamb_support_incomplete")
                if header_support < 0.15:
                    reasons.append("lintel_support_incomplete")
                gap_diagnostics.append({
                    "width_m": round(float(width), 3),
                    "height_m": round(float(height), 3),
                    "bottom_offset_from_floor_m": round(float(bottom - floor_y), 3),
                    "top_offset_from_floor_m": round(float(top - floor_y), 3),
                    "bbox_fill_ratio": round(box_fill, 3),
                    "left_jamb_observation_ratio": round(left_support, 3),
                    "right_jamb_observation_ratio": round(right_support, 3),
                    "lintel_observation_ratio": round(header_support, 3),
                    "cell_count": int(len(component)),
                    "rejection_reasons": reasons,
                })
                if reasons:
                    continue
                # Require the candidate gap to be a single contiguous region,
                # not an extrapolation from sparse unobserved wall coverage.
                tangent = np.array([-normal[1], normal[0]])
                u0, u1 = u_min + x0 * cell_m, u_min + x1 * cell_m
                # Position in room XZ, represented by line offset and tangent interval.
                line_point = -offset * normal
                p0 = line_point + u0 * tangent
                p1 = line_point + u1 * tangent
                candidates.append({
                    "candidate_id": f"wall-{wall_index}-opening-{len(candidates)+1:02d}",
                    "wall_id": wall_index,
                    "status": "review_required",
                    "human_reviewed": False,
                    "width_m_estimate": round(float(width), 3),
                    "height_m_estimate": round(float(height), 3),
                    "bottom_offset_from_floor_m": round(float(bottom - floor_y), 3),
                    "top_offset_from_floor_m": round(float(top - floor_y), 3),
                    "wall_plane_inlier_count": int(plane["inlier_count"]),
                    "wall_tilt_deg": float(plane["tilt_deg"]),
                    "left_jamb_observation_ratio": round(left_support, 3),
                    "right_jamb_observation_ratio": round(right_support, 3),
                    "lintel_observation_ratio": round(header_support, 3),
                    "wall_surface_observation_ratio": round(observed_density, 3),
                    "endpoints_xz_m": [[round(float(v), 4) for v in p0],
                                       [round(float(v), 4) for v in p1]],
                    "warning": "An unobserved wall patch may be an occlusion or scan hole, not a doorway. Human inspection of source scan required.",
                })
            wall_reports.append({
                "wall_id": wall_index,
                "wall_plane_inlier_count": int(plane["inlier_count"]),
                "observed_surface_ratio": round(observed_density, 4),
                "raster_shape_yx": [int(v) for v in raster.shape],
                "largest_missing_components": sorted(
                    gap_diagnostics, key=lambda x: x["cell_count"], reverse=True
                )[:20],
                "status": "candidate_search_complete_review_required",
            })
            wall_index += 1

    output_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "schema": "panodrome.doorway_candidates/0.1",
        "dataset": report.get("dataset"),
        "geometry_source": "independent_measured_faro_point_cloud",
        "source_geometry_report_sha256": sha256_file(geometry_report_path),
        "source_aligned_faro_ply_sha256": sha256_file(point_cloud_path),
        "method": "wall-plane local occupancy raster; 5cm bins; measured returns only; no gap filling",
        "parameters": {"cell_m": cell_m, "wall_tolerance_m": wall_tolerance_m,
                       "candidate_width_range_m": [0.65, 1.8],
                       "candidate_height_range_m": [1.9, 2.8]},
        "wall_reports": wall_reports,
        "candidate_count": len(candidates),
        "candidates": candidates,
        "review_status": "review_required",
        "human_reviewed": False,
        "walkability_certified": False,
        "note": "This report proposes possible wall openings only. It does not distinguish a real doorway from occlusion without human review and independent visibility evidence.",
    }
    (output_dir / "redwood_doorway_candidates.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--point-cloud", type=Path, required=True)
    p.add_argument("--geometry-report", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--cell", type=float, default=0.05)
    p.add_argument("--wall-tolerance", type=float, default=0.045)
    a = p.parse_args()
    try:
        result = extract_candidates(a.point_cloud, a.geometry_report, a.output_dir,
                                     a.cell, a.wall_tolerance)
        print(json.dumps(result, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
