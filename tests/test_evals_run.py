"""Runner tests with a FAKE claude executable (no model calls, no network)."""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evals import checks, record, run, snapshot  # noqa: E402

FAKE = '''#!{python}
import json, os, subprocess, sys, time
from pathlib import Path
LIMIT_RESULT = {{"type": "result", "subtype": "success", "is_error": True,
                 "api_error_status": 429, "api_error_type": "rate_limit_error",
                 "api_error": "usage_limit_reached",
                 "result": "You've hit your 5-hour limit \u00b7 resets 1:10pm "
                           "(Europe/Madrid)"}}
if "--safe-mode" in sys.argv:  # a judge call
    if os.environ.get("FAKE_JUDGE_LIMIT"):
        print(json.dumps(LIMIT_RESULT))
        sys.exit(1)
    Path(os.environ["FAKE_OUT"] + ".judge").write_text(json.dumps(
        {{"argv": sys.argv[1:], "stdin": sys.stdin.read(),
          "no_memory": os.environ.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY")}}))
    print(json.dumps({{"type": "result", "is_error": False,
                       "total_cost_usd": 0.01, "result": os.environ.get(
        "FAKE_JUDGE_REPLY") or json.dumps(
        {{"goal": {{"score": 4, "reason": "ok"}},
          "plan": {{"score": 3, "reason": "thin"}}}})}}))
    sys.exit(0)
count = Path(os.environ["FAKE_OUT"] + ".count")
calls = int(count.read_text() or 0) + 1 if count.exists() else 1
count.write_text(str(calls))
if os.environ.get("FAKE_LIMIT_ON") == str(calls):
    print(json.dumps(LIMIT_RESULT))
    sys.exit(1)
if os.environ.get("FAKE_EXIT_ON") == str(calls):
    print("boom", file=sys.stderr)
    sys.exit(1)
Path(os.environ["FAKE_OUT"]).write_text(json.dumps(
    {{"argv": sys.argv[1:], "cwd": os.getcwd(), "stdin": sys.stdin.read(),
      "no_memory": os.environ.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY")}}))
if os.environ.get("FAKE_MODE") == "hang":
    time.sleep(30)
def git(*a):
    subprocess.run(["git", *a], check=True, capture_output=True)
print(json.dumps({{"type": "system", "subtype": "init", "model": "fake-model",
                   "claude_code_version": "0.0.0"}}))
git("checkout", "-q", "-b", "feature/x")
d = Path("docs/10_features/2026_11_18_x")
d.mkdir(parents=True)
(d / "grill.md").write_text("g\\n")
(d / "spec.md").write_text("s\\n")
git("add", ".")
git("commit", "-q", "-m", "docs: add spec")
if os.environ.get("FAKE_READ_SKILL"):  # a read the skills hook let through
    print(json.dumps({{"type": "assistant", "message": {{"content": [
        {{"type": "tool_use", "name": "Bash", "id": "r1",
          "input": {{"command": "cat ~/.claude/ski''lls/x/SKILL.md"}}}}]}}}}))
if os.environ.get("FAKE_MODE") == "linger-busy":  # an agent still runs
    print(json.dumps({{"type": "system", "subtype": "background_tasks_changed",
                       "tasks": [{{"task_id": "a1", "task_type": "local_agent"}}]}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                   "result": "all done", "total_cost_usd": 0.5, "duration_ms": 10, "num_turns": 3,
                   "permission_denials": []}}))
if os.environ.get("FAKE_MODE") in ("linger", "linger-busy"):
    # Like a pending ScheduleWakeup: the reply is final, the process stays.
    sys.stdout.flush()
    time.sleep(30)
'''


class PrepareFixtureTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.src = self.tmp / "src"
        self.src.mkdir()
        (self.src / "a.txt").write_text("a\n")
        self.dest = self.tmp / "dest"

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.dest), *args],
                              capture_output=True, text=True).stdout.strip()

    def test_plain_fixture_is_one_commit_on_main(self):
        run.prepare_fixture(self.src, self.dest)
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")

    def test_setup_script_runs_in_the_copy_after_the_first_commit(self):
        (self.src / "setup.sh").write_text(
            "set -e\ngit checkout -q -b feature/x\necho b > b.txt\n"
            "git add -A\ngit commit -q -m 'feat: b'\n")
        run.prepare_fixture(self.src, self.dest)
        self.assertEqual(self.git("branch", "--show-current"), "feature/x")
        self.assertEqual(self.git("rev-list", "--count", "main"), "1")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "2")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_setup_script_runs_with_a_relative_source_path(self):
        (self.src / "setup.sh").write_text("touch ran.txt\n")
        cwd = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, cwd)
        run.prepare_fixture(Path("src"), self.dest)
        self.assertTrue((self.dest / "ran.txt").exists())

    def test_setup_script_is_not_copied(self):
        (self.src / "setup.sh").write_text("true\n")
        run.prepare_fixture(self.src, self.dest)
        self.assertFalse((self.dest / "setup.sh").exists())

    def test_run_setup_false_skips_the_setup_script(self):
        (self.src / "setup.sh").write_text(
            "touch marker.txt\ngit checkout -q -b feature/x\n")
        run.prepare_fixture(self.src, self.dest, run_setup=False)
        self.assertFalse((self.dest / "marker.txt").exists())
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")

    def test_big_app_without_setup_has_no_waitlist(self):
        run.prepare_fixture(ROOT / "evals" / "fixtures" / "big-app",
                            self.dest, run_setup=False)
        self.assertEqual(self.git("branch", "--show-current"), "main")
        self.assertNotIn("feature/plot-waitlist", self.git("branch"))
        self.assertFalse((self.dest / "docs" / "10_features"
                          / "2026_11_10_plot_waitlist").exists())
        self.assertEqual(self.git("grep", "-l", "Plot waitlist"), "")

    def test_failing_setup_script_raises(self):
        (self.src / "setup.sh").write_text("exit 3\n")
        with self.assertRaises(subprocess.CalledProcessError):
            run.prepare_fixture(self.src, self.dest)


