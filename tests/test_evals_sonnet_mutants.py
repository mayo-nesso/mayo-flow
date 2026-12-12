"""The model mutants of the fork skills change the model line and nothing else.

spec runs on Opus, so its mutant is sonnet. tickets runs on Sonnet, so its
mutant is opus.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = (("mayo-flow-spec", "spec", "opus", "sonnet"),
         ("mayo-flow-tickets", "tickets", "sonnet", "opus"))


class ModelMutantTest(unittest.TestCase):
    def test_each_mutant_is_the_live_skill_with_the_other_model(self):
        for skill, suite, live_model, mutant_model in CASES:
            with self.subTest(skill=skill):
                live = (ROOT / skill / "SKILL.md").read_text()
                mutant = (ROOT / "evals" / "cases" / suite / "mutants"
                          / mutant_model / "SKILL.md").read_text()
                old, new = (f"\nmodel: {live_model}\n",
                            f"\nmodel: {mutant_model}\n")
                self.assertIn(old, live)
                self.assertEqual(mutant, live.replace(old, new, 1))


if __name__ == "__main__":
    unittest.main()
