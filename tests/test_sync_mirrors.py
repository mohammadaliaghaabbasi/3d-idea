import json
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync_mirrors.py"


def run_sync(mode: str, source: Path, target: Path, sha: str, readme: Path | None = None):
    command = [
        "python",
        str(SCRIPT),
        "--mode",
        mode,
        "--source",
        str(source),
        "--target",
        str(target),
        "--source-sha",
        sha,
    ]
    if readme is not None:
        command.extend(["--readme", str(readme)])
    return subprocess.run(command, capture_output=True, text=True, check=True)


class MirrorSyncTests(unittest.TestCase):
    def test_project_mirror_preserves_target_only_and_applies_deletions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            (source / "js").mkdir(parents=True)
            target.mkdir()
            (source / "index.html").write_text("v1", encoding="utf-8")
            (source / "js" / "main.js").write_text("old", encoding="utf-8")
            (target / "index.html").write_text("stale", encoding="utf-8")
            (target / "labs").mkdir()
            (target / "labs" / "keep.ply").write_text("target-only", encoding="utf-8")

            first = run_sync("project", source, target, "abc123")
            self.assertIn("2 managed files verified", first.stdout)
            self.assertEqual((target / "index.html").read_text(), "v1")
            self.assertEqual((target / "labs" / "keep.ply").read_text(), "target-only")

            (source / "js" / "main.js").unlink()
            (source / "js" / "new.js").write_text("new", encoding="utf-8")
            second = run_sync("project", source, target, "def456")
            self.assertIn("1 removed", second.stdout)
            self.assertFalse((target / "js" / "main.js").exists())
            self.assertEqual((target / "js" / "new.js").read_text(), "new")
            self.assertEqual((target / "labs" / "keep.ply").read_text(), "target-only")
            marker = json.loads((target / ".panodrome-sync.json").read_text())
            self.assertEqual(marker["source_sha"], "def456")

    def test_public_mirror_owns_readme_but_preserves_live_only_lab_assets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "public"
            target = root / "live"
            source.mkdir()
            target.mkdir()
            (source / "index.html").write_text("runtime", encoding="utf-8")
            readme = root / "deploy-readme.md"
            readme.write_text("Gemini is canonical", encoding="utf-8")
            (target / "README.md").write_text("old README", encoding="utf-8")
            (target / "labs").mkdir()
            (target / "labs" / "demo.spz").write_text("live-only", encoding="utf-8")

            run_sync("public", source, target, "sha789", readme)
            self.assertEqual((target / "README.md").read_text(), "Gemini is canonical")
            self.assertEqual((target / "index.html").read_text(), "runtime")
            self.assertEqual((target / "labs" / "demo.spz").read_text(), "live-only")

    def test_manifest_cannot_escape_target_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            source.mkdir()
            target.mkdir()
            (target / ".panodrome-managed-files.json").write_text(
                json.dumps({"schema_version": 1, "files": ["../outside.txt"]}),
                encoding="utf-8",
            )
            with self.assertRaises(subprocess.CalledProcessError):
                run_sync("project", source, target, "sha000")

    def test_target_symlink_cannot_redirect_copy_outside_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "source"
            target = root / "target"
            outside = root / "outside"
            (source / "linked").mkdir(parents=True)
            target.mkdir()
            outside.mkdir()
            (source / "linked" / "file.txt").write_text("no", encoding="utf-8")
            (target / "linked").symlink_to(outside, target_is_directory=True)
            with self.assertRaises(subprocess.CalledProcessError):
                run_sync("project", source, target, "sha111")
            self.assertFalse((outside / "file.txt").exists())


if __name__ == "__main__":
    unittest.main()
