"""The sonnet mutants of the fork skills change the model line and nothing else."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class SonnetMutantTest(unittest.TestCase):
    def test_each_mutant_is_the_live_skill_with_model_sonnet(self):
        for skill, suite in (("mayo-flow-spec", "spec"),
                             ("mayo-flow-tickets", "tickets")):
            with self.subTest(skill=skill):
                live = (ROOT / skill / "SKILL.md").read_text()
                mutant = (ROOT / "evals" / "cases" / suite / "mutants"
                          / "sonnet" / "SKILL.md").read_text()
                self.assertIn("\nmodel: opus\n", live)
                self.assertEqual(mutant,
                                 live.replace("\nmodel: opus\n",
                                              "\nmodel: sonnet\n", 1))


if __name__ == "__main__":
    unittest.main()
