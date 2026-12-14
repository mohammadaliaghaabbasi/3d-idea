#!/usr/bin/env python3
"""Loss-aware adapter from the legacy Panodrome rooms_db.json to PSP 1.0."""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def clean_id(value: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9._-]+", "-", value).strip("-")
    if not value:
        raise ValueError("room id becomes empty after normalization")
    return value


def asset(kind: str, legacy_path: str | None, attribution: dict[str, Any]) -> dict[str, Any] | None:
    if not legacy_path:
        return None
    path = legacy_path.lstrip("/")
    if not path.startswith("public/"):
        path = "public/" + path
    result: dict[str, Any] = {"kind": kind, "path": path}
    if kind == "preview":
        result["media_type"] = "image/jpeg"
    elif kind == "panorama":
        result["media_type"] = "image/jpeg"
    elif kind == "mesh":
        result["media_type"] = "model/gltf-binary"
    if attribution.get("license"):
        result["license"] = attribution["license"]
    if attribution.get("creator"):
        result["attribution"] = attribution["creator"]
    return result


def normalize_datetime(value: str) -> str:
    # Legacy timestamps sometimes omit the UTC designator; PSP requires RFC3339.
    if value.endswith("Z") or re.search(r"[+-]\\d{2}:\\d{2}$", value):
        return value
    return value + "Z"


def convert_room(room: dict[str, Any], generated_at: str, db_metadata: dict[str, Any]) -> dict[str, Any]:
    room_id = clean_id(str(room["id"]))
    attribution = room.get("attribution") or {}
    is_mesh = bool(room.get("glb"))
    visual_source = "authored" if is_mesh or room.get("source_platform") == "built_in" else (
        "licensed" if attribution.get("license") else "unknown"
    )

    measured = room.get("measured") or {}
    geometry_source = "authored" if is_mesh else ("inferred" if measured else "unknown")
    confidence = measured.get("consistency")
    if isinstance(confidence, (int, float)):
        confidence = max(0.0, min(1.0, float(confidence)))
    else:
        confidence = None

    visual_assets = []
    primary = asset("mesh", room.get("glb"), attribution) if is_mesh else asset("panorama", room.get("panorama"), attribution)
    if primary:
        visual_assets.append(primary)
    preview = asset("preview", room.get("preview"), attribution)
    if preview:
        visual_assets.append(preview)
    if not visual_assets:
        raise ValueError(f"{room_id}: no supported visual asset (glb or panorama)")

    shape = room.get("room_shape") or {}
    room_bounds = {}
    for key in ("width", "height", "depth"):
        value = shape.get(key)
        if isinstance(value, (int, float)) and value > 0:
            room_bounds[key] = float(value)
    if len(room_bounds) != 3:
        room_bounds = None

    geometry_assets = [primary] if is_mesh and primary else []
    # The legacy pano walk shell is a virtual navigation model, not measured mesh geometry.
    # Preserve it verbatim in metadata; do not silently promote it to validated geometry.
    nav_mode = "disabled" if is_mesh else "micro-parallax"
    navigation: dict[str, Any] = {
        "mode": nav_mode,
        "collision_enabled": False,
        "assets": [],
    }
    if not is_mesh:
        navigation["max_camera_offset_m"] = 0.08

    provenance: dict[str, Any] = {
        "visual_source": visual_source,
        "geometry_source": geometry_source,
        "source_reference": f"data/rooms_db.json#rooms/{room_id}",
        "recorded_at": generated_at,
        "notes": (
            "Legacy database record converted losslessly into PSP metadata. "
            "Inferred shell measurements are algorithmic estimates, not survey measurements."
        ),
    }
    if confidence is not None:
        provenance["confidence"] = confidence

    geometry: dict[str, Any] = {
        "status": "proxy",
        "source": geometry_source,
        "assets": geometry_assets,
    }
    if confidence is not None:
        geometry["confidence"] = confidence
    if room_bounds:
        geometry["room_bounds"] = room_bounds

    return {
        "schema": "psp/1.0.0",
        "room_id": room_id,
        "name": room.get("name") or {"en": room_id},
        "description": room.get("description", {}).get("en", "") if isinstance(room.get("description"), dict) else str(room.get("description", "")),
        "coordinate_system": "right-handed-y-up",
        "units": "meter",
        "provenance": provenance,
        "visual": {
            "mode": "mesh" if is_mesh else "panorama",
            "zero_warp": False if is_mesh else True,
            "assets": visual_assets,
        },
        "geometry": geometry,
        "navigation": navigation,
        "audio": {
            key: value for key, value in (room.get("audio") or {}).items()
            if key in {"ambient", "footsteps", "reverb"} and value is not None
        },
        "engine": {
            "contract_version": "1.0.0",
            "producer": "Panodrome legacy rooms_db adapter",
            "producer_version": "1.0.0",
            "status": "EXPERIMENTAL",
        },
        "metadata": {
            "legacy_database": {
                "generated_at": db_metadata.get("generated_at"),
                "stage": db_metadata.get("stage"),
                "content_source": db_metadata.get("content_source"),
                "geometry_law": db_metadata.get("geometry_law"),
            },
            "legacy_room": room,
            "adapter": {
                "name": "legacy_rooms_db_to_psp",
                "version": "1.0.0",
                "preservation": "complete legacy room record retained under metadata.legacy_room",
            },
        },
    }


