import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from build_metric_navmesh import build_walk_grid, _distance_to_blocked


class MetricNavGridTests(unittest.TestCase):
    @staticmethod
    def room_points():
        xs = np.arange(0.0, 4.01, 0.08)
        zs = np.arange(0.0, 4.01, 0.08)
        xx, zz = np.meshgrid(xs, zs)
        floor = np.column_stack([xx.ravel(), np.zeros(xx.size), zz.ravel()])
        # A measured table-like obstacle occupying a 0.8 m square.
        ox, oz = np.meshgrid(np.arange(1.6, 2.41, 0.08),
                             np.arange(1.6, 2.41, 0.08))
        heights = np.arange(0.2, 1.21, 0.1)
        obstacle = np.vstack([
            np.column_stack([ox.ravel(), np.full(ox.size, h), oz.ravel()])
            for h in heights
        ])
        return np.vstack([floor, obstacle])

    def test_clearance_transform_is_euclidean_and_includes_exterior(self):
        mask = np.ones((5, 5), dtype=bool)
        distance = _distance_to_blocked(mask, 1.0)
        self.assertAlmostEqual(distance[0, 0], 1.0)
        self.assertAlmostEqual(distance[2, 2], 3.0)
        mask[2, 2] = False
        distance = _distance_to_blocked(mask, 1.0)
        self.assertAlmostEqual(distance[1, 1], np.sqrt(2.0))
        self.assertAlmostEqual(distance[2, 1], 1.0)

    def test_nav_candidate_is_triangulated_and_obstacle_is_blocked(self):
        result = build_walk_grid(self.room_points(), 0.0,
                                 cell_size_m=0.08, player_radius_m=0.24,
                                 min_component_area_m2=2.0)
        nav = result["navmesh_candidate"]
        self.assertTrue(nav["candidate_valid"])
        self.assertGreater(nav["triangle_count"], 100)
        self.assertEqual(nav["triangle_count"], len(nav["triangles"]))
        self.assertGreater(result["evidence"]["blocked_obstacle_cells"], 0)
        self.assertGreater(result["evidence"]["largest_component_area_m2"], 2.0)
        self.assertFalse(result["certification"]["walkability_certified"])

    def test_unknown_floor_hole_is_not_filled_by_convex_hull(self):
        points = self.room_points()
        keep = ~((points[:, 0] > 1.0) & (points[:, 0] < 2.0) &
                 (points[:, 2] > 1.0) & (points[:, 2] < 2.0) &
                 (np.abs(points[:, 1]) < 1e-8))
        result = build_walk_grid(points[keep], 0.0,
                                 cell_size_m=0.08, player_radius_m=0.16,
                                 min_component_area_m2=0.5)
        origin = result["grid"]["origin_xz_m"]
        cell = result["grid"]["cell_size_m"]
        hole_ix = int((1.5 - origin[0]) // cell)
        hole_iz = int((1.5 - origin[1]) // cell)
        full = build_walk_grid(points, 0.0, cell_size_m=0.08,
                               player_radius_m=0.16, min_component_area_m2=0.5)
        self.assertLess(result["evidence"]["walkable_cells"],
                        full["evidence"]["walkable_cells"])
        self.assertGreater(result["evidence"]["observed_floor_cells"], 0)

    def test_floor_coverage_gate_uses_independent_reference_area(self):
        points = self.room_points()
        result = build_walk_grid(points, 0.0, cell_size_m=0.08,
                                 player_radius_m=0.24,
                                 reference_floor_area_m2=25.0)
        evidence = result["evidence"]
        self.assertIsNotNone(evidence["floor_coverage_ratio"])
        self.assertLess(evidence["floor_coverage_ratio"], 1.0)
        self.assertFalse(evidence["floor_coverage_gate_pass"])

    def test_room_polygon_excludes_outside_floor_and_counts_obstacle_evidence(self):
        points = self.room_points()
        outside = np.column_stack([
            np.linspace(8.0, 9.0, 20), np.zeros(20), np.linspace(8.0, 9.0, 20)
        ])
        points = np.vstack([points, outside])
        polygon = [[0.0, 0.0], [4.0, 0.0], [4.0, 4.0], [0.0, 4.0]]
        result = build_walk_grid(points, 0.0, cell_size_m=0.08,
                                 player_radius_m=0.24,
                                 reference_floor_area_m2=16.0,
                                 room_polygon_xz_m=polygon)
        evidence = result["evidence"]
        self.assertEqual(evidence["room_polygon_cells"], 2500)
        self.assertAlmostEqual(evidence["floor_coverage_ratio"], 1.0, places=3)
        self.assertAlmostEqual(evidence["measured_surface_coverage_ratio"], 1.0, places=3)
        self.assertEqual(evidence["unknown_room_cells"], 0)

    def test_only_largest_connected_region_is_exported(self):
        a = np.arange(0.0, 3.01, 0.08)
        ax, az = np.meshgrid(a, a)
        room_a = np.column_stack([ax.ravel(), np.zeros(ax.size), az.ravel()])
        b = np.arange(5.0, 5.81, 0.08)
        bx, bz = np.meshgrid(b, b)
        room_b = np.column_stack([bx.ravel(), np.zeros(bx.size), bz.ravel()])
        result = build_walk_grid(np.vstack([room_a, room_b]), 0.0,
                                 cell_size_m=0.08, player_radius_m=0.16,
                                 min_component_area_m2=1.0)
        evidence = result["evidence"]
        self.assertGreaterEqual(evidence["component_count_before_filter"], 2)
        self.assertGreaterEqual(evidence["discarded_component_count"], 1)
        self.assertAlmostEqual(
            evidence["walkable_cells"] * 0.08 ** 2,
            evidence["largest_component_area_m2"], delta=0.02)

    def test_walkable_area_is_stable_across_grid_resolutions(self):
        points = self.room_points()
        areas = []
        for cell in (0.08, 0.12, 0.16):
            result = build_walk_grid(points, 0.0, cell_size_m=cell,
                                     player_radius_m=0.24,
                                     min_component_area_m2=2.0)
            areas.append(result["evidence"]["largest_component_area_m2"])
        self.assertLess(max(areas) - min(areas), 0.20 * max(areas))

    def test_empty_or_degenerate_floor_is_refused(self):
        points = np.column_stack([np.linspace(0, 1, 20),
                                  np.ones(20), np.zeros(20)])
        with self.assertRaises(ValueError):
            build_walk_grid(points, 0.0)

    def test_grid_size_guard_rejects_unreasonable_scale(self):
        points = self.room_points()
        with self.assertRaises(ValueError):
            build_walk_grid(points, 0.0, cell_size_m=0.00001)


if __name__ == "__main__":
    unittest.main()
