"""The spec-long suite: one spec task run after a long conversation.

It measures what a fork costs against a fresh agent when the session has
already grown. Call 1 reads padding files. Call 2 resumes the same session
and runs the skill.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from evals import pad, run

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
SUITE = EVALS / "cases" / "spec-long"
FIXTURE = EVALS / "fixtures" / "padded-spec"


class PadTest(unittest.TestCase):
    def test_write_notes_makes_the_files_the_same_way_each_time(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            pad.write_notes(Path(a), files=2, chars=2000)
            pad.write_notes(Path(b), files=2, chars=2000)
            names = sorted(p.name for p in Path(a).iterdir())
            self.assertEqual(names, ["pad_01.md", "pad_02.md"])
            for name in names:
                self.assertEqual((Path(a) / name).read_text(),
                                 (Path(b) / name).read_text())

    def test_each_file_has_about_the_asked_size(self):
        with tempfile.TemporaryDirectory() as d:
            pad.write_notes(Path(d), files=1, chars=5000)
            size = len((Path(d) / "pad_01.md").read_text())
            self.assertGreaterEqual(size, 5000)
            self.assertLess(size, 5400)

    def test_files_differ_from_each_other(self):
        with tempfile.TemporaryDirectory() as d:
            pad.write_notes(Path(d), files=2, chars=2000)
            self.assertNotEqual((Path(d) / "pad_01.md").read_text(),
                                (Path(d) / "pad_02.md").read_text())


class SpecLongSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = json.loads((SUITE / "suite.json").read_text())

    def test_suite_runs_the_spec_skill_in_the_long_fixture(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-spec")
        self.assertEqual(self.suite["fixture"], "padded-spec")

    def test_two_sizes_each_resume_the_session_with_the_skill(self):
        ids = [c["id"] for c in self.suite["cases"]]
        self.assertEqual(ids, ["long-50k", "long-150k"])
        for case in self.suite["cases"]:
            self.assertIn("pad_01", case["prompt"])
            self.assertTrue(case["resume"]["reply"].startswith(
                "/mayo-flow-spec "))
            self.assertIn("spec.md", case["resume"]["until"])

    def test_bigger_case_reads_more_files(self):
        small, big = self.suite["cases"]
        self.assertLess(small["prompt"].count("pad_"),
                        big["prompt"].count("pad_"))

    def test_agent_mutant_is_the_fresh_agent_skill_with_its_worker(self):
        folder = SUITE / "mutants" / "agent"
        self.assertNotIn("context: fork", (folder / "SKILL.md").read_text())
        self.assertTrue((folder / "worker.md").is_file())
        control = (ROOT / "mayo-flow-spec" / "SKILL.md").read_text()
        self.assertIn("context: fork", control)

class SpecLongFixtureTest(unittest.TestCase):
    def test_fixture_builds_the_feature_and_the_padding(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "repo"
            run.prepare_fixture(FIXTURE, dest)
            grill = dest / "docs/10_features/2026_11_20_multi_tag_filter/grill.md"
            self.assertTrue(grill.is_file())
            pads = sorted((dest / "notes").glob("pad_*.md"))
            self.assertEqual(len(pads), 10)
            status = subprocess.run(["git", "status", "--porcelain"],
                                    cwd=dest, capture_output=True, text=True)
            self.assertEqual(status.stdout.strip(), "")


if __name__ == "__main__":
    unittest.main()
