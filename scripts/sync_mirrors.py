#!/usr/bin/env python3
"""Mirror only Gemini-owned files; preserve target-only assets and safely apply deletions."""
from __future__ import annotations

import argparse
import filecmp
import json
import shutil
from pathlib import Path, PurePosixPath


def safe_relative(value: str) -> Path:
    posix = PurePosixPath(value)
    if posix.is_absolute() or ".." in posix.parts or not posix.parts:
        raise ValueError(f"Unsafe manifest path: {value!r}")
    return Path(*posix.parts)


def collect_files(source: Path) -> dict[str, Path]:
    result: dict[str, Path] = {}
    for path in source.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(source).as_posix()
        parts = PurePosixPath(rel).parts
        if any(part in {".git", "node_modules", ".qa-tools", "__pycache__"} for part in parts):
            continue
        if rel in {".panodrome-managed-files.json", ".panodrome-sync.json"}:
            continue
        result[rel] = path
    return result


def destination_path(target: Path, rel: str) -> Path:
    dst = target / safe_relative(rel)
    parent = dst.parent
    parent.mkdir(parents=True, exist_ok=True)
    if not parent.resolve().is_relative_to(target.resolve()):
        raise SystemExit(f"Refusing to follow a target symlink outside mirror root: {parent}")
    if dst.is_symlink():
        dst.unlink()
    return dst


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("project", "public"), required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--readme", type=Path)
    args = parser.parse_args()

    source = args.source.resolve()
    target = args.target.resolve()
    if not source.is_dir() or not target.is_dir():
        raise SystemExit("Source and target must both be existing directories.")
    if not args.source_sha.strip():
        raise SystemExit("source-sha must not be empty.")

    files = collect_files(source)
    if args.mode == "public":
        if args.readme is None or not args.readme.is_file():
            raise SystemExit("public mode requires an existing --readme source.")
        files["README.md"] = args.readme.resolve()

    manifest_path = target / ".panodrome-managed-files.json"
    if manifest_path.is_symlink():
        manifest_path.unlink()
    previous: set[str] = set()
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != 1 or not isinstance(manifest.get("files"), list):
            raise SystemExit(f"Unrecognized managed-file manifest: {manifest_path}")
        previous = {str(item) for item in manifest["files"]}

    current = set(files)
    removed = sorted(previous - current)
    for rel in removed:
        dst = target / safe_relative(rel)
        if not dst.parent.resolve().is_relative_to(target.resolve()):
            raise SystemExit(f"Refusing to follow a target symlink outside mirror root: {dst.parent}")
        if dst.is_file() or dst.is_symlink():
            dst.unlink()
        elif dst.exists():
            raise SystemExit(f"Refusing to delete non-file target path: {dst}")

    copied = 0
    for rel, src in files.items():
        dst = destination_path(target, rel)
        if not dst.exists() or not filecmp.cmp(src, dst, shallow=False):
            shutil.copy2(src, dst)
            copied += 1
        if not filecmp.cmp(src, dst, shallow=False):
            raise SystemExit(f"Mirror verification failed for {rel}")

    if manifest_path.is_symlink():
        manifest_path.unlink()
    manifest_path.write_text(
        json.dumps({"schema_version": 1, "files": sorted(current)}, indent=2) + "\n",
        encoding="utf-8",
    )
    marker = {
        "canonical_repo": "mohammadaliaghaabbasi/3d-idea-gemini",
        "source_sha": args.source_sha,
        "mirror": "panodrome-project" if args.mode == "project" else "panodrome-project/public",
        "managed_file_count": len(current),
    }
    (target / ".panodrome-sync.json").write_text(
        json.dumps(marker, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"{args.mode}: {len(current)} managed files verified; "
        f"{copied} copied/updated; {len(removed)} removed; "
        "target-only files preserved."
    )


if __name__ == "__main__":
    main()
