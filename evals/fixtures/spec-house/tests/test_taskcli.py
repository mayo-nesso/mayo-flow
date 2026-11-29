import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from taskcli import cli
from taskcli.store import add_task, load_tasks


class TaskCliTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "tasks.json"
        add_task(self.path, "water plants", ["home"])
        add_task(self.path, "file report", ["work", "weekly"])

    def run_cli(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            cli.main(["--file", str(self.path), *args])
        return buf.getvalue().splitlines()

    def test_missing_store_is_empty(self):
        self.assertEqual(load_tasks(self.path.with_name("none.json")), [])

    def test_add_stores_the_task(self):
        self.assertEqual(self.run_cli("add", "buy soil", "--tag", "home"),
                         ["3\tbuy soil\thome"])
        self.assertEqual(len(load_tasks(self.path)), 3)

    def test_list_all(self):
        self.assertEqual(len(self.run_cli("list")), 2)

    def test_list_with_tag(self):
        self.assertEqual(self.run_cli("list", "--tag", "weekly"),
                         ["2\tfile report\twork,weekly"])


if __name__ == "__main__":
    unittest.main()
