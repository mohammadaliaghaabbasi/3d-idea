import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from align_erp_gravity import estimate_floor_from_reconstruction_ply


class RedwoodPLYFloorTests(unittest.TestCase):
    def test_uses_reconstruction_mesh_and_camera_trajectory_to_find_floor(self):
        rng = np.random.default_rng(29)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ply = root / "bedroom.ply"
            trajectory = root / "bedroom.log"
            floor_x = rng.uniform(-2.0, 2.0, 4000)
            floor_z = rng.uniform(-1.5, 1.5, 4000)
            floor = np.column_stack([floor_x, np.full(4000, 1.2), floor_z])
            table_x = rng.uniform(-1.0, 1.0, 6000)
            table_z = rng.uniform(-0.8, 0.8, 6000)
            table = np.column_stack([table_x, np.full(6000, 0.28), table_z])
            outliers = rng.uniform(-2.0, 2.0, (1000, 3))
            points = np.vstack([floor, table, outliers])

            with ply.open("w", encoding="ascii") as stream:
                stream.write(
                    "ply\nformat ascii 1.0\n"
                    f"element vertex {len(points)}\n"
                    "property float x\nproperty float y\nproperty float z\n"
                    "end_header\n"
                )
                for x, y, z in points:
                    stream.write(f"{x} {y} {z}\n")

            trajectory.write_text(
                "0 0 1\n1 0 0 0\n0 1 0 0\n0 0 1 0\n0 0 0 1\n",
                encoding="utf-8",
            )
            plane = estimate_floor_from_reconstruction_ply(ply, trajectory)
            self.assertAlmostEqual(plane["offset"], 1.2, delta=0.02)
            self.assertLess(plane["rms_m"], 0.01)
            self.assertEqual(plane["mesh_vertex_count"], len(points))
            self.assertIn("not FARO", plane["reference"])


if __name__ == "__main__":
    unittest.main()
