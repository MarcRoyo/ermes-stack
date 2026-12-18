from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools.collect_docs import collect


class CollectionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for repo in ["ermes-docs", "ermes-a", "ermes-b"]:
            (self.root / repo / ".git").mkdir(parents=True)
            (self.root / repo / "docs").mkdir()
        (self.root / "ermes-docs/zensical.toml").touch()
        self.source = self.root / "ermes-a/docs"
        self.output = self.root / "ermes-docs/docs/repositories"

    def test_refresh(self):
        page = self.source / "my guide.md"
        page.write_text("![photo](images/test.png)")
        image = self.source / "images/test.png"
        image.parent.mkdir()
        image.write_bytes(b"\xff\x00")
        (self.root / "ermes-b/docs/my guide.md").write_text("B")
        collect(self.root)
        copy = self.output / "ermes-a/my guide.md"
        self.assertEqual(copy.read_bytes(), page.read_bytes())
        self.assertEqual((copy.parent / "images/test.png").read_bytes(), image.read_bytes())
        self.assertIn("ermes-b/my%20guide.md", (self.output / "index.md").read_text())
        timestamp = copy.stat().st_mtime_ns
        collect(self.root)
        self.assertEqual(copy.stat().st_mtime_ns, timestamp)
        page.write_text("updated")
        image.unlink()
        collect(self.root)
        self.assertEqual(copy.read_text(), "updated")
        self.assertFalse((copy.parent / "images/test.png").exists())
        self.assertEqual((self.output / "ermes-b/my guide.md").read_text(), "B")

    def test_protect_local_changes(self):
        (self.source / "a.md").write_text("original")
        collect(self.root)
        copy = self.output / "ermes-a/a.md"
        copy.write_text("local")
        with self.assertRaisesRegex(ValueError, "local changes"):
            collect(self.root)
        self.assertEqual(copy.read_text(), "local")
