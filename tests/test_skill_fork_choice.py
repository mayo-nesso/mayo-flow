"""The delegate skill says when a skill forks and when it uses an agent."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DELEGATE = ROOT / "mayo-flow-delegate" / "SKILL.md"
FORK_SKILLS = ("mayo-flow-grill-prep", "mayo-flow-spec", "mayo-flow-tickets")


class ForkChoiceTest(unittest.TestCase):
    def section(self):
        text = DELEGATE.read_text(encoding="utf-8")
        self.assertIn("## Fork or fresh agent", text)
        return text.split("## Fork or fresh agent", 1)[1].split("\n## ", 1)[0]

    def test_section_has_five_rules_and_a_three_of_five_threshold(self):
        section = self.section()
        rules = [l for l in section.splitlines() if l[:3] in ("1. ", "2. ",
                 "3. ", "4. ", "5. ")]
        self.assertEqual(len(rules), 5)
        self.assertIn("3 of these 5", " ".join(section.split()))

    def test_section_names_the_measured_costs_and_the_fork_skills(self):
        section = " ".join(self.section().split())
        for name in FORK_SKILLS:
            self.assertIn(name, section)
        self.assertIn("docs/evals/fork-vs-agent.md", section)

    def test_the_fork_skills_are_forks(self):
        for name in FORK_SKILLS:
            front = (ROOT / name / "SKILL.md").read_text(
                encoding="utf-8").split("---", 2)[1]
            self.assertIn("context: fork", front, name)


if __name__ == "__main__":
    unittest.main()
