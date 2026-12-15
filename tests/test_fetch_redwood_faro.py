import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_redwood_faro import safe_extract_ply


class RedwoodFAROFetchTests(unittest.TestCase):
    def test_extracts_single_ply_member_to_fixed_safe_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "faro.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("nested/bedroom.ply", "ply\nformat ascii 1.0\nend_header\n")
                z.writestr("README.txt", "Redwood")
            output = safe_extract_ply(archive, root / "out")
            self.assertEqual(output.name, "bedroom_faro_merged_resampled.ply")
            self.assertTrue(output.read_bytes().startswith(b"ply"))

    def test_rejects_archive_with_multiple_ply_members(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "faro.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("a.ply", "ply\n")
                z.writestr("b.ply", "ply\n")
            with self.assertRaisesRegex(ValueError, "exactly one PLY"):
                safe_extract_ply(archive, root / "out")

    def test_rejects_path_traversal_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            archive = root / "faro.zip"
            with zipfile.ZipFile(archive, "w") as z:
                z.writestr("../bedroom.ply", "ply\n")
            with self.assertRaisesRegex(ValueError, "unsafe archive path"):
                safe_extract_ply(archive, root / "out")


if __name__ == "__main__":
    unittest.main()
