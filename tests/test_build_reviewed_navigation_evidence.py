import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_reviewed_navigation_evidence import compile_evidence
from certify_metric_navigation import canonical_sha256


def fixture():
    geometry = {"aligned_point_cloud": {"sha256": "a" * 64}}
    grid = {"origin_xz_m": [0.0, 0.0], "cell_size_m": 0.1,
            "width_cells": 2, "height_cells": 2,
            "walkable_cell_indices": [0, 1, 2, 3]}
    navigation = {"schema": "panodrome.metric_navigation_grid/0.1",
                  "grid": grid, "agent": {"player_radius_m": 0.3}}
    opening = {
        "review_status": "verified", "reviewer": "reviewer-1",
        "aligned_point_cloud_sha256": "a" * 64,
        "openings": [{
            "id": "door-1", "clear_width_m": 0.82, "clear_height_m": 2.05,
            "left_jamb_observed": True, "right_jamb_observed": True,
            "lintel_observed": True, "floor_path_connected": True,
            "connects_to_walk_region": True, "reviewed_geometry": True,
            "supporting_frame_ids": ["frame-01", "frame-02"],
        }],
    }
    clearance = {
        "review_status": "verified", "reviewer": "reviewer-1",
        "aligned_point_cloud_sha256": "a" * 64,
        "cells": [{
            "cell_index": i, "verified_clear_height_m": 1.95,
            "supporting_frame_ids": ["frame-01", "frame-02"],
            "independent_free_space_rays": 3,
            "floor_endpoint_observed": True, "free_volume_reviewed": True,
            "occlusion_resolved": True,
        } for i in range(4)],
    }
    return geometry, navigation, opening, clearance


class ReviewedNavigationEvidenceTests(unittest.TestCase):
    def run_compile(self, data):
        return compile_evidence(*data, reviewer="reviewer-1")

    def test_compiles_verified_doorway_and_full_clearance(self):
        opening, clearance = self.run_compile(fixture())
        self.assertEqual(opening["schema"], "panodrome.opening_validation/0.1")
        self.assertEqual(len(opening["openings"]), 1)
        self.assertEqual(clearance["status"], "verified")
        self.assertEqual(clearance["tested_walkable_cell_count"], 4)
        self.assertEqual(clearance["unknown_cell_count"], 0)
        self.assertEqual(clearance["navigation_grid_sha256"],
                         canonical_sha256(fixture()[1]["grid"]))

    def test_missing_cell_remains_unknown_not_free(self):
        data = list(fixture())
        data[3]["cells"].pop()
        _, clearance = self.run_compile(data)
        self.assertEqual(clearance["status"], "diagnostic_only")
        self.assertEqual(clearance["unknown_cell_count"], 1)
        self.assertEqual(clearance["coverage_ratio"], 0.75)

    def test_unresolved_occlusion_is_unknown(self):
        data = list(fixture())
        data[3]["cells"][0]["occlusion_resolved"] = False
        _, clearance = self.run_compile(data)
        self.assertEqual(clearance["unknown_cell_count"], 1)
        self.assertEqual(clearance["status"], "diagnostic_only")

    def test_low_clearance_is_unsafe(self):
        data = list(fixture())
        data[3]["cells"][0]["verified_clear_height_m"] = 1.7
        _, clearance = self.run_compile(data)
        self.assertEqual(clearance["unsafe_cell_count"], 1)
        self.assertEqual(clearance["status"], "diagnostic_only")

    def test_door_without_both_jambs_is_rejected(self):
        data = list(fixture())
        data[2]["openings"][0]["right_jamb_observed"] = False
        with self.assertRaisesRegex(ValueError, "opening 1"):
            self.run_compile(data)

    def test_annotations_must_match_exact_aligned_cloud(self):
        data = list(fixture())
        data[2]["aligned_point_cloud_sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "bound to the aligned FARO cloud"):
            self.run_compile(data)

    def test_each_cell_requires_independent_rays_and_two_frames(self):
        data = list(fixture())
        data[3]["cells"][1]["independent_free_space_rays"] = 1
        _, clearance = self.run_compile(data)
        self.assertEqual(clearance["unknown_cell_count"], 1)

    def test_duplicate_cell_evidence_is_rejected(self):
        data = list(fixture())
        data[3]["cells"].append(dict(data[3]["cells"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate clearance evidence"):
            self.run_compile(data)


if __name__ == "__main__":
    unittest.main()
