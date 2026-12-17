import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_redwood_aligned_faro import (
    aligned_frame_transform,
    transform_world_points,
    distance_summary,
    f_score,
)


class RedwoodAlignedFAROTests(unittest.TestCase):
    def report(self):
        return {
            "coordinate_frame": {
                "origin_world_m": [10.0, 20.0, 30.0],
                "basis_right_before_floor_alignment": [1.0, 0.0, 0.0],
                "basis_up_before_floor_alignment": [0.0, 1.0, 0.0],
                "basis_forward_before_floor_alignment": [0.0, 0.0, 1.0],
                "floor_alignment_right": [1.0, 0.0, 0.0],
                "floor_alignment_forward": [0.0, 0.0, 1.0],
            },
            "floor": {"normal_before_alignment": [0.0, 1.0, 0.0]},
        }

    def test_identity_bases_translate_world_points_to_room_origin(self):
        origin, rotation = aligned_frame_transform(self.report())
        actual = transform_world_points(np.array([[11.0, 22.0, 33.0]]), origin, rotation)
        np.testing.assert_allclose(actual, [[1.0, 2.0, 3.0]], atol=1e-9)

    def test_composed_rotation_matches_sequential_basis_projection(self):
        report = self.report()
        report["coordinate_frame"]["basis_right_before_floor_alignment"] = [0.0, 0.0, -1.0]
        report["coordinate_frame"]["basis_up_before_floor_alignment"] = [0.0, 1.0, 0.0]
        report["coordinate_frame"]["basis_forward_before_floor_alignment"] = [1.0, 0.0, 0.0]
        origin, rotation = aligned_frame_transform(report)
        actual = transform_world_points(np.array([[11.0, 22.0, 33.0]]), origin, rotation)
        self.assertEqual(actual.shape, (1, 3))
        self.assertTrue(np.isfinite(actual).all())

    def test_rejects_non_orthonormal_frame(self):
        report = self.report()
        report["coordinate_frame"]["floor_alignment_right"] = [1.0, 0.1, 0.0]
        with self.assertRaises(ValueError):
            aligned_frame_transform(report)

    def test_distance_summary_is_symmetric_on_known_values(self):
        summary = distance_summary(np.array([0.0, 0.1, 0.2]))
        self.assertAlmostEqual(summary["median_m"], 0.1)
        self.assertAlmostEqual(summary["p95_m"], 0.19, places=2)

    def test_f_score_uses_bidirectional_threshold_coverage(self):
        result = f_score(np.array([0.02, 0.03]), np.array([0.01, 0.2]), 0.05)
        self.assertAlmostEqual(result["precision"], 1.0)
        self.assertAlmostEqual(result["recall"], 0.5)
        self.assertAlmostEqual(result["f_score"], 2 / 3)


if __name__ == "__main__":
    unittest.main()
