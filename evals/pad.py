"""Padding notes for the spec-long suite.

The notes make a session long. They hold plain meeting-log sentences that
have nothing to do with the task. The text is the same on every run.
"""
import random
import sys
from pathlib import Path

SUBJECTS = ["The team", "The support lead", "The build owner", "A reviewer",
            "The planner", "The data analyst", "The night shift", "The vendor"]
VERBS = ["moved", "checked", "postponed", "renamed", "documented", "reopened",
         "measured", "archived", "split", "merged"]
OBJECTS = ["the intake form", "the weekly report", "the shared calendar",
           "the staging checklist", "the onboarding guide",
           "the invoice export", "the access review", "the backup schedule",
           "the label printer setup", "the room booking rules"]
ENDINGS = ["before the Friday sync.", "after a long discussion.",
           "because the old way was slow.", "and left a note for the next shift.",
           "while waiting for a reply.", "to match the new naming rule.",
           "and asked for a second opinion.", "with no change to the budget."]


def _sentence(rng):
    return " ".join((rng.choice(SUBJECTS), rng.choice(VERBS),
                     rng.choice(OBJECTS), rng.choice(ENDINGS)))


def write_notes(dest, files, chars):
    """Write `files` notes named pad_01.md, pad_02.md and so on. Each one
    has at least `chars` characters."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    for n in range(1, files + 1):
        rng = random.Random(n)
        lines = [f"# Meeting log {n:02d}", ""]
        size = sum(len(x) + 1 for x in lines)
        while size < chars:
            line = f"- Entry {len(lines)}: {_sentence(rng)}"
            lines.append(line)
            size += len(line) + 1
        (dest / f"pad_{n:02d}.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    write_notes(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]))
