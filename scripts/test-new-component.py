import importlib.util
from pathlib import Path
import tempfile
import unittest
import tomllib

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("scaffold_tool", ROOT / "scripts" / "new-component.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class ScaffoldTest(unittest.TestCase):
    def test_standalone_sdk_and_artifact_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "new-project"
            tool.scaffold("example_widget", dest)
            document = tomllib.loads((dest / "Cargo.toml").read_text())
            self.assertEqual(document["package"]["name"], "example_widget")
            sdk = dest / document["dependencies"]["orbit-ext-sdk"]["path"]
            self.assertTrue((sdk / "Cargo.toml").exists())
            for f in (ROOT / "sdk" / "src").glob("*.rs"):
                self.assertEqual(f.read_bytes(), (sdk / "src" / f.name).read_bytes())
            source = (dest / "src" / "lib.rs").read_text()
            self.assertIn('"example_widget"', source)
            self.assertIn('"example_widget_widget"', source)
            self.assertNotIn('"my_orbit_extension"', source)
            self.assertIn("example_widget.wasm", (dest / "README.md").read_text())

    def test_existing_directory_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "existing"
            dest.mkdir()
            sentinel = dest / "keep.txt"
            sentinel.write_text("untouched")
            with self.assertRaises(FileExistsError):
                tool.scaffold("example", dest)
            self.assertEqual(sentinel.read_text(), "untouched")
            self.assertEqual(sorted(p.name for p in dest.iterdir()), ["keep.txt"])

    def test_invalid_id_does_not_create_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            for invalid in ("../bad", "bad-id", "A", "", "0bad"):
                dest = Path(tmp) / "nope"
                with self.assertRaises(ValueError):
                    tool.scaffold(invalid, dest)
                self.assertFalse(dest.exists())

    def test_missing_parent_does_not_create_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "missing" / "project"
            with self.assertRaises(FileNotFoundError):
                tool.scaffold("example", dest)
            self.assertFalse(dest.parent.exists())


if __name__ == "__main__":
    unittest.main()
