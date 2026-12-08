"""Text guards for the spec worker instructions (stdlib only)."""
import unittest
from pathlib import Path

WORKER = Path(__file__).resolve().parent.parent / "mayo-flow-spec" / "worker.md"


class SpecSkillTest(unittest.TestCase):
    def test_reads_and_links_the_design_brief(self):
        text = WORKER.read_text(encoding="utf-8")
        read = text.split("## 1. Read", 1)[1].split("## 2.", 1)[0]
        self.assertIn("`design.md`", read)
        self.assertRegex(" ".join(read.split()), r"link it from `spec\.md`")


if __name__ == "__main__":
    unittest.main()
