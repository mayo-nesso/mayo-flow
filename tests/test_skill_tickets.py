"""Text guards for the tickets skill (stdlib only)."""
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "mayo-flow-tickets"
SKILL = DIR / "SKILL.md"


class TicketsSkillTest(unittest.TestCase):
    def test_runs_as_a_sonnet_fork_without_a_worker_file(self):
        front = SKILL.read_text(encoding="utf-8").split("---", 2)[1]
        self.assertIn("context: fork", front)
        self.assertIn("model: sonnet", front)
        self.assertFalse((DIR / "worker.md").exists())

    def test_keeps_the_ticket_template_and_the_parallel_plan(self):
        text = SKILL.read_text(encoding="utf-8")
        self.assertIn("**Blocked by:**", text)
        self.assertIn("**Parallel plan**", text)
        self.assertIn("tickets/README.md", text)


if __name__ == "__main__":
    unittest.main()
