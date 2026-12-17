#!/usr/bin/env python3
"""Fail-closed promotion gate for measured Panodrome navigation candidates.

The FARO extractor and grid builder deliberately produce diagnostics. This
module is the only step allowed to promote one of those grids to
walkability_certified=true, and only when independent opening, clearance and
browser-collision evidence is supplied and matches the exact grid.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


POLICY = "panodrome.metric_navigation_certification/0.1"
GRID_SCHEMA = "panodrome.metric_navigation_grid/0.1"


def canonical_sha256(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _is_sha256(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    try:
        int(value, 16)
        return True
    except ValueError:
        return False


def _finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _check(checks: dict, name: str, passed: bool, detail: str) -> None:
    checks[name] = {"passed": bool(passed), "detail": detail}


def evaluate_certification(
    geometry: dict,
    navigation: dict,
    openings: dict,
    clearance: dict,
    browser: dict,
    *,
    max_unknown_ratio: float = 0.10,
    min_surface_coverage: float = 0.90,
    max_resolution_spread: float = 0.25,
    min_clearance_coverage: float = 0.95,
) -> dict:
    """Evaluate independent evidence; never infer missing evidence as success."""
    geometry = geometry if isinstance(geometry, dict) else {}
    navigation = navigation if isinstance(navigation, dict) else {}
    openings = openings if isinstance(openings, dict) else {}
    clearance = clearance if isinstance(clearance, dict) else {}
    browser = browser if isinstance(browser, dict) else {}
    checks: dict[str, dict] = {}
    nav_agent = navigation.get("agent") if isinstance(navigation.get("agent"), dict) else {}
    grid = navigation.get("grid") if isinstance(navigation.get("grid"), dict) else None
    indices = grid.get("walkable_cell_indices") if isinstance(grid, dict) else None
    width = grid.get("width_cells") if isinstance(grid, dict) else None
    height = grid.get("height_cells") if isinstance(grid, dict) else None
    grid_valid = (
        navigation.get("schema") == GRID_SCHEMA
        and isinstance(grid, dict)
        and isinstance(grid.get("origin_xz_m"), list)
        and len(grid["origin_xz_m"]) == 2
        and all(_finite_number(v) for v in grid["origin_xz_m"])
        and _finite_number(grid.get("cell_size_m"))
        and grid["cell_size_m"] > 0
        and isinstance(width, int) and not isinstance(width, bool) and width > 0
        and isinstance(height, int) and not isinstance(height, bool) and height > 0
        and isinstance(indices, list) and len(indices) > 0
        and all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < width * height for i in indices)
        and len(set(indices)) == len(indices)
    )
    _check(checks, "navigation_grid_structure", grid_valid,
           "Grid schema, dimensions, finite metric origin, unique in-range walkable indices.")

    grid_hash = canonical_sha256(grid) if isinstance(grid, dict) else None

    # Independent measured geometry gates.
    floor = geometry.get("floor") if isinstance(geometry.get("floor"), dict) else {}
    ceiling = geometry.get("ceiling") if isinstance(geometry.get("ceiling"), dict) else {}
    walls = geometry.get("walls") if isinstance(geometry.get("walls"), dict) else {}
    envelope = walls.get("wall_envelope") if isinstance(walls.get("wall_envelope"), dict) else {}
    hashes = geometry.get("source_hashes") if isinstance(geometry.get("source_hashes"), dict) else {}
    source_ok = (
        geometry.get("geometry_source") == "independent_measured_faro_point_cloud"
        and isinstance(hashes, dict)
        and all(_is_sha256(hashes.get(k)) for k in (
            "faro_ply_sha256", "transform_sha256", "trajectory_sha256"
        ))
    )
    _check(checks, "independent_metric_provenance", source_ok,
           "Requires FARO point-cloud, transform and camera-trajectory SHA-256 provenance.")

    floor_rms = floor.get("rms_m")
    _check(checks, "floor_plane_accuracy",
           _finite_number(floor_rms) and floor_rms <= 0.02,
           f"Floor-plane RMS must be <= 0.020 m; observed {floor_rms!r}.")

    ceiling_h = ceiling.get("height_above_floor_m")
    _check(checks, "ceiling_height",
           _finite_number(ceiling_h) and 2.2 <= ceiling_h <= 6.0,
           f"Measured ceiling height must be within 2.2–6.0 m; observed {ceiling_h!r}.")

    wall_count = walls.get("structural_boundary_plane_count")
    wall_tilt = walls.get("structural_tilt_max_deg")
    _check(checks, "structural_wall_planes",
           isinstance(wall_count, int) and wall_count >= 4
           and _finite_number(wall_tilt) and wall_tilt <= 1.5
           and envelope.get("valid") is True,
           f"Requires >=4 full-height boundary planes, max tilt <=1.5°, closed wall envelope; count={wall_count!r}, tilt={wall_tilt!r}.")

    area_delta = walls.get("floor_support_vs_wall_envelope_area_delta_pct")
    _check(checks, "floor_wall_area_agreement",
           _finite_number(area_delta) and area_delta <= 5.0,
           f"Floor-support hull and wall-envelope area delta must be <=5%; observed {area_delta!r}%.")

    # Conservative measured-surface support and resolution stability.
    evidence = navigation.get("evidence") if isinstance(navigation.get("evidence"), dict) else {}
    room_cells = evidence.get("room_polygon_cells")
    unknown_cells = evidence.get("unknown_room_cells")
    surface_coverage = evidence.get("measured_surface_coverage_ratio")
    unknown_ratio = (
        unknown_cells / room_cells
        if isinstance(unknown_cells, int) and isinstance(room_cells, int) and room_cells > 0
        else None
    )
    _check(checks, "measured_surface_coverage",
           _finite_number(surface_coverage) and surface_coverage >= min_surface_coverage
           and _finite_number(unknown_ratio) and unknown_ratio <= max_unknown_ratio,
           f"Measured floor-or-obstacle evidence >= {min_surface_coverage:.0%}; unknown room cells <= {max_unknown_ratio:.0%}; coverage={surface_coverage!r}, unknown={unknown_ratio!r}.")

    candidate = navigation.get("navmesh_candidate") if isinstance(navigation.get("navmesh_candidate"), dict) else {}
    sweep = navigation.get("resolution_sweep") if isinstance(navigation.get("resolution_sweep"), dict) else {}
    spread = sweep.get("relative_area_spread")
    _check(checks, "navmesh_and_resolution_stability",
           candidate.get("candidate_valid") is True
           and isinstance(candidate.get("triangles"), list)
           and len(candidate["triangles"]) > 0
           and candidate.get("triangle_count") == len(candidate["triangles"])
           and sweep.get("stable") is True
           and _finite_number(spread) and spread <= max_resolution_spread,
           f"Non-empty triangulated candidate and stable resolution sweep <= {max_resolution_spread:.0%}; spread={spread!r}.")

    # Door openings are a separate semantic/physical proof, not a hole guessed
    # from missing points. Every declared opening must have measured jamb/lintel
    # evidence and a continuous floor path into the candidate walk region.
    opening_list = openings.get("openings") if isinstance(openings, dict) else None
    opening_schema_ok = (
        openings.get("schema") == "panodrome.opening_validation/0.1"
        and openings.get("source") == "independent_measured_point_cloud"
        and openings.get("review_status") == "verified"
        and isinstance(opening_list, list) and len(opening_list) >= 1
    )
    each_opening_ok = bool(opening_schema_ok) and all(
        isinstance(item, dict)
        and _finite_number(item.get("clear_width_m")) and item["clear_width_m"] >= 0.70
        and _finite_number(item.get("clear_height_m")) and item["clear_height_m"] >= 1.95
        and item.get("jambs_observed") is True
        and item.get("lintel_observed") is True
        and item.get("floor_path_connected") is True
        and item.get("connects_to_walk_region") is True
        for item in (opening_list or [])
    )
    _check(checks, "doorway_topology",
           opening_schema_ok and each_opening_ok,
           "Requires >=1 independently measured, reviewed doorway with two jambs, lintel, >=0.70 m clear width, >=1.95 m height and connected floor path.")

    # Vertical clearance evidence must cover every exported walkable cell for
    # the actual capsule height; absence of points is not treated as free space.
    agent = clearance.get("agent") if isinstance(clearance.get("agent"), dict) else {}
    clearance_ok = (
        clearance.get("schema") == "panodrome.vertical_clearance/0.1"
        and clearance.get("status") == "verified"
        and clearance.get("source") == "independent_measured_point_cloud"
        and _finite_number(agent.get("height_m")) and agent["height_m"] >= 1.85
        and _finite_number(agent.get("player_radius_m"))
        and _finite_number(nav_agent.get("player_radius_m"))
        and agent["player_radius_m"] >= nav_agent["player_radius_m"]
        and isinstance(clearance.get("tested_walkable_cell_count"), int)
        and grid_valid and clearance["tested_walkable_cell_count"] == len(indices)
        and clearance.get("unsafe_cell_count") == 0
        and clearance.get("unknown_cell_count") == 0
        and _finite_number(clearance.get("coverage_ratio"))
        and clearance["coverage_ratio"] >= min_clearance_coverage
    )
    _check(checks, "vertical_capsule_clearance",
           clearance_ok,
           f"Requires verified >=1.85 m standing clearance across all {len(indices) if grid_valid else 0} walkable cells; no unsafe/unknown cells and >= {min_clearance_coverage:.0%} coverage.")

    # Browser evidence is bound to the exact grid hash, not merely a similar room.
    browser_ok = (
        browser.get("schema") == "panodrome.collision_regression/0.1"
        and browser.get("status") == "passed"
        and browser.get("navigation_grid_sha256") == grid_hash
        and grid_valid
        and browser.get("tested_walkable_cell_count") == len(indices)
        and _finite_number(browser.get("player_radius_m"))
        and _finite_number((navigation.get("agent") or {}).get("player_radius_m"))
        and browser["player_radius_m"] >= navigation["agent"]["player_radius_m"]
        and browser.get("wall_crossings") == 0
        and browser.get("obstacle_penetrations") == 0
        and browser.get("unknown_cell_entries") == 0
        and browser.get("capsule_out_of_bounds") == 0
    )
    _check(checks, "browser_collision_regression",
           browser_ok,
           "Browser regression must test every exported walkable cell against this exact grid hash with zero wall crossings, obstacle penetrations, unknown-cell entries or out-of-bounds capsule positions.")

    failed = [name for name, result in checks.items() if not result["passed"]]
    certified = not failed
    return {
        "policy": POLICY,
        "walkability_certified": certified,
        "status": "certified" if certified else "diagnostic_only",
        "navigation_grid_sha256": grid_hash,
        "checks": checks,
        "failed_checks": failed,
        "evidence_summary": {
            "opening_count": len(opening_list) if isinstance(opening_list, list) else 0,
            "walkable_cell_count": len(indices) if grid_valid else 0,
            "measured_surface_coverage_ratio": surface_coverage,
            "unknown_room_cell_ratio": unknown_ratio,
            "resolution_area_spread": spread,
        },
        "policy_note": (
            "Certification requires independent measured geometry, verified openings, "
            "full-height clearance evidence and a browser collision run bound to this exact grid. "
            "Missing evidence is a failure, never an assumed free space."
        ),
    }


def certify_files(geometry_path: Path, navigation_path: Path, openings_path: Path,
                  clearance_path: Path, browser_path: Path, output_path: Path) -> dict:
    inputs = [geometry_path, navigation_path, openings_path, clearance_path, browser_path]
    loaded = [json.loads(path.read_text(encoding="utf-8")) for path in inputs]
    geometry, navigation, openings, clearance, browser = loaded
    result = evaluate_certification(geometry, navigation, openings, clearance, browser)
    promoted = dict(navigation)
    promoted["certification"] = result
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(promoted, indent=2, ensure_ascii=False) + "\n",
                           encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry", type=Path, required=True)
    parser.add_argument("--navigation", type=Path, required=True)
    parser.add_argument("--openings", type=Path, required=True)
    parser.add_argument("--clearance", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-certified", action="store_true",
                        help="Return exit code 2 when evidence is incomplete or fails.")
    args = parser.parse_args()
    try:
        result = certify_files(args.geometry, args.navigation, args.openings,
                               args.clearance, args.browser, args.output)
    except (OSError, json.JSONDecodeError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 2 if args.require_certified and not result["walkability_certified"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
