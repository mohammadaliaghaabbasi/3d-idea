#!/usr/bin/env python3
"""Compile human-reviewed, scan-bound doorway and vertical-clearance evidence.

This tool does not infer free space from missing points. It converts explicit
review annotations into the certification schemas only when they are bound to
the exact aligned FARO cloud and exact navigation grid.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from certify_metric_navigation import canonical_sha256

OPENING_SCHEMA = "panodrome.opening_validation/0.1"
CLEARANCE_SCHEMA = "panodrome.vertical_clearance/0.1"


def load_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def finite(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _review_header(annotation: dict, cloud_sha: str, reviewer: str) -> bool:
    return (
        annotation.get("review_status") == "verified"
        and annotation.get("reviewer") == reviewer
        and bool(reviewer.strip())
        and annotation.get("aligned_point_cloud_sha256") == cloud_sha
    )


def compile_evidence(
    geometry: dict,
    navigation: dict,
    opening_notes: dict,
    clearance_notes: dict,
    *,
    reviewer: str,
    min_agent_height_m: float = 1.85,
    min_door_width_m: float = 0.70,
    min_door_height_m: float = 1.95,
) -> tuple[dict, dict]:
    aligned = geometry.get("aligned_point_cloud")
    cloud_sha = aligned.get("sha256") if isinstance(aligned, dict) else None
    grid = navigation.get("grid") if isinstance(navigation.get("grid"), dict) else {}
    indices = grid.get("walkable_cell_indices")
    agent = navigation.get("agent") if isinstance(navigation.get("agent"), dict) else {}
    radius = agent.get("player_radius_m")
    if not isinstance(cloud_sha, str) or len(cloud_sha) != 64:
        raise ValueError("geometry report has no aligned point-cloud SHA-256")
    if navigation.get("schema") != "panodrome.metric_navigation_grid/0.1":
        raise ValueError("navigation report has an unsupported schema")
    if not isinstance(indices, list) or not indices or len(set(indices)) != len(indices):
        raise ValueError("navigation grid has no unique walkable cell index list")
    if not finite(radius) or radius <= 0:
        raise ValueError("navigation agent radius is missing or invalid")
    if not finite(min_agent_height_m) or min_agent_height_m < 1.85:
        raise ValueError("agent height policy must be at least 1.85 m")

    opening_header_ok = _review_header(opening_notes, cloud_sha, reviewer)
    opening_rows = opening_notes.get("openings")
    if not opening_header_ok or not isinstance(opening_rows, list) or not opening_rows:
        raise ValueError("doorway notes must be verified, reviewer-matched and bound to the aligned FARO cloud")

    openings = []
    for number, row in enumerate(opening_rows, 1):
        if not isinstance(row, dict):
            raise ValueError(f"opening {number}: expected object")
        width, height = row.get("clear_width_m"), row.get("clear_height_m")
        required = (
            finite(width) and width >= min_door_width_m
            and finite(height) and height >= min_door_height_m
            and row.get("left_jamb_observed") is True
            and row.get("right_jamb_observed") is True
            and row.get("lintel_observed") is True
            and row.get("floor_path_connected") is True
            and row.get("connects_to_walk_region") is True
            and isinstance(row.get("supporting_frame_ids"), list)
            and len(set(row["supporting_frame_ids"])) >= 2
            and row.get("reviewed_geometry") is True
        )
        if not required:
            raise ValueError(f"opening {number}: insufficient measured/reviewed jamb, lintel, floor-path or dimension evidence")
        openings.append({
            "id": str(row.get("id", f"opening-{number}")),
            "clear_width_m": float(width),
            "clear_height_m": float(height),
            "jambs_observed": True,
            "lintel_observed": True,
            "floor_path_connected": True,
            "connects_to_walk_region": True,
            "supporting_frame_ids": sorted(set(row["supporting_frame_ids"])),
        })

    clearance_header_ok = _review_header(clearance_notes, cloud_sha, reviewer)
    clearance_rows = clearance_notes.get("cells")
    if not clearance_header_ok or not isinstance(clearance_rows, list):
        raise ValueError("clearance notes must be verified, reviewer-matched and bound to the aligned FARO cloud")
    by_index = {}
    for row in clearance_rows:
        if not isinstance(row, dict) or not isinstance(row.get("cell_index"), int):
            raise ValueError("each clearance row must identify an integer cell_index")
        index = row["cell_index"]
        if index in by_index:
            raise ValueError(f"duplicate clearance evidence for cell {index}")
        by_index[index] = row

    unsafe = unknown = 0
    for index in indices:
        row = by_index.get(index)
        if row is None:
            unknown += 1
            continue
        h = row.get("verified_clear_height_m")
        frames = row.get("supporting_frame_ids")
        ray_count = row.get("independent_free_space_rays")
        good = (
            finite(h) and h >= min_agent_height_m
            and isinstance(frames, list) and len(set(frames)) >= 2
            and isinstance(ray_count, int) and ray_count >= 3
            and row.get("floor_endpoint_observed") is True
            and row.get("free_volume_reviewed") is True
            and row.get("occlusion_resolved") is True
        )
        if not good:
            if finite(h) and h < min_agent_height_m:
                unsafe += 1
            else:
                unknown += 1

    total = len(indices)
    coverage = (total - unknown) / total
    if unknown or unsafe:
        clearance_status = "diagnostic_only"
    else:
        clearance_status = "verified"

    openings_report = {
        "schema": OPENING_SCHEMA,
        "source": "independent_measured_point_cloud",
        "aligned_point_cloud_sha256": cloud_sha,
        "review_status": "verified",
        "reviewer": reviewer,
        "openings": openings,
    }
    clearance_report = {
        "schema": CLEARANCE_SCHEMA,
        "source": "independent_measured_point_cloud",
        "aligned_point_cloud_sha256": cloud_sha,
        "status": clearance_status,
        "reviewer": reviewer,
        "agent": {"height_m": float(min_agent_height_m), "player_radius_m": float(radius)},
        "navigation_grid_sha256": canonical_sha256(grid),
        "tested_walkable_cell_count": total - unknown,
        "expected_walkable_cell_count": total,
        "unsafe_cell_count": unsafe,
        "unknown_cell_count": unknown,
        "coverage_ratio": round(coverage, 6),
        "policy": "A missing cell, unresolved occlusion, absent ray evidence or unreviewed free volume is unknown, never free space.",
    }
    return openings_report, clearance_report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--navigation", type=Path, required=True)
    parser.add_argument("--opening-notes", type=Path, required=True)
    parser.add_argument("--clearance-notes", type=Path, required=True)
    parser.add_argument("--reviewer", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--agent-height", type=float, default=1.90)
    args = parser.parse_args()
    try:
        openings, clearance = compile_evidence(
            load_json(args.geometry), load_json(args.navigation),
            load_json(args.opening_notes), load_json(args.clearance_notes),
            reviewer=args.reviewer, min_agent_height_m=args.agent_height,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "opening_validation.json").write_text(
        json.dumps(openings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (args.output_dir / "vertical_clearance.json").write_text(
        json.dumps(clearance, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"opening_count": len(openings["openings"]),
                      "clearance_status": clearance["status"],
                      "tested_cells": clearance["tested_walkable_cell_count"],
                      "expected_cells": clearance["expected_walkable_cell_count"],
                      "unknown_cells": clearance["unknown_cell_count"],
                      "unsafe_cells": clearance["unsafe_cell_count"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
