#!/usr/bin/env python3
"""Validate a Panodrome Spatial Package (PSP) JSON file."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    print("Missing dependency: install with 'python -m pip install -r requirements-psp.txt'", file=sys.stderr)
    raise SystemExit(2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("room", type=Path, help="Path to a PSP room.json file")
    parser.add_argument("--schema", type=Path, default=Path("contracts/psp/1.0.0/schema.json"))
    parser.add_argument("--check-assets", action="store_true", help="Check that every declared asset path exists relative to the repository root")
    args = parser.parse_args()

    try:
        instance = json.loads(args.room.read_text(encoding="utf-8"))
        schema = json.loads(args.schema.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    errors = sorted(
        Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(instance),
        key=lambda error: list(map(str, error.absolute_path)),
    )
    if errors:
        for error in errors:
            location = ".".join(map(str, error.absolute_path)) or "$"
            print(f"ERROR {location}: {error.message}")
        return 1

    if args.check_assets:
        root = Path.cwd().resolve()
        for section in ("visual", "geometry", "navigation", "audio"):
            for asset in instance.get(section, {}).get("assets", []):
                asset_path = (root / asset["path"]).resolve()
                if root not in asset_path.parents and asset_path != root:
                    print(f"ERROR {section}: asset path escapes repository: {asset['path']}")
                    return 1
                if not asset_path.is_file():
                    print(f"ERROR {section}: missing asset: {asset['path']}")
                    return 1

    print(f"OK: {instance['room_id']} conforms to PSP {instance['schema']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
