import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from align_erp_gravity import (
    align_points_to_floor,
    estimate_floor_plane,
    points_to_erp,
)


class AlignERPGravityTests(unittest.TestCase):
    def test_ransac_recovers_tilted_floor_plane(self):
        rng = np.random.default_rng(17)
        angle = np.deg2rad(25.0)
        normal = np.asarray([-np.sin(angle), np.cos(angle), 0.0])
        tangent_a = np.asarray([0.0, 0.0, 1.0])
        tangent_b = np.cross(normal, tangent_a)
        center = -1.2 * normal
        a = rng.uniform(-2.0, 2.0, 6000)
        b = rng.uniform(-1.5, 1.5, 6000)
        floor = center + a[:, None] * tangent_a + b[:, None] * tangent_b
        table_center = -0.28 * normal
        ta = rng.uniform(-1.0, 1.0, 9000)
        tb = rng.uniform(-0.8, 0.8, 9000)
        table = table_center + ta[:, None] * tangent_a + tb[:, None] * tangent_b

        angled_normal = np.asarray([-np.sin(np.deg2rad(45.0)), np.cos(np.deg2rad(45.0)), 0.0])
        angled_a = np.asarray([0.0, 0.0, 1.0])
        angled_b = np.cross(angled_normal, angled_a)
        angled_center = -0.714 * angled_normal
        aa = rng.uniform(-1.0, 1.0, 8000)
        ab = rng.uniform(-0.8, 0.8, 8000)
        angled_table = angled_center + aa[:, None] * angled_a + ab[:, None] * angled_b

        outliers = rng.uniform(-3.0, 3.0, (3000, 3))
        points = np.vstack([floor, table, angled_table, outliers])

        plane = estimate_floor_plane(
            points, threshold_m=0.015, iterations=600,
            max_tilt_deg=35.0, min_origin_height_m=1.0,
            sample_size=12000, seed=19,
        )
        alignment = float(np.dot(plane["normal"], normal))
        self.assertGreater(alignment, 0.995)
        self.assertAlmostEqual(plane["offset"], 1.2, delta=0.02)
        self.assertLess(plane["rms_m"], 0.015)
        self.assertGreater(plane["inlier_count"], 5000)

    def test_alignment_makes_floor_normal_the_positive_y_axis(self):
        normal = np.asarray([-0.3, 0.9, 0.3], dtype=np.float64)
        normal /= np.linalg.norm(normal)
        tangent_a = np.cross(normal, np.asarray([0.0, 0.0, 1.0]))
        tangent_a /= np.linalg.norm(tangent_a)
        tangent_b = np.cross(normal, tangent_a)
        points = np.asarray([
            -1.1 * normal,
            -1.1 * normal + 0.2 * tangent_a,
            -1.1 * normal + 0.2 * tangent_b,
        ])
        aligned, _, right, forward = align_points_to_floor(
            points, np.zeros((3, 3), dtype=np.uint8), normal
        )
        np.testing.assert_allclose(np.cross(right, normal), forward, atol=1e-7)
        self.assertLess(float(np.ptp(aligned[:, 1])), 1e-6)

    def test_reprojects_points_to_erp_without_filling_unobserved_pixels(self):
        points = np.asarray([[0.0, 0.0, 2.0], [0.0, 1.0, 2.0]])
        colors = np.asarray([[255, 0, 0], [0, 255, 0]], dtype=np.uint8)
        depth, rgb = points_to_erp(points, colors, 64, 32)
        self.assertEqual(depth.shape, (32, 64))
        self.assertEqual(rgb.shape, (32, 64, 3))
        self.assertEqual(int(np.isfinite(depth).sum()), 2)
        self.assertTrue(np.isnan(depth).any())


if __name__ == "__main__":
    unittest.main()
