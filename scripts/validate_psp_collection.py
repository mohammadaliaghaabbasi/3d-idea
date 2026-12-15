#!/usr/bin/env python3
"""Validate the PSP sidecar collection against its schema and runtime assets."""
import json
import subprocess
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
PSP = ROOT / "panodrome-project/public/data/psp"
SCHEMA = json.loads((PSP / "schema.json").read_text(encoding="utf-8"))
COLLECTION = json.loads((PSP / "rooms.json").read_text(encoding="utf-8"))
LEGACY = json.loads((ROOT / "panodrome-project/public/data/rooms_db.json").read_text(encoding="utf-8"))
CONTROLS = (ROOT / "panodrome-project/public/js/controls.js").read_text(encoding="utf-8")
MAIN_JS = (ROOT / "panodrome-project/public/js/main.js").read_text(encoding="utf-8")

assert COLLECTION["schema"] == "psp-collection/1.0.0"
assert COLLECTION["contract"] == "psp/1.0.0"
assert COLLECTION["room_count"] == len(COLLECTION["rooms"])
assert len({room["room_id"] for room in COLLECTION["rooms"]}) == len(COLLECTION["rooms"])

# Runtime safety contract: panorama camera motion must obey the PSP budget,
# and free walking must require both validated geometry and collision.
assert "MICRO_PARALLAX = 0.08" in CONTROLS, "micro-parallax hard cap must be 0.08 m"
assert "this.maxCameraOffset" in CONTROLS, "runtime must apply per-room PSP camera budget"
assert 'nav?.mode === "free-walk"' in CONTROLS, "Free Walk must be PSP-gated"
assert 'room.psp?.geometry?.status === "validated"' in CONTROLS, "Free Walk requires validated geometry"
assert 'nav?.collision_enabled === true' in CONTROLS, "Free Walk requires collision"
assert 'nav.mode === "disabled" ? "locked"' in CONTROLS, "Disabled navigation must lock camera translation"
subprocess.run(["node", "--input-type=module", "--check"], input=CONTROLS, text=True, check=True)
subprocess.run(["node", "--input-type=module", "--check"], input=MAIN_JS, text=True, check=True)

validator = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
legacy_ids = {room["id"] for room in LEGACY["rooms"]}
package_ids = {room["room_id"] for room in COLLECTION["rooms"]}
assert package_ids == legacy_ids, f"Room ID mismatch: missing={legacy_ids - package_ids}, extra={package_ids - legacy_ids}"

for room in COLLECTION["rooms"]:
    errors = sorted(validator.iter_errors(room), key=lambda error: list(map(str, error.absolute_path)))
    if errors:
        raise SystemExit(f"{room['room_id']}: " + "; ".join(error.message for error in errors))
    if room["navigation"]["mode"] == "free-walk":
        assert room["geometry"]["status"] == "validated"
        assert room["navigation"]["collision_enabled"] is True
    for section in ("visual", "geometry", "navigation", "audio"):
        for asset in room.get(section, {}).get("assets", []):
            path = (ROOT / asset["path"]).resolve()
            if ROOT not in path.parents or not path.is_file():
                raise SystemExit(f"{room['room_id']}: missing/unsafe asset {asset['path']}")

print(f"OK: {len(COLLECTION['rooms'])} PSP rooms validated; runtime navigation gates and camera budgets enforced; all IDs and assets match.")
