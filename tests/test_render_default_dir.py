"""Where render.py saves a page when no -o is given (stdlib only)."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parent.parent
          / "mayo-interactive-understanding-html" / "render.py")
spec = importlib.util.spec_from_file_location("render", SCRIPT)
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


class DefaultDirTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.home = Path(t.name) / "home"
        self.home.mkdir()
        self.cwd = Path(t.name) / "work"

    def pick(self):
        return render.default_dir(self.home, self.cwd)

    def test_prefers_the_docs_folder_when_it_exists(self):
        (self.home / "sDeveloper" / "Docs").mkdir(parents=True)
        (self.home / "Documents").mkdir()
        self.assertEqual(self.pick(), self.home / "sDeveloper" / "Docs")

    def test_falls_back_to_documents_without_creating_the_other(self):
        (self.home / "Documents").mkdir()
        self.assertEqual(self.pick(), self.home / "Documents")
        self.assertFalse((self.home / "sDeveloper").exists())

    def test_last_resort_is_the_current_folder(self):
        self.assertEqual(self.pick(), self.cwd)


if __name__ == "__main__":
    unittest.main()
