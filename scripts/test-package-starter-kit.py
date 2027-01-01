"""Offline package/extraction regression through the actual starter generator."""

from hashlib import sha256
import importlib.util
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "scripts/package-starter-kit.py"
spec = importlib.util.spec_from_file_location("starter_packager", TOOL)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


class StarterKit(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="orbit-starter-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.cwd = self.home / "unrelated"
        self.cwd.mkdir()
        self.env = {key: value for key, value in os.environ.items()
                    if key in ("PATH", "SYSTEMROOT", "WINDIR", "LC_ALL")}
        self.env.update(HOME=str(self.home), TMPDIR=str(self.home), TEMP=str(self.home),
                        PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1")

    def run_command(self, *args):
        return subprocess.run([sys.executable, *map(str, args)], cwd=self.cwd,
                              env=self.env, capture_output=True, text=True, timeout=10)

    def check_archive(self, path):
        with zipfile.ZipFile(path) as archive:
            expected = {packager.PREFIX + dest: source for source, dest in packager.FILES}
            manifest_path = packager.PREFIX + "SHA256SUMS"
            self.assertEqual(set(archive.namelist()), set(expected) | {manifest_path})
            self.assertEqual(len(archive.namelist()), len(expected) + 1)
            self.assertIsNone(archive.testzip())
            for name, source in expected.items():
                self.assertEqual(archive.read(name), (ROOT / source).read_bytes())
            for item in archive.infolist():
                self.assertEqual(item.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertEqual(item.external_attr >> 16, 0o100644)
                self.assertEqual(item.compress_type, zipfile.ZIP_STORED)
            sums = dict(line.split("  ", 1)[::-1] for line in archive.read(manifest_path).decode().splitlines())
            self.assertEqual(set(sums), {name.removeprefix(packager.PREFIX) for name in expected})
            for name in expected:
                self.assertEqual(sums[name.removeprefix(packager.PREFIX)], sha256(archive.read(name)).hexdigest())

    def test_two_independent_cli_invocations_and_actual_extracted_generator(self):
        first, second = self.home / "first.zip", self.home / "second.zip"
        for path in (first, second):
            result = self.run_command(TOOL, path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(sha256(path.read_bytes()).hexdigest(), result.stdout)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.check_archive(first)
        # Extract only the exact known regular members after verifying the allowlist.
        extracted = self.home / "extracted"
        with zipfile.ZipFile(first) as archive:
            archive.extractall(extracted)
        starter = extracted / packager.PREFIX
        project = self.home / "fictional-component"
        result = self.run_command(starter / "scripts/new-component.py", "fictional_widget", project)
        self.assertEqual(result.returncode, 0, result.stderr)
        cargo = tomllib.loads((project / "Cargo.toml").read_text())
        self.assertEqual(cargo["package"]["name"], "fictional_widget")
        self.assertEqual(cargo["dependencies"]["orbit-ext-sdk"]["path"], "sdk")
        self.assertEqual((project / "sdk/Cargo.toml").read_bytes(), (ROOT / "sdk/Cargo.toml").read_bytes())
        for source in (ROOT / "sdk/src").glob("*.rs"):
            self.assertEqual((project / "sdk/src" / source.name).read_bytes(), source.read_bytes())
        self.assertEqual((project / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        source = (project / "src/lib.rs").read_text()
        self.assertIn('"fictional_widget"', source)
        self.assertIn('"fictional_widget_widget"', source)
        self.assertIn("fictional_widget.wasm", (project / "README.md").read_text())
        self.assertFalse(any(project.rglob("*.wasm")))
        self.assertEqual(tomllib.loads((starter / "templates/page/page.toml").read_text()),
                         tomllib.loads((ROOT / "templates/page/page.toml").read_text()))
        self.assertEqual(tomllib.loads((starter / "templates/theme/theme.toml").read_text()),
                         tomllib.loads((ROOT / "templates/theme/theme.toml").read_text()))

    def test_output_refuses_overwrite_and_missing_parent(self):
        existing = self.home / "existing.zip"
        existing.write_bytes(b"fictional sentinel")
        result = self.run_command(TOOL, existing)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(existing.read_bytes(), b"fictional sentinel")
        missing = self.home / "missing" / "new.zip"
        self.assertNotEqual(self.run_command(TOOL, missing).returncode, 0)
        self.assertFalse(missing.parent.exists())
        bad = self.home / "wrong.txt"
        self.assertNotEqual(self.run_command(TOOL, bad).returncode, 0)
        self.assertFalse(bad.exists())
        self.assertEqual(list(self.home.glob(".orbit-starter-*")), [])

    def fixture_source(self):
        source = self.home / "fixture-source"
        for relative, _ in packager.FILES:
            target = source / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        return source

    def test_source_allowlist_requires_files_and_ignores_unrelated_contents(self):
        fixture = self.fixture_source()
        expected = packager.deterministic_zip(fixture)
        (fixture / "unrelated-demo.txt").write_text("fictional extra")
        self.assertEqual(packager.deterministic_zip(fixture), expected)
        (fixture / "sdk/src/ui.rs").unlink()
        output = self.home / "incomplete.zip"
        with self.assertRaises(ValueError):
            packager.package(fixture, output)
        self.assertFalse(output.exists())

    @unittest.skipUnless(hasattr(os, "symlink"), "symlink unsupported")
    def test_source_symlink_rejected_before_output(self):
        fixture = self.fixture_source()
        target = fixture / "sdk/src/ui.rs"
        target.unlink()
        alias = self.home / "fictional-alias.rs"
        alias.write_bytes(b"fictional")
        try:
            target.symlink_to(alias)
        except (OSError, NotImplementedError):
            self.skipTest("symlink unavailable on test host")
        output = self.home / "alias.zip"
        with self.assertRaises(ValueError):
            packager.package(fixture, output)
        self.assertFalse(output.exists())
        self.assertEqual(alias.read_bytes(), b"fictional")


if __name__ == "__main__":
    unittest.main()
