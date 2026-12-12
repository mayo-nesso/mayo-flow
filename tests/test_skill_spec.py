"""Text guards for the spec skill (stdlib only)."""
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "mayo-flow-spec"
SKILL = DIR / "SKILL.md"


class SpecSkillTest(unittest.TestCase):
    def test_reads_and_links_the_design_brief(self):
        text = SKILL.read_text(encoding="utf-8")
        read = text.split("## 1. Read", 1)[1].split("## 2.", 1)[0]
        self.assertIn("`design.md`", read)
        self.assertRegex(" ".join(read.split()), r"link it from `spec\.md`")

    def test_runs_as_an_opus_fork_without_a_worker_file(self):
        front = SKILL.read_text(encoding="utf-8").split("---", 2)[1]
        self.assertIn("context: fork", front)
        self.assertIn("model: opus", front)
        self.assertFalse((DIR / "worker.md").exists())

    def test_stops_when_the_grill_file_is_missing(self):
        text = " ".join(SKILL.read_text(encoding="utf-8").split())
        self.assertIn("If `grill.md` is missing, stop and report it", text)


if __name__ == "__main__":
    unittest.main()
