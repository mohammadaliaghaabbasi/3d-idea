import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from extract_redwood_doorway_candidates import _components, _wall_raster


class DoorwayCandidatePrimitiveTests(unittest.TestCase):
    def test_components_are_separate_and_eight_connected(self):
        mask = np.zeros((8, 12), dtype=bool)
        mask[1:4, 1:4] = True
        mask[4:7, 4:7] = True  # diagonal touch -> same component
        mask[1:3, 9:11] = True
        components = _components(mask)
        self.assertEqual(len(components), 2)
        self.assertEqual(sorted(len(x) for x in components), [4, 18])

    def test_wall_raster_uses_only_points_near_wall_plane(self):
        points = np.array([
            [0.0, 0.0, 0.0], [0.0, 1.0, 0.0],
            [0.01, 0.5, 0.1], [1.0, 0.5, 0.0],
        ])
        raster, _, _ = _wall_raster(
            points, np.array([1.0, 0.0]), 0.0,
            floor_y=0.0, ceiling_y=1.0, cell=0.1, tolerance=0.02, min_points=1
        )
        self.assertGreater(raster.sum(), 0)
        self.assertLess(raster.sum(), 20)


    def test_reads_binary_xyz_double_ply(self):
        import tempfile
        from extract_redwood_doorway_candidates import read_xyz_ply
        header = (
            "ply\nformat binary_little_endian 1.0\nelement vertex 2\n"
            "property double x\nproperty double y\nproperty double z\nend_header\n"
        ).encode("ascii")
        payload = np.array([(1.0, 2.0, 3.0), (-1.0, 0.5, 4.0)],
                           dtype=[("x", "<f8"), ("y", "<f8"), ("z", "<f8")])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "points.ply"
            path.write_bytes(header + payload.tobytes())
            np.testing.assert_allclose(read_xyz_ply(path), [[1, 2, 3], [-1, 0.5, 4]])

    def test_rejects_ascii_ply(self):
        import tempfile
        from extract_redwood_doorway_candidates import read_xyz_ply
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "points.ply"
            path.write_text("ply\nformat ascii 1.0\nelement vertex 0\nend_header\n")
            with self.assertRaises(ValueError):
                read_xyz_ply(path)


if __name__ == "__main__":
    unittest.main()
