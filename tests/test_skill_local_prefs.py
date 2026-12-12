"""local_prefs/ holds one user's preferences next to a skill. Git ignores it,
and the skills that read it say so."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("explain-diff-html", "mayo-interactive-understanding-html")


class LocalPrefsTest(unittest.TestCase):
    def test_git_ignores_local_prefs_of_every_skill(self):
        for skill in SKILLS:
            r = subprocess.run(
                ["git", "-C", str(ROOT), "check-ignore", "-q",
                 f"{skill}/local_prefs/paths.md"])
            self.assertEqual(r.returncode, 0, skill)

    def test_skills_tell_the_agent_to_read_the_whole_folder(self):
        for skill in SKILLS:
            text = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("## Local preferences", text, skill)
            self.assertIn("If the folder `local_prefs/` exists", text, skill)
            self.assertIn("read all its files", text, skill)

    def test_kleppmann_style_line_is_in_both_skills(self):
        for skill in SKILLS:
            text = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("Martin Kleppmann", text, skill)


if __name__ == "__main__":
    unittest.main()
