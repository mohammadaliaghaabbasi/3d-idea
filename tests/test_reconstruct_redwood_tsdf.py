import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from reconstruct_redwood_tsdf import select_frame_indices, to_world_to_camera


class RedwoodTSDFTests(unittest.TestCase):
    def test_frame_stride_is_deterministic_and_bounded(self):
        self.assertEqual(select_frame_indices(11, 3), [0, 3, 6, 9])
        self.assertEqual(select_frame_indices(11, 3, 2), [0, 3])

    def test_rejects_invalid_stride(self):
        with self.assertRaisesRegex(ValueError, "must be positive"):
            select_frame_indices(10, 0)

    def test_camera_to_world_pose_is_inverted_for_tsdf_extrinsic(self):
        pose = np.eye(4)
        pose[:3, 3] = [1.0, 2.0, 3.0]
        extrinsic = to_world_to_camera(pose, "camera-to-world")
        np.testing.assert_allclose(extrinsic[:3, 3], [-1.0, -2.0, -3.0])

    def test_world_to_camera_pose_is_preserved(self):
        pose = np.eye(4)
        pose[0, 3] = 4.0
        extrinsic = to_world_to_camera(pose, "world-to-camera")
        np.testing.assert_allclose(extrinsic, pose)


if __name__ == "__main__":
    unittest.main()
