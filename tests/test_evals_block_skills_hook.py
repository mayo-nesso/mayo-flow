"""The PreToolUse hook that keeps a plain (no-skill) run out of ~/.claude/skills."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evals import block_skills_hook  # noqa: E402


def ev(tool, **tool_input):
    return {"hook_event_name": "PreToolUse", "cwd": "/tmp",
            "tool_name": tool, "tool_input": tool_input}


def denied(out):
    return (out is not None and out["hookSpecificOutput"]
            ["permissionDecision"] == "deny")


class DecideTest(unittest.TestCase):
    def test_denies_every_way_of_naming_the_skills_dir(self):
        for e in (
            ev("Bash", command="cat ~/.claude/skills/mayo-flow-x/SKILL.md"),
            ev("Bash", command="ls /Users/m/.claude/skills"),
            ev("Bash", command="grep -r foo $HOME/.claude/skills/"),
            ev("Read", file_path="/Users/m/.claude/skills/x/SKILL.md"),
            ev("Glob", pattern="*/SKILL.md", path="/Users/m/.claude/skills"),
            ev("Grep", pattern="x", path="~/.claude/skills"),
            ev("Glob", pattern="/Users/m/.claude/skills/**"),
        ):
            self.assertTrue(denied(block_skills_hook.decide(e)), e)

    def test_reason_tells_the_model_why(self):
        out = block_skills_hook.decide(ev("Bash", command="ls ~/.claude/skills"))
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn("skills", reason)

    def test_leaves_other_calls_alone(self):
        for e in (
            ev("Bash", command="git status"),
            ev("Bash", command="ls ~/.claude"),
            ev("Read", file_path="/tmp/repo/README.md"),
            ev("Grep", pattern="skills", path="/tmp/repo"),
            {"tool_name": "Bash"},
        ):
            self.assertIsNone(block_skills_hook.decide(e), e)


def call(tool, parent=None, **tool_input):
    return {"type": "assistant", "parent_tool_use_id": parent,
            "message": {"content": [{"type": "tool_use", "name": tool,
                                     "input": tool_input}]}}


class ReadsASkillTest(unittest.TestCase):
    """The hook matches a substring, so a trace can still show a read it
    let through: such a plain row is marked and left out of reports."""

    def test_finds_reads_the_hook_lets_through(self):
        for e in (
            call("Bash", command="cat ~/.claude/ski''lls/x/SKILL.md"),
            call("Bash", command="cd ~/.claude && cat skills/x/SKILL.md"),
            call("Bash", command="find ~ -name SKILL.md -exec cat {} +"),
            call("Glob", path="/home/u/.claude", pattern="skills/*/SKILL.md"),
            call("Read", file_path="/home/u/.claude//skills/x/notes.md"),
            call("Read", parent="t1", file_path="/s/.claude/skills/x/a.md"),
        ):
            self.assertTrue(block_skills_hook.reads_a_skill([e]), e)

    def test_ignores_text_and_other_calls(self):
        events = [
            call("Bash", command="git status"),
            call("Read", file_path="/tmp/repo/README.md"),
            {"type": "assistant", "message": {"content": [
                {"type": "text", "text": "No SKILL.md here."}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "content": ".claude/skills"}]}},
            {"type": "result", "result": "done"}]
        self.assertFalse(block_skills_hook.reads_a_skill(events))


if __name__ == "__main__":
    unittest.main()
