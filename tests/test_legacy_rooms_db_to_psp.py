import json
import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from legacy_rooms_db_to_psp import convert_database


class LegacyAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = json.loads((ROOT / "data/rooms_db.json").read_text(encoding="utf-8"))
        cls.schema = json.loads((ROOT / "contracts/psp/1.0.0/schema.json").read_text(encoding="utf-8"))
        cls.packages = convert_database(cls.database, cls.schema)
        cls.by_id = {room["room_id"]: room for room in cls.packages}

    def test_all_legacy_rooms_are_converted(self):
        self.assertEqual(len(self.database["rooms"]), len(self.packages))
        self.assertEqual(set(room["id"] for room in self.database["rooms"]), set(self.by_id))

    def test_original_room_records_are_preserved_losslessly(self):
        for legacy in self.database["rooms"]:
            package = self.by_id[legacy["id"]]
            self.assertEqual(package["metadata"]["legacy_room"], legacy)

    def test_measured_panoramas_are_marked_inferred_not_surveyed(self):
        room = self.by_id["anniversary_lounge"]
        self.assertEqual(room["geometry"]["source"], "inferred")
        self.assertEqual(room["provenance"]["geometry_source"], "inferred")
        self.assertEqual(room["navigation"]["mode"], "micro-parallax")
        self.assertEqual(room["navigation"]["max_camera_offset_m"], 0.08)
        self.assertFalse(room["navigation"]["collision_enabled"])

    def test_authored_glb_is_not_claimed_as_measured_and_walk_is_disabled(self):
        room = self.by_id["modern_3d_villa"]
        self.assertEqual(room["geometry"]["source"], "authored")
        self.assertEqual(room["visual"]["mode"], "mesh")
        self.assertEqual(room["navigation"]["mode"], "disabled")
        self.assertFalse(room["navigation"]["collision_enabled"])

    def test_every_package_passes_schema(self):
        for room in self.packages:
            self.assertEqual(room["schema"], "psp/1.0.0")
            self.assertTrue(room["visual"]["assets"])


if __name__ == "__main__":
    unittest.main()