def validate_package(package: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError as exc:
        raise RuntimeError("Install dependencies: python -m pip install -r requirements-psp.txt") from exc
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = sorted(validator.iter_errors(package), key=lambda e: list(map(str, e.absolute_path)))
    return [
        f"{'.'.join(map(str, error.absolute_path)) or '$'}: {error.message}"
        for error in errors
    ]


def convert_database(database: dict[str, Any], schema: dict[str, Any]) -> list[dict[str, Any]]:
    generated_at = normalize_datetime(database.get("generated_at") or datetime.now(timezone.utc).isoformat())
    packages = []
    seen: set[str] = set()
    for room in database.get("rooms", []):
        package = convert_room(room, generated_at, database)
        if package["room_id"] in seen:
            raise ValueError(f"duplicate room id after normalization: {package['room_id']}")
        seen.add(package["room_id"])
        errors = validate_package(package, schema)
        if errors:
            raise ValueError(f"{package['room_id']} failed PSP schema validation: " + "; ".join(errors))
        packages.append(package)
    if not packages:
        raise ValueError("legacy database contains no rooms")
    return packages


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/rooms_db.json"))
    parser.add_argument("--schema", type=Path, default=Path("contracts/psp/1.0.0/schema.json"))
    parser.add_argument("--output", type=Path, default=Path("build/psp"))
    parser.add_argument("--check-assets", action="store_true")
    args = parser.parse_args()

    try:
        database = json.loads(args.input.read_text(encoding="utf-8"))
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
        packages = convert_database(database, schema)
        root = Path.cwd().resolve()
        if args.check_assets:
            for package in packages:
                for section in ("visual", "geometry", "navigation", "audio"):
                    for item in package.get(section, {}).get("assets", []):
                        asset_path = (root / item["path"]).resolve()
                        if root not in asset_path.parents or not asset_path.is_file():
                            raise ValueError(f"{package['room_id']}: missing or unsafe asset path: {item['path']}")
        args.output.mkdir(parents=True, exist_ok=True)
        index = {
            "schema": "psp-index/1.0.0",
            "source": str(args.input),
            "source_generated_at": database.get("generated_at"),
            "room_count": len(packages),
            "rooms": [],
        }
        for package in packages:
            room_dir = args.output / package["room_id"]
            room_dir.mkdir(parents=True, exist_ok=True)
            target = room_dir / "room.json"
            target.write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            index["rooms"].append({"room_id": package["room_id"], "path": f"{package['room_id']}/room.json"})
        (args.output / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"OK: converted {len(packages)} rooms to PSP 1.0.0 at {args.output}")
        return 0
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
