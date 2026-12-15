import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from redwood_rgbd_to_erp import (
    fuse_dataset,
    project_world_points_to_erp,
    read_trajectory,
)


class RedwoodRGBDToERPTests(unittest.TestCase):
    def test_reads_open3d_trajectory_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bedroom.log"
            path.write_text(
                "# trajectory\n0 0 1\n"
                "1 0 0 0\n0 1 0 0\n0 0 1 0\n0 0 0 1\n",
                encoding="utf-8",
            )
            records = read_trajectory(path)
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0][0], [0, 0, 1])
            np.testing.assert_allclose(records[0][1], np.eye(4))

    def test_zbuffer_keeps_nearest_surface_per_erp_pixel(self):
        depth = np.full((8, 16), np.inf, dtype=np.float32)
        color = np.zeros((8, 16, 3), dtype=np.uint8)
        points = np.asarray([[0, 0, 2], [0, 0, 1]], dtype=np.float64)
        colors = np.asarray([[255, 0, 0], [0, 255, 0]], dtype=np.uint8)
        project_world_points_to_erp(
            points, colors, np.zeros(3), np.asarray([1, 0, 0]),
            np.asarray([0, 1, 0]), np.asarray([0, 0, 1]), depth, color
        )
        finite = np.argwhere(np.isfinite(depth))
        self.assertEqual(len(finite), 1)
        y, x = finite[0]
        self.assertAlmostEqual(float(depth[y, x]), 1.0)
        self.assertEqual(color[y, x].tolist(), [0, 255, 0])

    def test_fuses_small_metric_rgbd_fixture_without_filling_holes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            (root / "image").mkdir(parents=True)
            (root / "depth").mkdir(parents=True)
            Image.new("RGB", (640, 480), (80, 120, 160)).save(root / "image/000001.jpg")
            depth = np.zeros((480, 640), dtype=np.uint16)
            depth[180:300, 250:390] = 2000
            Image.fromarray(depth).save(root / "depth/000001.png")
            (root / "bedroom.log").write_text(
                "0 0 1\n1 0 0 0\n0 1 0 0\n0 0 1 0\n0 0 0 1\n",
                encoding="utf-8",
            )
            out = Path(tmp) / "out"
            report = fuse_dataset(
                root, out, frame_stride=1, pixel_stride=2,
                width=64, height=32, pose_direction="camera-to-world",
            )
            self.assertEqual(report["fused_frames"], 1)
            self.assertGreater(report["coverage_fraction"], 0.0)
            self.assertFalse(report["walkability_certified"])
            depth_erp = np.load(out / "redwood_bedroom_depth_erp.npy")
            self.assertTrue(np.isnan(depth_erp).any())
            self.assertTrue(np.isfinite(depth_erp).any())
            self.assertTrue((out / "redwood_bedroom_rgb_erp.png").is_file())


if __name__ == "__main__":
    unittest.main()
