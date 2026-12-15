import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from validate_redwood_against_faro import distance_summary, estimate_scale_from_correspondences, f_score


class RedwoodFAROValidationTests(unittest.TestCase):
    def test_similarity_scale_is_recovered_from_correspondences(self):
        rng = np.random.default_rng(31)
        source = rng.normal(size=(500, 3))
        target = source * 1.025 + np.asarray([1.0, -2.0, 0.5])
        scale = estimate_scale_from_correspondences(source, target)
        self.assertAlmostEqual(scale, 1.025, places=6)

    def test_distance_summary_reports_median_and_percentiles(self):
        report = distance_summary(np.asarray([0.01, 0.02, 0.03, 0.04, 0.05]))
        self.assertAlmostEqual(report["median_m"], 0.03)
        self.assertAlmostEqual(report["p90_m"], 0.046)

    def test_f_score_uses_bidirectional_precision_and_recall(self):
        precision = np.asarray([0.01, 0.03, 0.08])
        recall = np.asarray([0.01, 0.02, 0.2])
        result = f_score(precision, recall, 0.05)
        self.assertAlmostEqual(result["precision"], 2 / 3)
        self.assertAlmostEqual(result["recall"], 2 / 3)
        self.assertAlmostEqual(result["f_score"], 2 / 3)


if __name__ == "__main__":
    unittest.main()
