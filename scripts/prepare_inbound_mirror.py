#!/usr/bin/env python3
"""Stage changed mirror files into the Gemini canonical workspace for review."""
from __future__ import annotations
import argparse
import shutil
from pathlib import Path, PurePosixPath

SKIP = {".panodrome-sync.json", ".panodrome-managed-files.json"}

def safe_rel(raw: str) -> Path | None:
    p = PurePosixPath(raw)
    if p.is_absolute() or not p.parts or ".." in p.parts:
        raise SystemExit(f"Unsafe path: {raw!r}")
    if any(x in {".git", ".github", "node_modules", "__pycache__", ".qa-tools"} for x in p.parts):
        return None
    if raw in SKIP:
        return None
    return Path(*p.parts)

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=("project", "public"), required=True)
    ap.add_argument("--target", type=Path, required=True)
    ap.add_argument("--canonical", type=Path, required=True)
    ap.add_argument("--changed-list", type=Path, required=True)
    args = ap.parse_args()
    target, canonical = args.target.resolve(), args.canonical.resolve()
    prefix = Path("public") if args.mode == "public" else Path()
    changed = [line.strip() for line in args.changed_list.read_text(encoding="utf-8").splitlines() if line.strip()]
    copied = deleted = 0
    for raw in changed:
        rel = safe_rel(raw)
        if rel is None:
            continue
        src = target / rel
        dst = canonical / prefix / rel
        if not dst.parent.resolve().is_relative_to(canonical.resolve()):
            raise SystemExit(f"Refusing path escape: {dst}")
        if src.is_symlink():
            raise SystemExit(f"Refusing symlink import: {src}")
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            copied += 1
        else:
            if dst.is_file() or dst.is_symlink():
                dst.unlink()
                deleted += 1
            elif dst.exists():
                raise SystemExit(f"Refusing to delete non-file: {dst}")
    print(f"Prepared inbound {args.mode} changes: {copied} copied/updated, {deleted} deleted.")
    print("Changes are staged for a pull request; no canonical branch is overwritten.")
if __name__ == "__main__":
    main()
