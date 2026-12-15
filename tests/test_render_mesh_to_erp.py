import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from render_mesh_to_erp import erp_ray_directions


class MeshERPTests(unittest.TestCase):
    def test_erp_rays_are_unit_vectors_and_cover_vertical_extent(self):
        rays = erp_ray_directions(64, 32)
        self.assertEqual(rays.shape, (32, 64, 3))
        lengths = np.linalg.norm(rays, axis=2)
        np.testing.assert_allclose(lengths, 1.0, atol=1e-6)
        self.assertGreater(float(rays[0, :, 1].mean()), 0.9)
        self.assertLess(float(rays[-1, :, 1].mean()), -0.9)

    def test_erp_center_rays_face_forward_and_wrap_horizontally(self):
        rays = erp_ray_directions(64, 32)
        self.assertGreater(float(rays[16, 32, 2]), 0.99)
        np.testing.assert_allclose(rays[16, 0], rays[16, -1], atol=0.1)


if __name__ == "__main__":
    unittest.main()
