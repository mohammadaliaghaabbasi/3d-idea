import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from extract_metric_room_geometry import hull_xz, polygon_area, wall_envelope_from_planes


class MetricRoomGeometryTests(unittest.TestCase):
    def test_convex_hull_is_counter_clockwise_and_area_is_metric(self):
        points = np.array([
            [0, 0], [4, 0], [4, 3], [0, 3],
            [2, 1], [1, 1], [np.nan, 2],
        ], dtype=float)
        hull = hull_xz(points)
        self.assertEqual(len(hull), 4)
        self.assertAlmostEqual(polygon_area(hull), 12.0, places=6)
        signed_twice_area = np.sum(
            hull[:, 0] * np.roll(hull[:, 1], -1)
            - hull[:, 1] * np.roll(hull[:, 0], -1)
        )
        self.assertGreater(signed_twice_area, 0)


    def test_dominant_wall_planes_reconstruct_closed_metric_envelope(self):
        def wall(nx, nz, offset, count=10000, tilt=0.2):
            return {
                "kind": "wall_candidate",
                "normal": [nx, 0.0, nz],
                "offset_m": offset,
                "inlier_count": count,
                "extent_xyz_m": [4.5, 3.9, 1.5],
                "wall_tilt_from_vertical_deg": tilt,
            }

        planes = [
            wall(0.945, 0.326, 2.204),
            wall(-0.946, -0.324, 2.369),
            wall(-0.325, 0.946, 3.598),
            wall(0.325, -0.946, 1.885),
            wall(0.0, 1.0, 0.4, count=1800, tilt=1.0),
        ]
        envelope = wall_envelope_from_planes(planes)
        self.assertTrue(envelope["valid"], envelope["reason"])
        self.assertEqual(envelope["direction_family_count"], 2)
        self.assertEqual(len(envelope["polygon_xz_m"]), 4)
        self.assertAlmostEqual(envelope["area_m2"], 25.06, delta=0.15)

    def test_wall_envelope_refuses_missing_boundary_plane(self):
        planes = [{
            "kind": "wall_candidate",
            "normal": [1.0, 0.0, 0.0],
            "offset_m": 2.0,
            "inlier_count": 12000,
            "extent_xyz_m": [0.1, 3.0, 5.0],
            "wall_tilt_from_vertical_deg": 0.0,
        }]
        envelope = wall_envelope_from_planes(planes)
        self.assertFalse(envelope["valid"])
        self.assertEqual(envelope["polygon_xz_m"], [])

    def test_degenerate_floor_support_is_rejected(self):
        with self.assertRaises(ValueError):
            hull_xz(np.array([[0, 0], [1, 1], [2, 2]], dtype=float))

    def test_nonfinite_and_duplicate_points_do_not_change_hull(self):
        base = np.array([[0, 0], [3, 0], [3, 2], [0, 2]], dtype=float)
        extra = np.vstack([base, base[0], [[1, 1], [np.inf, 0]]])
        self.assertAlmostEqual(polygon_area(hull_xz(extra)), 6.0, places=6)


if __name__ == "__main__":
    unittest.main()
