"""Text guards for the grill-prep skill (stdlib only)."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIR = ROOT / "mayo-flow-grill-prep"


class GrillPrepSkillTest(unittest.TestCase):
    def setUp(self):
        self.skill = (DIR / "SKILL.md").read_text(encoding="utf-8")

    def frontmatter(self):
        return self.skill.split("---", 2)[1]

    def test_runs_as_an_opus_fork(self):
        front = self.frontmatter()
        self.assertIn("context: fork", front)
        self.assertIn("model: opus", front)

    def test_has_no_worker_file(self):
        self.assertFalse((DIR / "worker.md").exists())

    def test_keeps_the_decision_limits(self):
        limits = self.skill.split("## Limits", 1)[1].split("\n## ", 1)[0]
        for phrase in ("At most 16 decisions", "5 lines", "6 lines"):
            self.assertIn(phrase, limits)

    def test_grill_calls_the_prep_as_a_fork(self):
        grill = " ".join((ROOT / "mayo-flow-grill" / "SKILL.md")
                         .read_text(encoding="utf-8").split())
        self.assertNotIn("fresh Opus agent (`mayo-flow-grill-prep`)", grill)
        self.assertNotIn("writes a brief", grill)

    def test_no_skill_says_a_fork_inherits_the_conversation(self):
        for name in ("mayo-flow-grill-prep", "mayo-flow-feature-start"):
            text = " ".join((ROOT / name / "SKILL.md")
                            .read_text(encoding="utf-8").split())
            self.assertNotIn("A fork inherits the whole conversation", text)
            self.assertNotIn("its cost grows with the conversation", text)
            self.assertNotIn("fresh session", text)

if __name__ == "__main__":
    unittest.main()
