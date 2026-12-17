import unittest
import numpy as np
from scripts.build_redwood_vertical_clearance import mark_ray_evidence, capsule_cell_status


class VerticalClearanceEvidenceTests(unittest.TestCase):
    def test_measured_ray_marks_free_segment_and_occupied_endpoint(self):
        free=np.zeros((8,8,8),dtype=bool)
        occupied=np.zeros_like(free)
        mark_ray_evidence(free,occupied,np.array([0.15,0.35,0.35]),
          np.array([[0.75,0.35,0.35]]),np.array([0.0,0.0,0.0]),0.1,2.0)
        self.assertGreater(int(free.sum()),0)
        self.assertGreater(int(occupied.sum()),0)
        self.assertFalse(np.any(free & occupied))

    def test_unobserved_voxels_remain_unknown(self):
        free=np.zeros((18,12,12),dtype=bool)
        occupied=np.zeros_like(free)
        self.assertEqual(capsule_cell_status(free,occupied,(0.6,0.6),
          np.array([0.0,0.0,0.0]),0.1,0.15),"unknown")

    def test_complete_free_capsule_column_is_clear(self):
        free=np.ones((18,12,12),dtype=bool)
        occupied=np.zeros_like(free)
        self.assertEqual(capsule_cell_status(free,occupied,(0.6,0.6),
          np.array([0.0,0.0,0.0]),0.1,0.15),"clear")

    def test_capsule_outside_observed_grid_is_unknown(self):
        free=np.ones((18,12,12),dtype=bool)
        occupied=np.zeros_like(free)
        self.assertEqual(capsule_cell_status(free,occupied,(0.05,0.6),
          np.array([0.0,0.0,0.0]),0.1,0.15),"unknown")

    def test_occupied_voxel_inside_capsule_is_unsafe(self):
        free=np.ones((18,12,12),dtype=bool)
        occupied=np.zeros_like(free)
        occupied[8,6,6]=True
        self.assertEqual(capsule_cell_status(free,occupied,(0.65,0.65),
          np.array([0.0,0.0,0.0]),0.1,0.15),"unsafe")

if __name__=="__main__":
    unittest.main()
