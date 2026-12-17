import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from certify_metric_navigation import canonical_sha256, evaluate_certification


def fixture():
    grid = {
        "origin_xz_m": [0.0, 0.0], "cell_size_m": 0.1,
        "width_cells": 2, "height_cells": 2,
        "walkable_cell_indices": [0, 1, 2, 3],
    }
    navigation = {
        "schema": "panodrome.metric_navigation_grid/0.1",
        "grid": grid,
        "agent": {"player_radius_m": 0.30},
        "evidence": {
            "room_polygon_cells": 100, "unknown_room_cells": 2,
            "measured_surface_coverage_ratio": 0.98,
        },
        "navmesh_candidate": {
            "candidate_valid": True, "triangles": [[0, 1, 2]],
            "triangle_count": 1,
        },
        "resolution_sweep": {"stable": True, "relative_area_spread": 0.08},
        "collision_prisms": [],
    }
    geometry = {
        "geometry_source": "independent_measured_faro_point_cloud",
        "source_hashes": {
            "faro_ply_sha256": "a" * 64,
            "transform_sha256": "b" * 64,
            "trajectory_sha256": "c" * 64,
        },
        "floor": {"rms_m": 0.012},
        "ceiling": {"height_above_floor_m": 2.8},
        "walls": {
            "structural_boundary_plane_count": 4,
            "structural_tilt_max_deg": 0.5,
            "wall_envelope": {"valid": True},
            "floor_support_vs_wall_envelope_area_delta_pct": 0.2,
        },
    }
    openings = {
        "schema": "panodrome.opening_validation/0.1",
        "source": "independent_measured_point_cloud",
        "review_status": "verified",
        "openings": [{
            "clear_width_m": 0.82, "clear_height_m": 2.05,
            "jambs_observed": True, "lintel_observed": True,
            "floor_path_connected": True, "connects_to_walk_region": True,
        }],
    }
    clearance = {
        "schema": "panodrome.vertical_clearance/0.1",
        "status": "verified",
        "source": "independent_measured_point_cloud",
        "agent": {"height_m": 1.90, "player_radius_m": 0.30},
        "tested_walkable_cell_count": 4,
        "unsafe_cell_count": 0, "unknown_cell_count": 0,
        "coverage_ratio": 1.0,
    }
    browser = {
        "schema": "panodrome.collision_regression/0.1",
        "status": "passed",
        "navigation_grid_sha256": canonical_sha256(grid),
        "tested_walkable_cell_count": 4,
        "player_radius_m": 0.30,
        "wall_crossings": 0, "obstacle_penetrations": 0,
        "unknown_cell_entries": 0, "capsule_out_of_bounds": 0,
    }
    return geometry, navigation, openings, clearance, browser


class MetricNavigationCertificationTests(unittest.TestCase):
    def evaluate(self, data):
        return evaluate_certification(*data)

    def test_complete_independent_evidence_certifies_exact_grid(self):
        result = self.evaluate(fixture())
        self.assertTrue(result["walkability_certified"], result["failed_checks"])
        self.assertEqual(result["status"], "certified")
        self.assertEqual(result["failed_checks"], [])

    def test_missing_doorway_evidence_fails_closed(self):
        data = list(fixture())
        data[2] = {"schema": "panodrome.opening_validation/0.1",
                   "source": "independent_measured_point_cloud",
                   "review_status": "verified", "openings": []}
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("doorway_topology", result["failed_checks"])

    def test_missing_vertical_clearance_fails_closed(self):
        data = list(fixture())
        data[3]["unknown_cell_count"] = 1
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("vertical_capsule_clearance", result["failed_checks"])

    def test_clearance_must_cover_the_runtime_capsule_radius(self):
        data = list(fixture())
        data[3]["agent"]["player_radius_m"] = 0.20
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("vertical_capsule_clearance", result["failed_checks"])

    def test_browser_report_must_match_runtime_capsule_radius(self):
        data = list(fixture())
        data[4]["player_radius_m"] = 0.20
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("browser_collision_regression", result["failed_checks"])

    def test_browser_report_must_match_exact_grid_hash(self):
        data = list(fixture())
        data[4]["navigation_grid_sha256"] = "0" * 64
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("browser_collision_regression", result["failed_checks"])

    def test_browser_collision_must_have_zero_penetrations(self):
        data = list(fixture())
        data[4]["obstacle_penetrations"] = 1
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("browser_collision_regression", result["failed_checks"])

    def test_unknown_room_cells_above_limit_fail(self):
        data = list(fixture())
        data[1]["evidence"]["unknown_room_cells"] = 15
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("measured_surface_coverage", result["failed_checks"])

    def test_non_measured_depth_provenance_fails(self):
        data = list(fixture())
        data[0]["geometry_source"] = "estimated_depth_map"
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("independent_metric_provenance", result["failed_checks"])

    def test_duplicate_or_out_of_range_grid_indices_fail(self):
        data = list(fixture())
        data[1]["grid"]["walkable_cell_indices"] = [0, 1, 2, 4]
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("navigation_grid_structure", result["failed_checks"])

    def test_malformed_evidence_objects_fail_closed_without_exception(self):
        result = self.evaluate([[], [], [], [], []])
        self.assertFalse(result["walkability_certified"])
        self.assertIn("navigation_grid_structure", result["failed_checks"])
        self.assertIn("doorway_topology", result["failed_checks"])

    def test_invalid_wall_envelope_fails(self):
        data = list(fixture())
        data[0]["walls"]["wall_envelope"]["valid"] = False
        result = self.evaluate(data)
        self.assertFalse(result["walkability_certified"])
        self.assertIn("structural_wall_planes", result["failed_checks"])


if __name__ == "__main__":
    unittest.main()