class RunnerTest(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.repo = self.tmp / "repo"
        skill = self.repo / "my-skill"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: my-skill\nversion: 1.2.3\n---\nbody\n")
        self.evals = self.tmp / "evals"
        fx = self.evals / "fixtures" / "fx" / "docs" / "10_features" / "archived"
        fx.mkdir(parents=True)
        (fx / ".gitkeep").write_text("")
        (self.evals / "fixtures" / "fx" / "app.py").write_text("print(1)\n")
        # A decoy dir named like the suite: using the suite name as the skill
        # directory would pick this one up instead of my-skill.
        decoy = self.repo / "my-suite"
        decoy.mkdir()
        (decoy / "SKILL.md").write_text("---\nname: decoy\nversion: 9.9.9\n---\n")
        cases = self.evals / "cases" / "my-suite"
        cases.mkdir(parents=True)
        (cases / "suite.json").write_text(json.dumps(
            {"skill": "my-skill", "fixture": "fx",
             "cases": [{"id": "c1", "prompt": "/my-skill do it"}]}))
        self.fake = self.tmp / "claude"
        self.fake.write_text(FAKE.format(python=sys.executable))
        self.fake.chmod(0o755)
        self.out = self.tmp / "fake_out.json"
        env = {"EVALS_CLAUDE_BIN": str(self.fake), "FAKE_OUT": str(self.out)}
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("CLAUDE_CODE_DISABLE_AUTO_MEMORY", None)

    def cli(self, *args):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run.main(list(args), evals_dir=self.evals, repo_root=self.repo)
        return buf.getvalue()

    def results(self):
        path = self.evals / "results" / "my-suite.jsonl"
        return [json.loads(x) for x in path.read_text().splitlines()]

    def test_run_records_a_passing_trial(self):
        self.cli("run", "my-suite", "--model", "m", "--max-budget-usd", "2",
                 "--timeout", "30")
        (rec,) = self.results()
        self.assertTrue(rec["passed"], rec["checks"])
        self.assertIsNone(rec["error"])
        self.assertEqual(rec["skill_version"], "1.2.3")
        self.assertEqual(rec["skill_ref"], "working-tree")
        self.assertEqual(rec["model"], "fake-model")
        self.assertEqual((rec["case_id"], rec["trial"]), ("c1", 1))
        self.assertTrue((self.evals.parent / rec["trace_path"]).is_file())
        self.assertIn("my-suite", rec["trace_path"])

    def test_trace_path_is_relative_to_the_repo_root(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertFalse(rec["trace_path"].startswith("/"), rec["trace_path"])
        self.assertTrue(rec["trace_path"].startswith("evals/traces/my-suite/"),
                        rec["trace_path"])
        self.assertTrue((self.evals.parent / rec["trace_path"]).is_file())

    def test_record_uses_the_skill_named_in_the_suite(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        skill_dir = self.repo / "my-skill"
        self.assertEqual(rec["skill"], "my-skill")
        self.assertEqual(rec["skill_version"], "1.2.3")
        self.assertEqual(rec["skill_hash"], record.skill_hash(skill_dir))

    def test_missing_skill_dir_records_an_error_instead_of_crashing(self):
        shutil.rmtree(self.repo / "my-skill")
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertFalse(rec["passed"])
        self.assertEqual(rec["checks"], {})
        self.assertIn("my-skill", rec["error"])
        self.assertTrue((self.evals.parent / rec["trace_path"]).is_file())

    def write_suite(self, suite):
        (self.evals / "cases" / "my-suite" / "suite.json").write_text(
            json.dumps(suite))

    def test_suite_checks_select_what_runs(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "checks": ["tree_clean", "result_success"],
                          "cases": [{"id": "c1", "prompt": "/my-skill do it"}]})
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(set(rec["checks"]), {"tree_clean", "result_success"})

    def test_case_checks_override_the_suite(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "checks": ["tree_clean"],
                          "cases": [{"id": "c1", "prompt": "/my-skill do it",
                                     "checks": ["result_success"]}]})
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(set(rec["checks"]), {"result_success"})

    def test_case_fixture_overrides_the_suite(self):
        other = self.evals / "fixtures" / "other"
        other.mkdir()
        (other / "marker.txt").write_text("m\n")
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": [{"id": "c1", "prompt": "/my-skill do it",
                                     "fixture": "other"}]})
        with mock.patch.object(run, "prepare_fixture",
                               wraps=run.prepare_fixture) as prep:
            self.cli("run", "my-suite")
        self.assertEqual(prep.call_args.args[0].name, "other")

    def test_suite_without_fixture_works_when_the_case_has_one(self):
        self.write_suite({"skill": "my-skill",
                          "cases": [{"id": "c1", "prompt": "/my-skill do it",
                                     "fixture": "fx"}]})
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["case_id"], "c1")

    def test_case_without_fixture_uses_the_suite_fixture(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": [{"id": "c1", "prompt": "/my-skill do it"}]})
        with mock.patch.object(run, "prepare_fixture",
                               wraps=run.prepare_fixture) as prep:
            self.cli("run", "my-suite")
        self.assertEqual(prep.call_args.args[0].name, "fx")

    def test_claude_invocation(self):
        self.cli("run", "my-suite", "--model", "m", "--max-budget-usd", "2")
        seen = json.loads(self.out.read_text())
        argv = seen["argv"]
        self.assertEqual(argv[:2], ["-p", "/my-skill do it"])
        self.assertIn("stream-json", argv)
        self.assertIn("--verbose", argv)
        self.assertEqual(argv[argv.index("--permission-mode") + 1],
                         "acceptEdits")
        self.assertEqual(argv[argv.index("--max-budget-usd") + 1], "2")
        self.assertEqual(argv[argv.index("--model") + 1], "m")
        allowed = argv[argv.index("--allowed-tools") + 1]
        self.assertIn("Bash", allowed.split())
        self.assertNotIn("--dangerously-skip-permissions", argv)
        self.assertNotIn("bypassPermissions", argv)
        self.assertEqual(seen["stdin"], "")
        self.assertNotEqual(Path(seen["cwd"]).resolve(),
                            (self.evals / "fixtures" / "fx").resolve())

    def test_claude_runs_without_auto_memory(self):
        # Auto memory lives outside the fixture (~/.claude/projects/...), so
        # it would carry facts between phases, trials and conditions.
        self.write_rubric()
        self.cli("run", "my-suite", "--judge")
        self.assertEqual(json.loads(self.out.read_text())["no_memory"], "1")
        self.assertEqual(json.loads(Path(str(self.out) + ".judge")
                                    .read_text())["no_memory"], "1")

    def permission_hook(self, argv):
        """The one PermissionRequest hook passed with --settings."""
        settings = json.loads(argv[argv.index("--settings") + 1])
        (entry,) = settings["hooks"]["PermissionRequest"]
        (hook,) = entry["hooks"]
        self.assertEqual(hook["type"], "command")
        return entry["matcher"], hook["command"]

    def ask_hook(self, command, cwd, tool, path):
        r = subprocess.run(command, shell=True, capture_output=True, text=True,
                           input=json.dumps({
                               "hook_event_name": "PermissionRequest",
                               "cwd": cwd, "tool_name": tool,
                               "tool_input": {"file_path": path}}))
        self.assertEqual(r.returncode, 0, r.stderr)
        return (json.loads(r.stdout)["hookSpecificOutput"]["decision"]
                ["behavior"] if r.stdout.strip() else None)

    def test_suite_allow_writes_installs_a_narrow_permission_hook(self):
        # Writes under .claude/ are protected paths: acceptEdits and allow
        # rules do not cover them, and -p denies the prompt. A
        # PermissionRequest hook answers that prompt for the named paths
        # only; every other prompt is still denied (and recorded).
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "allow_writes": [".claude/handoff.md"],
                          "cases": [{"id": "c1", "prompt": "/my-skill do it"}]})
        self.cli("run", "my-suite")
        seen = json.loads(self.out.read_text())
        argv, cwd = seen["argv"], seen["cwd"]
        self.assertEqual(argv[argv.index("--permission-mode") + 1],
                         "acceptEdits")
        self.assertNotIn("bypassPermissions", argv)
        self.assertNotIn("--dangerously-skip-permissions", argv)
        matcher, command = self.permission_hook(argv)
        self.assertEqual(matcher, "Write|Edit|Bash")
        self.assertEqual(self.ask_hook(command, cwd, "Write",
                                       f"{cwd}/.claude/handoff.md"), "allow")
        self.assertEqual(self.ask_hook(command, cwd, "Edit",
                                       ".claude/handoff.md"), "allow")
        self.assertIsNone(self.ask_hook(command, cwd, "Write",
                                        f"{cwd}/.claude/settings.json"))

    def pre_tool_hook(self, argv):
        settings = json.loads(argv[argv.index("--settings") + 1])
        (entry,) = settings["hooks"]["PreToolUse"]
        (hook,) = entry["hooks"]
        return entry["matcher"], hook["command"]

    def test_plain_condition_blocks_reading_the_skills_dir(self):
        # --disable-slash-commands does not stop the model from cat-ing the
        # SKILL.md itself, so a plain run gets a PreToolUse hook that denies
        # any tool call touching ~/.claude/skills.
        self.cli("run", "my-suite", "--baseline")
        argv = json.loads(self.out.read_text())["argv"]
        matcher, command = self.pre_tool_hook(argv)
        # every tool that can read a path must reach the hook
        for tool in ("Bash", "Read", "Glob", "Grep"):
            self.assertIn(tool, matcher.split("|"))
        def ask(tool, **tool_input):
            r = subprocess.run(command, shell=True, capture_output=True,
                               text=True, input=json.dumps({
                                   "hook_event_name": "PreToolUse",
                                   "cwd": "/tmp", "tool_name": tool,
                                   "tool_input": tool_input}))
            self.assertEqual(r.returncode, 0, r.stderr)
            return (json.loads(r.stdout)["hookSpecificOutput"]
                    ["permissionDecision"] if r.stdout.strip() else None)
        self.assertEqual(ask("Bash", command="cat ~/.claude/skills/x/SKILL.md"),
                         "deny")
        self.assertIsNone(ask("Bash", command="git status"))

    def test_skill_condition_has_no_pre_tool_hook(self):
        self.cli("run", "my-suite")
        self.assertNotIn("--settings", json.loads(self.out.read_text())["argv"])

    def test_plain_condition_with_allow_writes_keeps_both_hooks(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "allow_writes": [".claude/handoff.md"],
                          "cases": [{"id": "c1", "prompt": "/my-skill do it"}]})
        self.cli("run", "my-suite", "--baseline")
        argv = json.loads(self.out.read_text())["argv"]
        self.assertEqual(argv.count("--settings"), 1)
        self.permission_hook(argv)
        self.pre_tool_hook(argv)

    def test_no_permission_hook_without_allow_writes(self):
        self.cli("run", "my-suite")
        self.assertNotIn("--settings", json.loads(self.out.read_text())["argv"])

    def test_budget_cap_defaults_to_5_usd(self):
        self.cli("run", "my-suite")
        argv = json.loads(self.out.read_text())["argv"]
        self.assertEqual(argv[argv.index("--max-budget-usd") + 1], "5")

    def test_fixture_source_is_untouched(self):
        self.cli("run", "my-suite")
        fx = self.evals / "fixtures" / "fx"
        self.assertFalse((fx / ".git").exists())
        self.assertFalse((fx / "docs" / "10_features" / "2026_11_18_x").exists())

    def test_trials(self):
        self.cli("run", "my-suite", "--trials", "2")
        self.assertEqual([r["trial"] for r in self.results()], [1, 2])

    def test_case_flag_runs_only_the_named_cases(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx", "cases": [
            {"id": "c1", "prompt": "/my-skill do it"},
            {"id": "c2", "prompt": "/my-skill do it"},
            {"id": "c3", "prompt": "/my-skill do it"}]})
        self.cli("run", "my-suite", "--case", "c1", "--case", "c3")
        self.assertEqual([r["case_id"] for r in self.results()], ["c1", "c3"])

    def test_case_flag_rejects_an_unknown_case(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("run", "my-suite", "--case", "nope")
        self.assertIn("nope", str(cm.exception.code))

    def test_a_second_run_numbers_trials_after_the_stored_maximum(self):
        self.cli("run", "my-suite", "--trials", "2")
        self.cli("run", "my-suite", "--trials", "2")
        self.assertEqual([r["trial"] for r in self.results()], [1, 2, 3, 4])

    def test_trial_numbers_are_per_suite_hash_case_and_condition(self):
        self.cli("run", "my-suite", "--trials", "2")
        self.cli("run", "my-suite", "--baseline")
        self.write_suite({"skill": "my-skill", "fixture": "fx", "cases": [
            {"id": "c1", "prompt": "/my-skill do it"},
            {"id": "c2", "prompt": "/my-skill do it"}]})
        self.cli("run", "my-suite")
        got = [(r["case_id"], r["condition"], r["trial"])
               for r in self.results()]
        self.assertEqual(got, [("c1", "skill", 1), ("c1", "skill", 2),
                               ("c1", "baseline", 1), ("c1", "skill", 1),
                               ("c2", "skill", 1)])

    def test_timeout_is_recorded_as_error(self):
        with mock.patch.dict(os.environ, {"FAKE_MODE": "hang"}):
            self.cli("run", "my-suite", "--timeout", "1")
        (rec,) = self.results()
        self.assertFalse(rec["passed"])
        self.assertIn("timeout", rec["error"])

    def test_process_that_lingers_after_its_final_result_is_stopped(self):
        # A pending ScheduleWakeup keeps `claude -p` alive after the last
        # result, with no agent left (traces models-...182855Z-3, parallel-
        # ...184356Z-1). The trial is complete: stop the process, no error.
        start = time.monotonic()
        with mock.patch.dict(os.environ, {"FAKE_MODE": "linger"}), \
                mock.patch.object(run, "SETTLE_SECONDS", 1, create=True):
            self.cli("run", "my-suite", "--timeout", "20")
        self.assertLess(time.monotonic() - start, 10)
        (rec,) = self.results()
        self.assertIsNone(rec["error"])
        self.assertTrue(rec["passed"])

    def test_lingering_process_with_an_agent_still_running_times_out(self):
        with mock.patch.dict(os.environ, {"FAKE_MODE": "linger-busy"}), \
                mock.patch.object(run, "SETTLE_SECONDS", 1, create=True):
            self.cli("run", "my-suite", "--timeout", "3")
        (rec,) = self.results()
        self.assertIn("timeout after 3s", rec["error"])

    def test_usage_limit_stops_the_batch_without_writing_that_trial(self):
        with mock.patch.dict(os.environ, {"FAKE_LIMIT_ON": "2"}):
            with self.assertRaises(SystemExit) as cm:
                self.cli("run", "my-suite", "--trials", "3")
        self.assertNotEqual(cm.exception.code, 0)
        msg = str(cm.exception)
        self.assertIn("usage limit reached", msg)
        self.assertIn("resets 1:10pm", msg)
        self.assertIn("trial 2", msg)
        self.assertEqual([r["trial"] for r in self.results()], [1])
        self.assertEqual(self.out.with_name("fake_out.json.count").read_text(),
                         "2")  # trial 3 never ran

    def test_ordinary_exit_1_is_still_recorded_and_the_batch_goes_on(self):
        # characterization: passes before the fix
        with mock.patch.dict(os.environ, {"FAKE_EXIT_ON": "2"}):
            self.cli("run", "my-suite", "--trials", "3")
        recs = self.results()
        self.assertEqual([r["trial"] for r in recs], [1, 2, 3])
        self.assertIn("claude exited 1", recs[1]["error"])
        self.assertIsNone(recs[2]["error"])

    def test_snapshot_failure_is_recorded_and_the_checks_still_run(self):
        with mock.patch.object(snapshot, "take_snapshot",
                               side_effect=OSError("disk full")):
            self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertIn("snapshot failed", rec["error"])
        self.assertIn("disk full", rec["error"])
        self.assertTrue(all(rec["checks"].values()), rec["checks"])
        self.assertFalse(rec["passed"])

    def test_checks_failure_is_recorded_after_the_snapshot(self):
        with mock.patch.object(run, "run_checks",
                               side_effect=RuntimeError("bad check")):
            self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertIn("checks failed", rec["error"])
        self.assertIn("bad check", rec["error"])
        self.assertEqual(rec["checks"], {})
        self.assertFalse(rec["passed"])
        self.assertTrue(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).is_file())

    def test_other_skill_ref_is_not_supported(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("run", "my-suite", "--skill-ref", "v1")
        self.assertIn("not supported yet", str(cm.exception))
        self.assertFalse((self.evals / "results").exists())

    def test_snapshot_is_saved_beside_the_trace(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        path = snapshot.snapshot_path(self.evals.parent / rec["trace_path"])
        snap = json.loads(path.read_text())
        self.assertEqual(snap["result_text"], "all done")
        self.assertEqual(snap["branch"], "feature/x")
        self.assertEqual(snap["commits"], ["docs: add spec"])
        self.assertEqual(set(snap["files"]),
                         {"docs/10_features/2026_11_18_x/grill.md",
                          "docs/10_features/2026_11_18_x/spec.md"})

    def test_case_judge_inputs_are_saved_in_the_snapshot(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": [{"id": "c1", "prompt": "/my-skill do it",
                                     "judge_inputs": ["app.py"]}]})
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertEqual(snap["inputs"], {"app.py": "print(1)\n"})

    def test_case_without_judge_inputs_saves_none(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertNotIn("inputs", snap)

    def test_case_fixture_setup_false_skips_the_setup_script(self):
        fx = self.evals / "fixtures" / "fx"
        (fx / "setup.sh").write_text("touch from_setup.txt\n")
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": [{"id": "c1", "prompt": "do it",
                                     "fixture_setup": False}]})
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertNotIn("from_setup.txt", snap["files"])

    def test_case_without_fixture_setup_runs_the_setup_script(self):
        fx = self.evals / "fixtures" / "fx"
        (fx / "setup.sh").write_text("touch from_setup.txt\n")
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertIn("from_setup.txt", snap["files"])

    def test_checks_run_after_the_snapshot(self):
        # a fact (like the visible suite) may write files into the repo; the
        # snapshot must show what the agent left, not what the checks left
        def scribble(repo, base, trace, fact):
            (Path(repo) / "left_by_check.txt").write_text("x\n")
            return True
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": [{"id": "c1", "prompt": "/my-skill do it",
                                     "facts": [{"id": "s", "kind": "scribble"}]}]})
        with mock.patch.dict(checks.FACT_KINDS, {"scribble": scribble}):
            self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertTrue(rec["checks"]["s"])
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertNotIn("left_by_check.txt", snap["files"])
        self.assertIn("docs/10_features/2026_11_18_x/spec.md", snap["files"])

    def hidden_case(self):
        hidden = self.evals / "cases" / "my-suite" / "hidden" / "c1"
        hidden.mkdir(parents=True)
        (hidden / "test_h.py").write_text(
            "import os\nimport unittest\n\n\nclass H(unittest.TestCase):\n"
            "    def test_app_is_there(self):\n"
            "        self.assertTrue(os.path.exists('app.py'))\n")
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": [{"id": "c1", "prompt": "/my-skill do it",
                                     "facts": [{"id": "hidden",
                                                "kind": "hidden_tests",
                                                "dir": "hidden/c1"}]}]})
        return hidden

    def observed_case(self):
        self.write_suite({"skill": "my-skill", "fixture": "fx", "cases": [{
            "id": "c1", "prompt": "/my-skill do it",
            "checks": ["result_success"],
            "observe": [{"id": "never", "kind": "matches", "glob": "*.nope",
                         "pattern": "."},
                        {"id": "committed", "kind": "check",
                         "name": "tree_clean"}]}]})

    def test_observed_is_on_the_record_and_never_fails_the_trial(self):
        self.observed_case()
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["observed"], {"never": False, "committed": True})
        self.assertEqual(set(rec["checks"]), {"result_success"})
        self.assertTrue(rec["passed"], rec)

    def test_no_observed_key_without_observe(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertNotIn("observed", rec)

    def test_hidden_dir_is_resolved_against_the_suite_folder(self):
        self.hidden_case()
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertTrue(rec["checks"]["hidden:H.test_app_is_there"], rec)
        self.assertTrue(rec["passed"], rec)

    def test_report_shows_the_decisions_of_the_suite_cases(self):
        self.hidden_case()
        suite = json.loads((self.evals / "cases" / "my-suite"
                            / "suite.json").read_text())
        suite["cases"][0]["decisions"] = [
            {"id": "app", "text": "t", "tests": ["hidden:H.test_app_is_there"]}]
        self.write_suite(suite)
        self.cli("run", "my-suite")
        out = self.cli("report", "my-suite")
        self.assertIn("end-to-end per case and condition", out)
        self.assertIn("decisions: dictated", out)
        self.assertRegex(out, r"c1\s+app\s+1/1")

    OPEN = [{"id": "gap", "text": "What a gap does", "open": True},
            {"id": "dictated", "text": "d", "tests": ["hidden:H.x"]}]
    LABELS = json.dumps({"gap": {"label": "silent", "reason": "no word"}})

    def decisions_suite(self, second_case=False):
        cases = [{"id": "c1", "prompt": "/my-skill do it",
                  "decisions": self.OPEN}]
        if second_case:
            cases.append({"id": "c2", "prompt": "/my-skill do it"})
        self.write_suite({"skill": "my-skill", "fixture": "fx",
                          "cases": cases})

    def test_decisions_command_labels_each_unlabelled_trial_once(self):
        self.decisions_suite(second_case=True)
        self.cli("run", "my-suite", "--trials", "2")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_REPLY": self.LABELS}):
            out = self.cli("decisions", "my-suite")
            self.cli("decisions", "my-suite")  # nothing left to label
        recs = self.results()
        trials = [r for r in recs if "kind" not in r]
        labelled = [r for r in recs if r.get("kind") == "decisions"]
        # c1 has open decisions, c2 has none: one line per c1 trial
        self.assertEqual(sorted(r["trace_path"] for r in labelled),
                         sorted(r["trace_path"] for r in trials
                                if r["case_id"] == "c1"))
        self.assertEqual(len(labelled), 2)
        self.assertEqual(labelled[0]["decisions"]["gap"]["label"], "silent")
        self.assertEqual(labelled[0]["judge_model"], "opus")
        self.assertEqual(self.judge_argv()[
            self.judge_argv().index("--model") + 1], "opus")
        self.assertIn("c1 trial 1", out)
        self.assertNotIn("c2", out)

    def test_decisions_model_flag_and_rejudge_with_another_model(self):
        self.decisions_suite()
        self.cli("run", "my-suite")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_REPLY": self.LABELS}):
            self.cli("decisions", "my-suite")
            self.cli("decisions", "my-suite", "--judge-model", "sonnet")
        self.assertEqual([r["judge_model"] for r in self.results()
                          if r.get("kind") == "decisions"],
                         ["opus", "sonnet"])

    def test_decisions_usage_limit_writes_no_error_line_and_stops(self):
        self.decisions_suite()
        self.cli("run", "my-suite", "--trials", "2")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_LIMIT": "1"}):
            with self.assertRaises(SystemExit) as cm:
                self.cli("decisions", "my-suite")
        self.assertIn("resets 1:10pm", str(cm.exception))
        self.assertEqual([r.get("kind") for r in self.results()],
                         [None, None])

    KEY = [{"id": "dup", "kind": "trap", "text": "Two entries share a name"},
           {"id": "fmt", "kind": "settled", "text": "The format is plain"}]
    RECALL = json.dumps({"dup": {"label": "named", "reason": "r"},
                         "fmt": {"label": "asked", "reason": "r"}})

    def recall_suite(self, key=None):
        self.write_suite({"skill": "my-skill", "fixture": "fx", "cases": [
            {"id": "c1", "prompt": "/my-skill do it",
             "key": key or self.KEY},
            {"id": "c2", "prompt": "/my-skill do it"}]})

    def recalls(self):
        return [r for r in self.results() if r.get("kind") == "recall"]

    def test_recall_command_labels_each_unlabelled_trial_once(self):
        self.recall_suite()
        self.cli("run", "my-suite", "--trials", "2")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_REPLY": self.RECALL}):
            out = self.cli("recall", "my-suite")
            self.cli("recall", "my-suite")  # nothing left to label
        trials = [r for r in self.results() if "kind" not in r]
        lines = self.recalls()
        self.assertEqual(sorted(r["trace_path"] for r in lines),
                         sorted(r["trace_path"] for r in trials
                                if r["case_id"] == "c1"))
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["labels"]["fmt"]["label"], "asked")
        self.assertEqual(lines[0]["judge_model"], "opus")
        self.assertEqual(lines[0]["key_hash"], run.judge.key_hash(self.KEY))
        self.assertIn("c1 trial 1", out)
        self.assertNotIn("c2", out)

    def test_recall_relabels_when_the_key_changes(self):
        self.recall_suite()
        self.cli("run", "my-suite")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_REPLY": self.RECALL}):
            self.cli("recall", "my-suite")
            self.recall_suite(key=[dict(self.KEY[0], text="new text"),
                                   self.KEY[1]])
            self.cli("recall", "my-suite")
        self.assertEqual(len(self.recalls()), 2)

    def test_recall_usage_limit_writes_no_line_and_stops(self):
        self.recall_suite()
        self.cli("run", "my-suite", "--trials", "2")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_LIMIT": "1"}):
            with self.assertRaises(SystemExit) as cm:
                self.cli("recall", "my-suite")
        self.assertIn("resets 1:10pm", str(cm.exception))
        self.assertEqual(self.recalls(), [])

    def test_judge_usage_limit_writes_no_error_line_and_stops(self):
        self.write_rubric()
        self.cli("run", "my-suite", "--trials", "2")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_LIMIT": "1"}):
            with self.assertRaises(SystemExit) as cm:
                self.cli("judge", "my-suite")
        self.assertIn("resets 1:10pm", str(cm.exception))
        self.assertEqual([r.get("kind") for r in self.results()],
                         [None, None])

    def test_run_with_judge_usage_limit_keeps_the_trial_row_only(self):
        self.write_rubric()
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_LIMIT": "1"}):
            with self.assertRaises(SystemExit):
                self.cli("run", "my-suite", "--judge", "--trials", "2")
        (rec,) = self.results()
        self.assertNotIn("kind", rec)

    def test_decisions_command_skips_trials_without_a_snapshot(self):
        self.decisions_suite()
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snapshot.snapshot_path(self.evals.parent / rec["trace_path"]).unlink()
        out = self.cli("decisions", "my-suite")
        self.assertIn("no snapshot", out)
        self.assertEqual(len(self.results()), 1)

    def test_decisions_judge_prompt_is_the_task_and_the_open_decisions(self):
        self.decisions_suite()
        self.cli("run", "my-suite")
        with mock.patch.dict(os.environ, {"FAKE_JUDGE_REPLY": self.LABELS}):
            self.cli("decisions", "my-suite")
        stdin = json.loads(Path(str(self.out) + ".judge").read_text())["stdin"]
        self.assertIn("What a gap does", stdin)
        self.assertNotIn("hidden:H.x", stdin)

    def test_hidden_hash_is_on_the_record(self):
        hidden = self.hidden_case()
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["hidden_hash"], record.skill_hash(hidden))

    def test_no_hidden_hash_without_hidden_tests(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertNotIn("hidden_hash", rec)

    def test_strip_skill_removes_the_leading_slash_command(self):
        self.assertEqual(run.strip_skill("/my-skill do it\n\nmore", "my-skill"),
                         "do it\n\nmore")
        self.assertEqual(run.strip_skill("/my-skill\n\ndo it", "my-skill"),
                         "do it")
        # a prompt without the slash command is returned as it is
        self.assertEqual(run.strip_skill("do it", "my-skill"), "do it")
        self.assertEqual(run.strip_skill("/my-skillful do it", "my-skill"),
                         "/my-skillful do it")

    def test_baseline_drops_the_skill_and_slash_commands(self):
        self.cli("run", "my-suite", "--baseline")
        argv = json.loads(self.out.read_text())["argv"]
        self.assertEqual(argv[:2], ["-p", "do it"])
        self.assertIn("--disable-slash-commands", argv)
        (rec,) = self.results()
        self.assertEqual(rec["condition"], "baseline")
        self.assertEqual(rec["isolation"], "skills-blocked")

    def test_plain_row_records_whether_its_trace_read_a_skill(self):
        self.cli("run", "my-suite", "--baseline")
        with mock.patch.dict(os.environ, {"FAKE_READ_SKILL": "1"}):
            self.cli("run", "my-suite", "--baseline")
            self.cli("run", "my-suite")
        clean, leaked, skill = self.results()
        self.assertIs(clean["skill_read"], False)
        self.assertIs(leaked["skill_read"], True)
        self.assertNotIn("skill_read", skill)

    def test_skill_condition_keeps_the_slash_command(self):
        self.cli("run", "my-suite")
        argv = json.loads(self.out.read_text())["argv"]
        self.assertEqual(argv[:2], ["-p", "/my-skill do it"])
        self.assertNotIn("--disable-slash-commands", argv)
        (rec,) = self.results()
        self.assertEqual(rec["condition"], "skill")
        self.assertNotIn("isolation", rec)

    def test_snapshot_prompt_hides_the_condition(self):
        self.cli("run", "my-suite")
        self.cli("run", "my-suite", "--baseline")
        prompts = {json.loads(snapshot.snapshot_path(
            self.evals.parent / r["trace_path"]).read_text())["prompt"]
            for r in self.results()}
        self.assertEqual(prompts, {"do it"})

    def write_rubric(self):
        (self.evals / "cases" / "my-suite" / "rubric.json").write_text(
            json.dumps({"criteria": [{"id": "goal", "text": "g"},
                                     {"id": "plan", "text": "p"}]}))

    def judge_argv(self):
        return json.loads(Path(str(self.out) + ".judge").read_text())["argv"]

    def test_run_with_judge_appends_a_judge_line(self):
        self.write_rubric()
        out = self.cli("run", "my-suite", "--judge")
        trial, judged = self.results()
        self.assertNotIn("kind", trial)
        self.assertEqual(judged["kind"], "judge")
        self.assertEqual(judged["trace_path"], trial["trace_path"])
        self.assertEqual(judged["judge"]["goal"]["score"], 4)
        self.assertEqual(judged["judge_model"], "haiku")
        self.assertEqual(self.judge_argv()[
            self.judge_argv().index("--model") + 1], "haiku")
        self.assertIn("judge 3.50", out)

    def test_judge_model_flag(self):
        self.write_rubric()
        self.cli("run", "my-suite", "--judge", "--judge-model", "sonnet")
        self.assertEqual(self.results()[1]["judge_model"], "sonnet")
        self.assertEqual(self.judge_argv()[
            self.judge_argv().index("--model") + 1], "sonnet")

    def test_run_without_judge_makes_no_judge_call(self):
        self.write_rubric()
        self.cli("run", "my-suite")
        self.assertEqual(len(self.results()), 1)
        self.assertFalse(Path(str(self.out) + ".judge").exists())

    def test_judge_needs_a_rubric_before_any_trial_runs(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("run", "my-suite", "--judge")
        self.assertIn("rubric", str(cm.exception))
        self.assertFalse(self.out.exists())
        with self.assertRaises(SystemExit):
            self.cli("judge", "my-suite")

    def test_judge_command_scores_stored_snapshots_once(self):
        self.write_rubric()
        self.cli("run", "my-suite", "--trials", "2")
        out = self.cli("judge", "my-suite", "--judge-model", "sonnet")
        recs = self.results()
        judged = [r for r in recs if r.get("kind") == "judge"]
        self.assertEqual(sorted(r["trace_path"] for r in judged),
                         sorted(r["trace_path"] for r in recs[:2]))
        self.assertEqual({r["judge_model"] for r in judged}, {"sonnet"})
        self.assertIn("judge 3.50", out)
        self.cli("judge", "my-suite", "--judge-model", "sonnet")
        self.assertEqual(len(self.results()), 4)

    def test_judge_command_rejudges_with_a_different_model(self):
        self.write_rubric()
        self.cli("run", "my-suite")
        self.cli("judge", "my-suite", "--judge-model", "sonnet")
        self.cli("judge", "my-suite", "--judge-model", "haiku")
        judged = [r for r in self.results() if r.get("kind") == "judge"]
        self.assertEqual([r["judge_model"] for r in judged],
                         ["sonnet", "haiku"])

    def test_judge_and_decisions_hide_installed_files_of_hermetic_rows(self):
        # an old hermetic row whose snapshot still holds the installed skill
        self.write_rubric()
        self.decisions_suite()
        self.cli("run", "my-suite")
        path = self.evals / "results" / "my-suite.jsonl"
        (rec,) = self.results()
        path.write_text(json.dumps(dict(rec, isolation="project-sources"))
                        + "\n")
        snap_path = snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"])
        snap = json.loads(snap_path.read_text())
        snap["files"][".claude/skills/my-skill/SKILL.md"] = "skill text"
        snapshot.write_snapshot(snap_path, snap)
        for cmd, reply in (("judge", None), ("decisions", self.LABELS)):
            with self.subTest(cmd), mock.patch.dict(
                    os.environ, {"FAKE_JUDGE_REPLY": reply or ""}):
                self.cli(cmd, "my-suite")
                stdin = json.loads(
                    Path(str(self.out) + ".judge").read_text())["stdin"]
                self.assertIn("docs/10_features/2026_11_18_x/spec.md", stdin)
                self.assertNotIn(".claude/skills", stdin)

    def test_judge_command_skips_trials_without_a_snapshot(self):
        self.write_rubric()
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snapshot.snapshot_path(self.evals.parent / rec["trace_path"]).unlink()
        out = self.cli("judge", "my-suite")
        self.assertIn("no snapshot", out)
        self.assertEqual(len(self.results()), 1)

    def test_report_ignores_judge_lines_in_the_pass_fail_table(self):
        self.write_rubric()
        self.cli("run", "my-suite", "--judge")
        out = self.cli("report", "my-suite")
        self.assertIn("1/1", out)

    def test_report_prints_the_table(self):
        self.cli("run", "my-suite")
        out = self.cli("report", "my-suite")
        self.assertIn("c1", out)
        self.assertIn("1/1", out)

    def test_evals_dir_flag_moves_cases_fixtures_and_results(self):
        """A suite kept outside the repo: --evals-dir replaces the default
        evals dir for cases, fixtures, results and traces."""
        private = self.tmp / "private"
        shutil.copytree(self.evals, private)
        shutil.rmtree(self.evals / "cases")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run.main(["--evals-dir", str(private), "run", "my-suite"],
                     evals_dir=self.evals, repo_root=self.repo)
        self.assertIn("c1 trial 1: pass", buf.getvalue())
        self.assertTrue((private / "results" / "my-suite.jsonl").is_file())
        self.assertFalse((self.evals / "results").exists())


FAKE_TWO_PHASE = """#!{python}
import json, os, sys
from pathlib import Path
prompt = sys.argv[sys.argv.index("-p") + 1]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd(),
        "no_memory": os.environ.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY")}})
        + "\\n")
resume = "pick up" in prompt
if not resume and os.environ.get("FAKE_MODE") == "fail1":
    sys.exit(1)
if not resume and os.environ.get("FAKE_MODE") == "limit1":
    print(json.dumps({{"type": "result", "is_error": True,
                       "api_error_status": 429,
                       "api_error": "usage_limit_reached",
                       "result": "You've hit your 5-hour limit \u00b7 resets "
                                 "1:10pm (Europe/Madrid)"}}))
    sys.exit(1)
print(json.dumps({{"type": "system", "subtype": "init", "model": "fake-model",
                   "claude_code_version": "0.0.0"}}))
if resume:
    Path("worker").mkdir(exist_ok=True)
    Path("worker/promote.py").write_text("def promote_next():\\n    pass\\n")
    text = "saw notes" if Path(".notes.md").exists() else "cold"
    cost, turns, out = 0.5, 5, 100
else:
    Path(".notes.md").write_text("decided: worker\\n")
    text, cost, turns, out = "ready", 0.25, 2, 10
    print(json.dumps({{"type": "assistant", "message": {{"content": [
        {{"type": "tool_use", "name": "Skill", "input": {{"skill": "s"}}}}]}}}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                   "result": text, "total_cost_usd": cost, "duration_ms": 10,
                   "num_turns": turns, "permission_denials": [],
                   "modelUsage": {{"m": {{"inputTokens": 1, "outputTokens": out,
                       "cacheReadInputTokens": 1000,
                       "cacheCreationInputTokens": 0}}}}}}))
"""

TWO_PHASE_CASE = {
    "id": "resume", "prepare": "/my-skill I am about to clear, write it down",
    "prompt": "/my-skill new session, pick up where I left off",
    "checks": ["result_success"],
    "facts": [{"id": "next_step_done", "kind": "matches",
               "glob": "worker/*.py", "pattern": "^def promote_next"},
              {"id": "did_not_ask", "kind": "no_question"}]}


TEMPLATE_CASE = {
    "id": "tpl", "feature": "Add a {x} flag", "headless": "Never ask.",
    "prepare": "/my-skill {feature}\n\n{headless} Stop after the spec.",
    "prompt": "Implement it. {headless} Literal {x} stays.",
    "direct": "{feature}\n\n{headless}",
    "checks": ["result_success"]}
DIRECT = "Add a {x} flag\n\nNever ask."


class TwoPhaseRunnerTest(unittest.TestCase):
    """A case with "prepare" runs phase 1 (prepare) and phase 2 (prompt) as
    two separate claude calls in the same working copy."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.repo = self.tmp / "repo"
        skill = self.repo / "my-skill"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: my-skill\nversion: 1.2.3\n---\nbody\n")
        self.evals = self.tmp / "evals"
        fx = self.evals / "fixtures" / "fx"
        fx.mkdir(parents=True)
        (fx / "app.py").write_text("print(1)\n")
        cases = self.evals / "cases" / "my-suite"
        cases.mkdir(parents=True)
        (cases / "suite.json").write_text(json.dumps(
            {"skill": "my-skill", "fixture": "fx",
             "cases": [TWO_PHASE_CASE]}))
        fake = self.tmp / "claude"
        fake.write_text(FAKE_TWO_PHASE.format(python=sys.executable))
        fake.chmod(0o755)
        self.log = self.tmp / "calls.jsonl"
        p = mock.patch.dict(os.environ, {"EVALS_CLAUDE_BIN": str(fake),
                                         "FAKE_LOG": str(self.log)})
        p.start()
        self.addCleanup(p.stop)
        os.environ.pop("CLAUDE_CODE_DISABLE_AUTO_MEMORY", None)

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            run.main(list(args), evals_dir=self.evals, repo_root=self.repo)

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(x) for x in self.log.read_text().splitlines()]

    def results(self):
        path = self.evals / "results" / "my-suite.jsonl"
        return [json.loads(x) for x in path.read_text().splitlines()]

    def test_skill_runs_both_phases_in_the_same_copy(self):
        self.cli("run", "my-suite")
        first, second = self.calls()
        self.assertEqual(first["argv"][:2], ["-p", TWO_PHASE_CASE["prepare"]])
        self.assertEqual(second["argv"][:2], ["-p", TWO_PHASE_CASE["prompt"]])
        self.assertEqual(first["cwd"], second["cwd"])
        for call in (first, second):
            self.assertNotIn("--disable-slash-commands", call["argv"])
            self.assertNotIn("--continue", call["argv"])
            self.assertNotIn("--resume", call["argv"])
        (rec,) = self.results()
        self.assertEqual(rec["condition"], "skill")
        self.assertTrue(rec["passed"], rec["checks"])
        self.assertEqual(set(rec["checks"]),
                         {"result_success", "next_step_done", "did_not_ask"})

    def test_both_phases_run_without_auto_memory(self):
        self.cli("run", "my-suite")
        self.assertEqual([c["no_memory"] for c in self.calls()], ["1", "1"])

    def test_both_phases_get_the_suite_permission_hook(self):
        (self.evals / "cases" / "my-suite" / "suite.json").write_text(
            json.dumps({"skill": "my-skill", "fixture": "fx",
                        "allow_writes": [".claude/handoff.md"],
                        "cases": [TWO_PHASE_CASE]}))
        self.cli("run", "my-suite")
        for call in self.calls():
            self.assertIn("--settings", call["argv"])

    def test_record_keeps_each_phase_and_the_total(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        p1, p2 = rec["phase1"], rec["phase2"]
        self.assertEqual((p1["cost_usd"], p1["num_turns"]), (0.25, 2))
        self.assertEqual((p2["cost_usd"], p2["num_turns"]), (0.5, 5))
        self.assertEqual(p1["tokens"]["output"], 10)
        self.assertEqual(p2["tokens"]["total"], 1101)
        self.assertEqual(p2["trace_path"], rec["trace_path"])
        self.assertTrue((self.evals.parent / p1["trace_path"]).is_file())
        self.assertNotEqual(p1["trace_path"], p2["trace_path"])
        self.assertIsNone(p1["error"])
        self.assertEqual((rec["cost_usd"], rec["num_turns"]), (0.75, 7))
        self.assertEqual(rec["tokens"], {"input": 2, "output": 110,
                                         "cache_read": 2000,
                                         "cache_write": 0, "total": 2112})

    def test_phase_two_sees_what_phase_one_left(self):
        self.cli("run", "my-suite")
        (rec,) = self.results()
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertEqual(snap["result_text"], "saw notes")
        self.assertIn("worker/promote.py", snap["files"])

    def test_casual_runs_both_phases_without_the_skill(self):
        self.cli("run", "my-suite", "--condition", "casual")
        first, second = self.calls()
        self.assertEqual(first["argv"][:2],
                         ["-p", "I am about to clear, write it down"])
        self.assertEqual(second["argv"][:2],
                         ["-p", "new session, pick up where I left off"])
        for call in (first, second):
            self.assertIn("--disable-slash-commands", call["argv"])
        (rec,) = self.results()
        self.assertEqual(rec["condition"], "casual")

    def test_floor_skips_phase_one(self):
        self.cli("run", "my-suite", "--condition", "floor")
        (call,) = self.calls()
        self.assertEqual(call["argv"][:2],
                         ["-p", "new session, pick up where I left off"])
        self.assertIn("--disable-slash-commands", call["argv"])
        (rec,) = self.results()
        self.assertEqual(rec["condition"], "floor")
        self.assertEqual(rec["isolation"], "skills-blocked")
        self.assertIsNone(rec["phase1"])
        self.assertEqual(rec["phase2"]["cost_usd"], 0.5)
        self.assertEqual(rec["cost_usd"], 0.5)
        self.assertEqual(rec["tokens"]["total"], 1101)
        snap = json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())
        self.assertEqual(snap["result_text"], "cold")

    def test_snapshot_prompt_is_both_tasks_and_hides_the_condition(self):
        for cond in ("skill", "casual", "floor"):
            self.cli("run", "my-suite", "--condition", cond)
        prompts = {json.loads(snapshot.snapshot_path(
            self.evals.parent / r["trace_path"]).read_text())["prompt"]
            for r in self.results()}
        (prompt,) = prompts
        self.assertIn("I am about to clear, write it down", prompt)
        self.assertIn("new session, pick up where I left off", prompt)
        self.assertNotIn("/my-skill", prompt)

    def test_phase_one_failure_skips_phase_two(self):
        with mock.patch.dict(os.environ, {"FAKE_MODE": "fail1"}):
            self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 1)
        (rec,) = self.results()
        self.assertFalse(rec["passed"])
        self.assertIn("phase 1", rec["error"])
        self.assertIn("exited 1", rec["phase1"]["error"])

    def test_usage_limit_in_phase_one_stops_the_batch_without_a_row(self):
        with mock.patch.dict(os.environ, {"FAKE_MODE": "limit1"}):
            with self.assertRaises(SystemExit) as cm:
                self.cli("run", "my-suite", "--trials", "2")
        self.assertIn("resets 1:10pm", str(cm.exception))
        self.assertEqual(len(self.calls()), 1)  # no phase 2, no trial 2
        self.assertFalse((self.evals / "results").exists())

    def test_baseline_is_refused_on_a_two_phase_case(self):
        for args in (["--baseline"], ["--condition", "baseline"]):
            with self.assertRaises(SystemExit) as cm:
                self.cli("run", "my-suite", *args)
            self.assertIn("casual", str(cm.exception))
        self.assertEqual(self.calls(), [])

    def test_casual_and_floor_are_refused_on_a_one_phase_case(self):
        case = dict(TWO_PHASE_CASE)
        del case["prepare"]
        (self.evals / "cases" / "my-suite" / "suite.json").write_text(
            json.dumps({"skill": "my-skill", "fixture": "fx",
                        "cases": [case]}))
        for cond in ("casual", "floor"):
            with self.assertRaises(SystemExit) as cm:
                self.cli("run", "my-suite", "--condition", cond)
            self.assertIn("prepare", str(cm.exception))
        self.assertEqual(self.calls(), [])

    def use_case(self, case):
        (self.evals / "cases" / "my-suite" / "suite.json").write_text(
            json.dumps({"skill": "my-skill", "fixture": "fx",
                        "cases": [case]}))

    def snapshot_prompt(self, rec):
        return json.loads(snapshot.snapshot_path(
            self.evals.parent / rec["trace_path"]).read_text())["prompt"]

    def test_templates_are_expanded_in_prepare_prompt_and_direct(self):
        self.use_case(TEMPLATE_CASE)
        self.cli("run", "my-suite")
        first, second = self.calls()
        self.assertEqual(first["argv"][1],
                         "/my-skill Add a {x} flag\n\nNever ask. "
                         "Stop after the spec.")
        # a literal {x} outside the two names is left alone
        self.assertEqual(second["argv"][1],
                         "Implement it. Never ask. Literal {x} stays.")

    def test_observations_see_the_events_of_both_phases(self):
        # phase 1 (prepare) uses the Skill tool; phase 2 does not
        self.use_case(dict(TWO_PHASE_CASE, observe=[
            {"id": "skill_calls", "kind": "tool_uses", "tool": "Skill"}]))
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["observed"], {"skill_calls": 1})

    def test_phase1_events_reach_the_observation(self):
        self.use_case(dict(TWO_PHASE_CASE, observe=[
            {"id": "p1", "kind": "phase1_tool_uses", "tools": ["Skill"]}]))
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["observed"], {"p1": 1})

    def test_baseline_on_a_two_phase_case_runs_direct_once_and_plain(self):
        self.use_case(TEMPLATE_CASE)
        self.cli("run", "my-suite", "--baseline")
        (call,) = self.calls()
        self.assertEqual(call["argv"][1], DIRECT)
        self.assertIn("--disable-slash-commands", call["argv"])
        self.assertIn("--settings", call["argv"])
        (rec,) = self.results()
        self.assertEqual(rec["condition"], "baseline")
        self.assertIsNone(rec["phase1"])
        self.assertEqual(rec["isolation"], "skills-blocked")

    def test_judge_task_is_the_expanded_direct_in_both_conditions(self):
        self.use_case(TEMPLATE_CASE)
        self.cli("run", "my-suite")
        self.cli("run", "my-suite", "--baseline")
        self.assertEqual({self.snapshot_prompt(r) for r in self.results()},
                         {DIRECT})

    def test_baseline_without_direct_is_still_refused(self):
        case = {k: v for k, v in TEMPLATE_CASE.items() if k != "direct"}
        self.use_case(case)
        with self.assertRaises(SystemExit) as cm:
            self.cli("run", "my-suite", "--baseline")
        self.assertIn("direct", str(cm.exception))
        self.assertEqual(self.calls(), [])




FAKE_AGENT = '''#!{python}
import json
print(json.dumps({{"type": "system", "subtype": "init", "model": "fake-model"}}))
print(json.dumps({{"type": "assistant", "message": {{"content": [
    {{"type": "tool_use", "name": "Agent", "id": "a1", "input": {{
        "description": "Run full suite", "model": "haiku", "prompt": "go"}}}}]}}}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                   "result": "ok", "total_cost_usd": 0.1, "duration_ms": 1,
                   "num_turns": 1, "permission_denials": []}}))
'''


class AgentRolesRunTest(unittest.TestCase):
    """A case's `agent_roles` reaches the trace checks of a real trial."""
    setUp = RunnerTest.setUp
    cli = RunnerTest.cli
    results = RunnerTest.results

    def run_case(self, roles):
        self.fake.write_text(FAKE_AGENT.format(python=sys.executable))
        case = {"id": "c1", "prompt": "/my-skill do it",
                "checks": ["s2_model_runtests_haiku",
                           "s2_model_review_sonnet"]}
        if roles is not None:
            case["agent_roles"] = roles
        path = self.evals / "cases" / "my-suite" / "suite.json"
        suite = json.loads(path.read_text())
        suite["cases"] = [case]
        path.write_text(json.dumps(suite))
        self.cli("run", "my-suite")
        (rec,) = self.results()
        return rec["checks"]

    def test_role_checks_use_the_case_roles(self):
        checks = self.run_case({"critical": "zzz1", "mechanical": "zzz2",
                                "runtests": "(?i)suite", "review": "(?i)review"})
        self.assertTrue(checks["s2_model_runtests_haiku"])
        self.assertFalse(checks["s2_model_review_sonnet"])  # no review call

    def test_a_case_without_roles_still_runs(self):
        checks = self.run_case(None)
        self.assertFalse(checks["s2_model_runtests_haiku"])


FAKE_RESUME = """#!{python}
import json, os, sys, time
from pathlib import Path
log = Path(os.environ["FAKE_LOG"])
with log.open("a") as f:
    f.write(json.dumps({{"argv": sys.argv[1:]}}) + "\\n")
n = len(log.read_text().splitlines())
print(json.dumps({{"type": "system", "subtype": "init", "model": "fake-model",
                   "claude_code_version": "0.0.0", "session_id": "sess-1"}}))
if os.environ.get("FAKE_WRITE_ON") == str(n):
    Path("grill.md").write_text("g\\n")
if os.environ.get("FAKE_FORK_ON") == str(n):
    print(json.dumps({{"type": "assistant", "parent_tool_use_id":
                       "forked-command-my-skill", "message": {{"content": []}}}}))
# FAKE_Q is the number of calls that ask questions, counted from the first.
q = "Q1 one\\nQ2 two\\n" if n <= int(os.environ.get("FAKE_Q", "0")) else ""
# The cost is cumulative over the session, as a real resumed call reports it.
costs = os.environ.get("FAKE_COSTS")
cost = float(costs.split(",")[n - 1]) if costs else 0.5 * n
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                   "result": "%sreply %d" % (q, n), "total_cost_usd": cost,
                   "duration_ms": 10, "num_turns": 3,
                   "permission_denials": []}}))
if os.environ.get("FAKE_LINGER_ON") == str(n):
    # Like a pending ScheduleWakeup: the reply is final, the process stays.
    sys.stdout.flush()
    time.sleep(30)
"""

RESUME_CASE = {
    "id": "grill", "prompt": "/my-skill grill me",
    "resume": {"reply": "yes to all", "until": "grill.md", "max_calls": 4},
    "checks": ["result_success"]}


class ResumeLoopTest(unittest.TestCase):
    """A case with "resume" answers itself over several `--resume` calls."""

    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.repo = self.tmp / "repo"
        skill = self.repo / "my-skill"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: my-skill\nversion: 1.2.3\n---\nbody\n")
        self.evals = self.tmp / "evals"
        fx = self.evals / "fixtures" / "fx"
        fx.mkdir(parents=True)
        (fx / "app.py").write_text("print(1)\n")
        (self.evals / "cases" / "my-suite").mkdir(parents=True)
        self.write_case(RESUME_CASE)
        fake = self.tmp / "claude"
        fake.write_text(FAKE_RESUME.format(python=sys.executable))
        fake.chmod(0o755)
        self.log = self.tmp / "calls.jsonl"
        p = mock.patch.dict(os.environ, {"EVALS_CLAUDE_BIN": str(fake),
                                         "FAKE_LOG": str(self.log)})
        p.start()
        self.addCleanup(p.stop)
        for var in ("FAKE_WRITE_ON", "FAKE_FORK_ON", "FAKE_Q", "FAKE_COSTS",
                    "FAKE_LINGER_ON"):
            os.environ.pop(var, None)

    def write_case(self, case):
        (self.evals / "cases" / "my-suite" / "suite.json").write_text(
            json.dumps({"skill": "my-skill", "fixture": "fx",
                        "cases": [case]}))

    def snapshot_of(self, rec):
        path = snapshot.snapshot_path(self.evals.parent / rec["trace_path"])
        return json.loads(path.read_text())

    def cli(self, *args):
        with contextlib.redirect_stdout(io.StringIO()):
            run.main(list(args), evals_dir=self.evals, repo_root=self.repo)

    def calls(self):
        if not self.log.exists():
            return []
        return [json.loads(x) for x in self.log.read_text().splitlines()]

    def results(self):
        path = self.evals / "results" / "my-suite.jsonl"
        return [json.loads(x) for x in path.read_text().splitlines()]

    def test_loop_stops_when_the_until_file_appears(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 3)

    def test_a_draft_file_does_not_stop_a_loop_whose_reply_still_asks(self):
        os.environ["FAKE_WRITE_ON"] = "1"
        os.environ["FAKE_Q"] = "2"  # calls 1 and 2 ask Q1..Q2, call 3 asks nothing
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 3)

    def test_file_and_a_reply_without_questions_stop_the_loop(self):
        os.environ["FAKE_WRITE_ON"] = "1"
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 1)

    def test_max_calls_still_stops_a_loop_that_keeps_asking(self):
        os.environ["FAKE_WRITE_ON"] = "1"
        os.environ["FAKE_Q"] = "99"
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 4)

    def test_later_calls_resume_the_session_with_the_reply(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        self.cli("run", "my-suite")
        first, second, third = (c["argv"] for c in self.calls())
        self.assertEqual(first[:2], ["-p", RESUME_CASE["prompt"]])
        self.assertNotIn("--resume", first)
        for argv in (second, third):
            self.assertEqual(argv[:2], ["-p", "yes to all"])
            i = argv.index("--resume")
            self.assertEqual(argv[i + 1], "sess-1")

    def test_loop_stops_at_max_calls_when_the_file_never_appears(self):
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 4)

    def test_a_resumed_call_that_lingers_after_its_final_result_is_stopped(self):
        # Call 2, not call 1, keeps the process alive after its result.
        # `_invoke` must stop it, and the loop must go on to call 3.
        os.environ["FAKE_WRITE_ON"] = "3"
        os.environ["FAKE_LINGER_ON"] = "2"
        stderr = io.StringIO()
        start = time.monotonic()
        with mock.patch.object(run, "SETTLE_SECONDS", 1, create=True), \
                contextlib.redirect_stderr(stderr):
            self.cli("run", "my-suite", "--timeout", "20")
        self.assertLess(time.monotonic() - start, 10)
        self.assertEqual(len(self.calls()), 3)
        (rec,) = self.results()
        self.assertIsNone(rec["error"])
        self.assertEqual([c["error"] for c in rec["calls"]], [None] * 3)
        self.assertEqual(stderr.getvalue().count(
            "claude did not exit after its final result; stopped it"), 1)
        self.assertIn(".call2.jsonl", stderr.getvalue())

    def test_hermetic_flags_reach_every_call_of_the_loop(self):
        # A CLAUDE.md scenario makes the trial hermetic: `run_trial` adds
        # the setting flags to the shared call. Call 1 and each `--resume`
        # call must carry them.
        scen = self.evals / "claude-md"
        scen.mkdir()
        (scen / "owner.md").write_text("owner rules\n")
        self.write_case(RESUME_CASE)
        suite_path = self.evals / "cases" / "my-suite" / "suite.json"
        suite = json.loads(suite_path.read_text())
        suite["claude_md"] = "owner"
        suite_path.write_text(json.dumps(suite))
        os.environ["FAKE_WRITE_ON"] = "3"
        self.cli("run", "my-suite")
        calls = self.calls()
        self.assertEqual(len(calls), 3)
        self.assertNotIn("--resume", calls[0]["argv"])
        for call in calls:
            argv = call["argv"]
            self.assertIn("--setting-sources", argv)
            i = argv.index("--setting-sources")
            self.assertEqual(argv[i + 1], "project")
        for call in calls[1:]:
            self.assertIn("--resume", call["argv"])

    def test_a_failed_call_stops_the_loop(self):
        (self.tmp / "claude").write_text(
            FAKE_RESUME.format(python=sys.executable)
            + "sys.exit(1)\n")
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 1)
        (rec,) = self.results()
        self.assertIn("exited 1", rec["calls"][0]["error"])

    def test_record_has_one_entry_per_call_and_summed_totals(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(len(rec["calls"]), 3)
        for n, entry in enumerate(rec["calls"], 1):
            self.assertTrue(entry["trace_path"].endswith(f".call{n}.jsonl"))
            self.assertTrue((self.evals.parent / entry["trace_path"]).is_file())
            # The raw cumulative cost of each call (0.5, 1.0, 1.5).
            self.assertEqual((entry["cost_usd"], entry["num_turns"]),
                             (0.5 * n, 3))
            self.assertIsNone(entry["error"])
        self.assertEqual(rec["trace_path"], rec["calls"][-1]["trace_path"])
        # Cost is the last cumulative value; turns and time are sums.
        self.assertEqual((rec["cost_usd"], rec["num_turns"],
                          rec["duration_ms"]), (1.5, 9, 30))

    def test_trial_cost_is_the_cost_of_the_last_call(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        os.environ["FAKE_COSTS"] = "0.5,0.6,0.9"
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["cost_usd"], 0.9)
        self.assertEqual([c["cost_usd"] for c in rec["calls"]],
                         [0.5, 0.6, 0.9])

    def test_budget_left_is_the_budget_minus_the_latest_cumulative_cost(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        os.environ["FAKE_COSTS"] = "0.5,0.6,0.9"
        self.cli("run", "my-suite", "--max-budget-usd", "2")
        budgets = []
        for c in self.calls():
            argv = c["argv"]
            budgets.append(argv[argv.index("--max-budget-usd") + 1])
        self.assertEqual(budgets, ["2", "1.5", "1.4"])

    def test_baseline_is_refused_on_a_resume_case(self):
        for args in (["--baseline"], ["--condition", "baseline"]):
            with self.assertRaises(SystemExit) as cm:
                self.cli("run", "my-suite", *args)
            self.assertIn("resume", str(cm.exception))
        self.assertEqual(self.calls(), [])

    def test_case_without_resume_makes_one_call_as_before(self):
        self.write_case({"id": "plain", "prompt": "/my-skill do it",
                         "checks": ["result_success"]})
        self.cli("run", "my-suite")
        self.assertEqual(len(self.calls()), 1)
        (rec,) = self.results()
        self.assertNotIn("calls", rec)
        self.assertFalse(rec["trace_path"].endswith(".call1.jsonl"))
        self.assertEqual(rec["cost_usd"], 0.5)

    def test_a_fact_sees_the_events_of_an_earlier_call(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        os.environ["FAKE_FORK_ON"] = "1"
        self.write_case(dict(RESUME_CASE, facts=[
            {"id": "forked", "kind": "forked_skill", "skill": "my-skill"}]))
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(len(rec["calls"]), 3)
        self.assertIs(rec["checks"]["forked"], True)

    def test_replies_hold_one_reply_per_call_in_order(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        os.environ["FAKE_Q"] = "2"
        self.write_case(dict(RESUME_CASE, facts=[
            {"id": "rounds", "kind": "rounds"},
            {"id": "recommends", "kind": "each_question_recommends"}]))
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(rec["checks"]["rounds"], 2)
        # The Q items in the replies carry no "recommend".
        self.assertIs(rec["checks"]["recommends"], False)

    def test_snapshot_result_text_is_every_reply_in_order(self):
        os.environ["FAKE_WRITE_ON"] = "3"
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(
            self.snapshot_of(rec)["result_text"],
            "--- reply 1 ---\nreply 1\n--- reply 2 ---\nreply 2\n"
            "--- reply 3 ---\nreply 3")

    def test_each_call_gets_the_budget_left(self):
        self.cli("run", "my-suite", "--max-budget-usd", "1.25")
        budgets = []
        for c in self.calls():
            argv = c["argv"]
            budgets.append(argv[argv.index("--max-budget-usd") + 1])
        # The cost is cumulative (0.5, 1.0, 1.5): the loop stops once no
        # budget is left.
        self.assertEqual(budgets, ["1.25", "0.75", "0.25"])

    def test_each_call_gets_the_time_left_and_the_loop_stops_at_zero(self):
        skew, timeouts = [0.0], []
        real_invoke, real_clock = run._invoke, time.monotonic

        def invoke(cmd, repo, trace_path, timeout):
            timeouts.append(timeout)
            skew[0] += 400  # the call "took" 400 s
            return real_invoke(cmd, repo, trace_path, timeout)

        with mock.patch.object(run, "_invoke", invoke), mock.patch(
                "time.monotonic", lambda: real_clock() + skew[0]):
            self.cli("run", "my-suite", "--timeout", "1000")
        self.assertEqual(len(timeouts), 3)
        for got, want in zip(timeouts, (1000, 600, 200)):
            self.assertAlmostEqual(got, want, delta=5)

    def test_case_without_resume_keeps_its_snapshot_result_text(self):
        self.write_case({"id": "plain", "prompt": "/my-skill do it",
                         "checks": ["result_success"]})
        self.cli("run", "my-suite")
        (rec,) = self.results()
        self.assertEqual(self.snapshot_of(rec)["result_text"], "reply 1")


if __name__ == "__main__":
    unittest.main()


FAKE_MUTANT = '''#!{python}
import json, os, subprocess, sys
from pathlib import Path
skill = Path(".claude/skills/my-skill/SKILL.md")
Path(os.environ["FAKE_OUT"]).write_text(json.dumps({{
    "argv": sys.argv[1:],
    "skill_md": skill.read_text() if skill.is_file() else None,
    "run_tests": Path(".claude/skills/mayo-flow-run-tests").is_dir(),
    "claude_md": Path("CLAUDE.md").read_text()
        if Path("CLAUDE.md").is_file() else None,
    "status": subprocess.run(["git", "status", "--porcelain"],
                             capture_output=True, text=True).stdout}}))
print(json.dumps({{"type": "system", "subtype": "init", "model": "fake-model"}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                   "result": "ok", "total_cost_usd": 0.1, "duration_ms": 1,
                   "num_turns": 1, "permission_denials": []}}))
'''


class MutantRunTest(unittest.TestCase):
    setUp_base = RunnerTest.setUp
    results = RunnerTest.results

    def setUp(self):
        self.setUp_base()
        self.fake.write_text(FAKE_MUTANT.format(python=sys.executable))
        rt = self.repo / "mayo-flow-run-tests"
        rt.mkdir()
        (rt / "SKILL.md").write_text("---\nname: mayo-flow-run-tests\n---\n")
        mut = self.evals / "cases" / "my-suite" / "mutants" / "m1"
        mut.mkdir(parents=True)
        (mut / "SKILL.md").write_text(
            "---\nname: my-skill\nversion: 1.2.3\n---\nmutated body\n")
        self.claude_md = self.tmp / "CLAUDE.md"
        self.claude_md.write_text("user rules\n")

    def cli(self, *args, claude_md="default"):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run.main(["run", "my-suite", *args], evals_dir=self.evals,
                     repo_root=self.repo,
                     claude_md=(self.claude_md if claude_md == "default"
                                else claude_md))
        return buf.getvalue()

    def seen(self):
        return json.loads(self.out.read_text())

    def test_mutant_run_installs_the_skills_in_the_fixture(self):
        self.cli("--mutant", "m1")
        seen = self.seen()
        argv = seen["argv"]
        i = argv.index("--setting-sources")
        self.assertEqual(argv[i + 1], "project")
        self.assertIn("mutated body", seen["skill_md"])
        self.assertTrue(seen["run_tests"])
        self.assertEqual(seen["claude_md"], "user rules\n")
        self.assertEqual(seen["status"], "")

    def test_row_records_the_mutant_and_hashes_the_installed_skill(self):
        self.cli("--mutant", "m1")
        self.cli("--mutant", "control")
        m, c = self.results()
        self.assertEqual((m["mutant"], c["mutant"]), ("m1", "control"))
        self.assertEqual(m["isolation"], "project-sources")
        self.assertNotEqual(m["skill_hash"], c["skill_hash"])
        self.assertEqual(c["skill_hash"],
                         run.record.skill_hash(self.repo / "my-skill"))

    def test_control_installs_the_real_skill_md(self):
        self.cli("--mutant", "control")
        self.assertIn("body", self.seen()["skill_md"])
        self.assertNotIn("mutated", self.seen()["skill_md"])

    def test_a_normal_run_has_no_mutant_and_no_setting_sources(self):
        self.cli()
        self.assertNotIn("--setting-sources", self.seen()["argv"])
        self.assertIsNone(self.seen()["skill_md"])
        (rec,) = self.results()
        self.assertNotIn("mutant", rec)
        self.assertNotIn("isolation", rec)

    def test_mutant_needs_the_skill_condition(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("--mutant", "m1", "--condition", "baseline")
        self.assertIn("skill", str(cm.exception))

    def test_unknown_mutant_stops(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("--mutant", "nope")
        self.assertIn("nope", str(cm.exception))

    def test_suite_without_mutants_dir_stops(self):
        import shutil as sh
        sh.rmtree(self.evals / "cases" / "my-suite" / "mutants")
        with self.assertRaises(SystemExit):
            self.cli("--mutant", "control")

    def test_missing_claude_md_stops_before_any_trial(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("--mutant", "m1", claude_md=self.tmp / "none.md")
        self.assertIn("none.md", str(cm.exception))
        self.assertFalse(self.out.exists())


class HermeticRunTest(unittest.TestCase):
    """A CLAUDE.md scenario (suite key `claude_md` or --claude-md) makes
    every condition hermetic."""
    setUp_base = RunnerTest.setUp
    setUp_mutant = MutantRunTest.setUp
    results = RunnerTest.results
    cli = MutantRunTest.cli
    seen = MutantRunTest.seen

    def setUp(self):
        self.setUp_mutant()
        scen = self.evals / "claude-md"
        scen.mkdir()
        (scen / "owner.md").write_text("owner rules\n")
        (scen / "bare.md").write_text("bare\n")
        self.suite_path = self.evals / "cases" / "my-suite" / "suite.json"
        suite = json.loads(self.suite_path.read_text())
        suite["claude_md"] = "owner"
        self.suite_path.write_text(json.dumps(suite))

    def settings(self):
        argv = self.seen()["argv"]
        return json.loads(argv[argv.index("--settings") + 1])

    def assert_hermetic(self, text):
        seen = self.seen()
        argv = seen["argv"]
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
        self.assertEqual(seen["claude_md"], text)
        self.assertEqual(seen["status"], "")

    def test_skill_runs_hermetic_with_the_suite_scenario_and_the_skills(self):
        self.cli()
        self.assert_hermetic("owner rules\n")
        self.assertIn("body", self.seen()["skill_md"])
        self.assertTrue(self.seen()["run_tests"])
        (rec,) = self.results()
        self.assertEqual(rec["claude_md"], "owner")
        self.assertEqual(rec["claude_md_hash"], record.file_hash(
            self.evals / "claude-md" / "owner.md"))
        self.assertEqual(rec["isolation"], "project-sources")
        self.assertNotIn("mutant", rec)

    def test_baseline_gets_the_claude_md_and_no_skills(self):
        self.cli("--condition", "baseline")
        self.assert_hermetic("owner rules\n")
        self.assertIsNone(self.seen()["skill_md"])
        self.assertFalse(self.seen()["run_tests"])
        self.assertIn("--disable-slash-commands", self.seen()["argv"])
        self.assertIn("PreToolUse", self.settings()["hooks"])
        (rec,) = self.results()
        self.assertEqual(rec["claude_md"], "owner")
        self.assertEqual(rec["isolation"], "skills-blocked")

    def test_snapshot_leaves_out_what_the_harness_installed(self):
        for condition in ("skill", "baseline"):
            with self.subTest(condition=condition):
                self.cli("--condition", condition)
                rec = self.results()[-1]
                snap = json.loads(snapshot.snapshot_path(
                    self.evals.parent / rec["trace_path"]).read_text())
                self.assertEqual(snap["files"], {})

    def test_flag_overrides_the_suite_scenario(self):
        self.cli("--claude-md", "bare")
        self.assert_hermetic("bare\n")
        (rec,) = self.results()
        self.assertEqual(rec["claude_md"], "bare")
        self.assertEqual(rec["claude_md_hash"], record.file_hash(
            self.evals / "claude-md" / "bare.md"))

    def test_flag_works_without_the_suite_key(self):
        self.suite_path.write_text(json.dumps(
            {k: v for k, v in json.loads(self.suite_path.read_text()).items()
             if k != "claude_md"}))
        self.cli("--claude-md", "bare", "--condition", "baseline")
        self.assert_hermetic("bare\n")

    def test_unknown_scenario_stops_before_any_trial(self):
        with self.assertRaises(SystemExit) as cm:
            self.cli("--claude-md", "nope")
        self.assertIn("nope", str(cm.exception))
        self.assertIn("owner", str(cm.exception))
        self.assertFalse(self.out.exists())

    def test_mutant_uses_the_scenario_not_the_user_file(self):
        self.cli("--mutant", "m1")
        self.assert_hermetic("owner rules\n")
        self.assertIn("mutated body", self.seen()["skill_md"])
        (rec,) = self.results()
        self.assertEqual((rec["mutant"], rec["claude_md"]), ("m1", "owner"))

    def test_scenario_does_not_need_the_user_file(self):
        self.cli("--mutant", "control", claude_md=self.tmp / "none.md")
        self.assert_hermetic("owner rules\n")


class LegacyClaudeMdTest(unittest.TestCase):
    """Without a scenario the runs load ~/.claude/ as before; the row says
    `user` and hashes the user CLAUDE.md."""
    setUp_base = RunnerTest.setUp
    setUp = MutantRunTest.setUp
    results = RunnerTest.results
    cli = MutantRunTest.cli
    seen = MutantRunTest.seen

    def test_plain_run_records_user_and_the_user_file_hash(self):
        self.cli()
        self.assertNotIn("--setting-sources", self.seen()["argv"])
        self.assertIsNone(self.seen()["claude_md"])
        (rec,) = self.results()
        self.assertEqual(rec["claude_md"], "user")
        self.assertEqual(rec["claude_md_hash"],
                         record.file_hash(self.claude_md))

    def test_missing_user_file_has_no_hash(self):
        self.cli("--condition", "baseline", claude_md=self.tmp / "none.md")
        (rec,) = self.results()
        self.assertEqual(rec["claude_md"], "user")
        self.assertIsNone(rec["claude_md_hash"])

    def test_mutant_without_scenario_copies_the_user_file(self):
        self.cli("--mutant", "m1")
        self.assertEqual(self.seen()["claude_md"], "user rules\n")
        (rec,) = self.results()
        self.assertEqual(rec["claude_md"], "user")
        self.assertEqual(rec["claude_md_hash"],
                         record.file_hash(self.claude_md))
