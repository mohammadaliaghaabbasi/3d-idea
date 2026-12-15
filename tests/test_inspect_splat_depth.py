import json
import struct
import tempfile
import unittest
from pathlib import Path

from scripts.inspect_splat_depth import inspect_depth_blob, write_calibrated_npy


class InspectSplatDepthTests(unittest.TestCase):
    def write_blob(self, path: Path, width=2, height=2, values=(1.0, 2.0, 3.0, 4.0)):
        path.write_bytes(
            struct.pack("<HH", width, height) +
            struct.pack(f"<{len(values)}f", *values)
        )

    def test_reads_custom_header_and_float32_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "depth.bin"
            self.write_blob(path)
            report, values = inspect_depth_blob(path)
            self.assertEqual((report["width"], report["height"]), (2, 2))
            self.assertEqual(report["sample_count"], 4)
            self.assertEqual(values, [1.0, 2.0, 3.0, 4.0])
            self.assertEqual(report["units"], "unknown_without_external_calibration")
            self.assertFalse(report["engine_eligible_for_metric_build"])

    def test_inspects_real_art_studio_depth_mask_without_certifying_units(self):
        fixture = Path(__file__).resolve().parents[1] / "public" / "data" / "art_studio_depth.bin"
        report, values = inspect_depth_blob(fixture)
        self.assertEqual((report["width"], report["height"]), (192, 96))
        self.assertEqual(report["sample_count"], 192 * 96)
        self.assertAlmostEqual(report["stored_range"]["min"], 1.25298, places=4)
        self.assertAlmostEqual(report["stored_range"]["max"], 18.63514, places=4)
        self.assertEqual(report["provenance"], "derived_from_gaussian_splat_point_positions")
        self.assertFalse(report["engine_eligible_for_metric_build"])

    def test_rejects_wrong_payload_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.bin"
            path.write_bytes(struct.pack("<HH", 2, 2) + b"\x00" * 8)
            with self.assertRaisesRegex(ValueError, "byte length mismatch"):
                inspect_depth_blob(path)

    def test_rejects_nonfinite_or_nonpositive_samples(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.bin"
            self.write_blob(path, values=(1.0, 0.0, float("nan"), 4.0))
            with self.assertRaisesRegex(ValueError, "finite and positive"):
                inspect_depth_blob(path)

    def test_calibrated_export_has_numpy_v1_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "depth.npy"
            write_calibrated_npy(output, [1.0, 2.0, 3.0, 4.0], 2, 2, 0.5, "measured 2m wall")
            data = output.read_bytes()
            self.assertEqual(data[:6], b"\x93NUMPY")
            header_len = struct.unpack_from("<H", data, 8)[0]
            header = data[10:10 + header_len].decode("latin1")
            self.assertIn("'shape': (2, 2)", header)
            values = struct.unpack(f"<{4}f", data[10 + header_len:])
            self.assertEqual(values, (0.5, 1.0, 1.5, 2.0))


if __name__ == "__main__":
    unittest.main()
