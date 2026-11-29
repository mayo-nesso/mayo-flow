"""Text guards for the safety instructions of the skills (stdlib only)."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def skill_text(name):
    text = (ROOT / name / "SKILL.md").read_text(encoding="utf-8")
    return " ".join(text.split())


class HandoffSkillTest(unittest.TestCase):
    def test_resume_refuses_a_tracked_handoff_file(self):
        text = skill_text("mayo-flow-handoff")
        resume = text.split("## RESUME mode", 1)[1].split("## Rules", 1)[0]
        self.assertIn("git ls-files --error-unmatch .claude/handoff.md", resume)
        self.assertRegex(resume, r"refuse it")


if __name__ == "__main__":
    unittest.main()
