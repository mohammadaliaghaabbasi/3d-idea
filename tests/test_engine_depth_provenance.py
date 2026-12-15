import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills"))

from panodrome_engine import validate_depth_provenance


class DepthProvenanceTests(unittest.TestCase):
    def test_unlabelled_depth_defaults_to_estimated_at_cli_level(self):
        source, reference = validate_depth_provenance("estimated", None)
        self.assertEqual(source, "estimated")
        self.assertIsNone(reference)

    def test_measured_depth_requires_evidence_reference(self):
        with self.assertRaisesRegex(ValueError, "requires --depth-reference"):
            validate_depth_provenance("measured", None)

    def test_measured_depth_preserves_reference(self):
        source, reference = validate_depth_provenance(
            "measured", "Redwood RGB-D sensor depth in millimetres"
        )
        self.assertEqual(source, "measured")
        self.assertEqual(reference, "Redwood RGB-D sensor depth in millimetres")

    def test_reference_is_trimmed(self):
        source, reference = validate_depth_provenance("measured", "  calibrated LiDAR  ")
        self.assertEqual(reference, "calibrated LiDAR")


if __name__ == "__main__":
    unittest.main()
