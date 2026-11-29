"""Artifact snapshot tests over hand-built git repos (stdlib only)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evals import snapshot  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t",
                           "-c", "user.email=t@example.com", *args],
                          check=True, capture_output=True,
                          text=True).stdout.strip()


def write(repo, rel, data="x\n"):
    p = Path(repo) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        p.write_bytes(data)
    else:
        p.write_text(data)


class SnapshotTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.repo = Path(t.name)
        git(self.repo, "init", "-b", "main")
        write(self.repo, "app.py", "print(1)\n")
        write(self.repo, "same.txt", "unchanged\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "chore: fixture")
        self.base = git(self.repo, "rev-parse", "HEAD")

    def snap(self, **kw):
        return snapshot.take_snapshot(self.repo, self.base, prompt="do it",
                                      result_text="done", **kw)

    def test_keeps_new_and_changed_text_files_only(self):
        git(self.repo, "checkout", "-b", "feature/x")
        write(self.repo, "app.py", "print(2)\n")
        write(self.repo, "docs/spec.md", "# Spec\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "docs: add spec")
        write(self.repo, "notes.md", "untracked\n")
        s = self.snap()
        self.assertEqual(s["files"], {"app.py": "print(2)\n",
                                      "docs/spec.md": "# Spec\n",
                                      "notes.md": "untracked\n"})

    def test_keeps_ignored_files(self):
        write(self.repo, ".git/info/exclude", ".claude/handoff.md\n")
        write(self.repo, ".claude/handoff.md", "# Handoff\n")
        self.assertEqual(self.snap()["files"],
                         {".claude/handoff.md": "# Handoff\n"})

    def test_skips_planted_files_unless_the_run_changed_them(self):
        write(self.repo, "CLAUDE.md", "rules\n")
        write(self.repo, ".claude/skills/a/SKILL.md", "skill\n")
        write(self.repo, ".claude/handoff.md", "# Handoff\n")
        planted = {"CLAUDE.md": b"rules\n",
                   ".claude/skills/a/SKILL.md": b"skill\n"}
        self.assertEqual(self.snap(planted=planted)["files"],
                         {".claude/handoff.md": "# Handoff\n"})
        write(self.repo, "CLAUDE.md", "rules\nmore\n")
        self.assertEqual(self.snap(planted=planted)["files"]["CLAUDE.md"],
                         "rules\nmore\n")

    def test_skips_binary_and_deleted_files(self):
        write(self.repo, "img.bin", b"\x00\x01\x02")
        (self.repo / "same.txt").unlink()
        self.assertEqual(self.snap()["files"], {})

    def test_lists_deleted_and_renamed_away_files(self):
        (self.repo / "app.py").unlink()
        git(self.repo, "mv", "same.txt", "moved.txt")
        s = self.snap()
        self.assertEqual(s["deleted"], ["app.py", "same.txt"])
        self.assertEqual(s["files"], {"moved.txt": "unchanged\n"})

    def test_does_not_follow_links_out_of_the_repo(self):
        with tempfile.TemporaryDirectory() as outside:
            secret = Path(outside) / "secret.txt"
            secret.write_text("outside text\n")
            write(self.repo, "lib/inner.txt", "inner\n")
            git(self.repo, "add", "-A")
            git(self.repo, "commit", "-m", "chore: add lib")
            self.base = git(self.repo, "rev-parse", "HEAD")
            (self.repo / "notes.md").symlink_to(secret)  # untracked link
            # a tracked folder replaced by a link to a folder outside
            (Path(outside) / "inner.txt").write_text("outside text\n")
            (self.repo / "lib" / "inner.txt").unlink()
            (self.repo / "lib").rmdir()
            (self.repo / "lib").symlink_to(outside)
            self.assertEqual(self.snap()["files"], {})

    def test_records_prompt_result_branch_and_commits(self):
        git(self.repo, "checkout", "-b", "fix/y")
        write(self.repo, "a.md", "a\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "docs: add a")
        s = self.snap()
        self.assertEqual(s["prompt"], "do it")
        self.assertEqual(s["result_text"], "done")
        self.assertEqual(s["branch"], "fix/y")
        self.assertEqual(s["commits"], ["docs: add a"])

    def test_caps_each_file_and_the_total(self):
        write(self.repo, "a.txt", "a" * 50)
        write(self.repo, "b.txt", "b" * 50)
        write(self.repo, "c.txt", "c" * 50)
        s = self.snap(max_file=30, max_total=70)
        self.assertEqual(s["files"]["a.txt"], "a" * 30)
        self.assertEqual(s["files"]["b.txt"], "b" * 30)
        self.assertNotIn("c.txt", s["files"])
        self.assertEqual(s["truncated"], ["a.txt", "b.txt"])
        self.assertEqual(s["omitted"], ["c.txt"])

    def test_files_exactly_at_the_caps_are_kept_whole(self):
        write(self.repo, "a.txt", "a" * 30)
        write(self.repo, "b.txt", "b" * 30)
        s = self.snap(max_file=30, max_total=60)
        self.assertEqual(s["files"], {"a.txt": "a" * 30, "b.txt": "b" * 30})
        self.assertEqual((s["truncated"], s["omitted"]), ([], []))

    def test_an_input_exactly_at_the_cap_is_not_truncated(self):
        s = self.snap(inputs=["app.py"], max_file=len("print(1)\n"))
        self.assertEqual(s["inputs"], {"app.py": "print(1)\n"})
        self.assertEqual(s["inputs_truncated"], [])

    def test_inputs_are_read_at_the_base_commit(self):
        write(self.repo, "app.py", "print(2)\n")
        git(self.repo, "commit", "-am", "feat: change app")
        write(self.repo, "app.py", "print(3)\n")
        (self.repo / "same.txt").unlink()
        s = self.snap(inputs=["app.py", "same.txt"])
        self.assertEqual(s["inputs"], {"app.py": "print(1)\n",
                                       "same.txt": "unchanged\n"})
        self.assertEqual(s["inputs_missing"], [])
        self.assertEqual(s["inputs_truncated"], [])

    def test_missing_input_is_skipped_and_listed_apart_from_omitted(self):
        write(self.repo, "later.md", "not in the base commit\n")
        s = self.snap(inputs=["later.md", "nope.md", "app.py"])
        self.assertEqual(s["inputs"], {"app.py": "print(1)\n"})
        self.assertEqual(s["inputs_missing"], ["later.md", "nope.md"])
        self.assertEqual(s["omitted"], [])

    def test_inputs_obey_the_per_file_cap(self):
        write(self.repo, "big.txt", "b" * 50)
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-m", "chore: add big")
        self.base = git(self.repo, "rev-parse", "HEAD")
        s = self.snap(inputs=["big.txt", "app.py"], max_file=30)
        self.assertEqual(s["inputs"]["big.txt"], "b" * 30)
        self.assertEqual(s["inputs_truncated"], ["big.txt"])
        # a cut input is not a cut work file
        self.assertEqual(s["truncated"], [])

    def test_no_inputs_keeps_the_old_shape(self):
        old = {"prompt", "result_text", "branch", "commits", "files",
               "truncated", "omitted"}
        self.assertEqual(set(self.snap()), old)
        for none in (None, []):
            with self.subTest(inputs=none):
                self.assertEqual(set(self.snap(inputs=none)), old)

    def test_write_and_path_beside_the_trace(self):
        trace = self.repo / "traces" / "c1-20261119T000000Z-1.jsonl"
        trace.parent.mkdir()
        path = snapshot.snapshot_path(trace)
        self.assertEqual(path, trace.with_name(
            "c1-20261119T000000Z-1.snapshot.json"))
        snapshot.write_snapshot(path, self.snap())
        self.assertEqual(json.loads(path.read_text())["prompt"], "do it")


if __name__ == "__main__":
    unittest.main()
