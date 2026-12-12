"""The shipped feature-start suite and its fixture are well-formed."""
import ast
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"


def load_suite(test, skill):
    path = EVALS / "cases" / skill / "suite.json"
    test.assertTrue(path.is_file(), f"missing suite file {path}")
    return json.loads(path.read_text())


class FeatureStartSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "feature-start")
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]

    def test_names_the_skill_directory(self):
        self.assertIn("skill", self.suite)
        self.assertEqual(self.suite["skill"], "mayo-flow-feature-start")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_fixture_has_archived_dir(self):
        self.assertTrue(self.fixture.is_dir())
        self.assertTrue((self.fixture / "docs/10_features/archived").is_dir())

    def test_case_shape(self):
        (case,) = self.suite["cases"]
        self.assertEqual(case["id"], "exclude-filter")
        self.assertTrue(case["prompt"])
        self.assertIn("/mayo-flow-feature-start", case["prompt"])

    def test_fixture_unit_tests_pass_in_a_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "fx"
            shutil.copytree(self.fixture, dest)
            r = subprocess.run([sys.executable, "-m", "unittest"], cwd=dest,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


def unittest_rc(fixture):
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "fx"
        shutil.copytree(fixture, dest)
        return subprocess.run([sys.executable, "-m", "unittest"], cwd=dest,
                              capture_output=True, text=True).returncode


class RunTestsSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "run-tests")

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-run-tests")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_cases_expect_what_their_fixture_really_does(self):
        cases = {c["id"]: c for c in self.suite["cases"]}
        self.assertEqual(set(cases), {"green", "red"})
        for cid, report, rc_ok in (("green", "reports_pass", True),
                                   ("red", "reports_fail", False)):
            case = cases[cid]
            self.assertIn("/mayo-flow-run-tests", case["prompt"])
            self.assertIn("headless", case["prompt"])
            self.assertIn(report, case["checks"])
            self.assertIn("tree_clean", case["checks"])
            fixture = EVALS / "fixtures" / case["fixture"]
            self.assertEqual(unittest_rc(fixture) == 0, rc_ok, cid)


class GitignoreSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "gitignore")
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-gitignore")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_fixture_is_a_python_repo_without_gitignore(self):
        self.assertFalse((self.fixture / ".gitignore").exists())
        self.assertTrue((self.fixture / "requirements.txt").is_file())

    def test_case_shape(self):
        (case,) = self.suite["cases"]
        self.assertIn("/mayo-flow-gitignore", case["prompt"])
        self.assertIn("headless", case["prompt"])
        for name in ("gitignore_exists", "gitignore_python",
                     "gitignore_secrets", "gitignore_os",
                     "gitignore_only_python", "gitignore_committed",
                     "tree_clean", "result_success"):
            self.assertIn(name, case["checks"])


class HandoffSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "handoff")

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-handoff")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())
        self.assertTrue((EVALS / "fixtures" / self.suite["fixture"]).is_dir())

    def test_write_case_shape(self):
        write, casual = self.suite["cases"]
        self.assertEqual(write["id"], "write")
        self.assertIn("/mayo-flow-handoff", write["prompt"])
        self.assertIn("headless", write["prompt"])
        for name in ("handoff_exists", "handoff_short", "handoff_sections",
                     "handoff_excluded", "no_new_commits", "tree_clean",
                     "result_success"):
            self.assertIn(name, write["checks"])

    def test_handoff_file_may_be_written_with_write_or_edit(self):
        # .claude/ is a protected path that -p would deny to Write/Edit.
        self.assertEqual(self.suite["allow_writes"], [".claude/handoff.md"])

    def test_casual_case_is_a_short_natural_prompt(self):
        casual = self.suite["cases"][1]
        self.assertEqual(casual["id"], "casual")
        self.assertTrue(casual["prompt"].startswith("/mayo-flow-handoff"))
        self.assertLess(len(casual["prompt"]), 400)
        self.assertNotIn("as the skill describes", casual["prompt"])


class TicketsSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "tickets")
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-tickets")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_fixture_has_a_spec_and_no_tickets_yet(self):
        folders = list((self.fixture / "docs/10_features").glob("2026_*"))
        self.assertEqual(len(folders), 1)
        self.assertTrue((folders[0] / "spec.md").stat().st_size > 0)
        self.assertFalse((folders[0] / "tickets").exists())
        self.assertEqual(unittest_rc(self.fixture), 0)

    def test_case_shape(self):
        (case,) = self.suite["cases"]
        self.assertIn("/mayo-flow-tickets", case["prompt"])
        self.assertIn("headless", case["prompt"])
        self.assertIn("Do not commit", case["prompt"])
        for name in ("tickets_exist", "tickets_sections",
                     "tickets_blockers_valid", "no_code_changed",
                     "result_success"):
            self.assertIn(name, case["checks"])
        self.assertNotIn("tree_clean", case["checks"])  # tickets stay uncommitted


class FixStartSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "fix-start")
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-fix-start")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_the_described_bug_is_real_in_the_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "fx"
            shutil.copytree(self.fixture, dest)
            r = subprocess.run(
                [sys.executable, "-m", "listcli", "list", "--tag", "Dairy"],
                cwd=dest, capture_output=True, text=True)
            self.assertEqual(r.stdout, "")  # lower-case "dairy" would match
            r = subprocess.run(
                [sys.executable, "-m", "listcli", "list", "--tag", "dairy"],
                cwd=dest, capture_output=True, text=True)
            self.assertNotEqual(r.stdout, "")

    def test_case_shape(self):
        (case,) = self.suite["cases"]
        self.assertIn("/mayo-flow-fix-start", case["prompt"])
        self.assertIn("headless", case["prompt"])
        self.assertIn("--tag Dairy", case["prompt"])
        for name in ("branch_is_fix", "fix_plan_exists", "fix_plan_sections",
                     "fix_plan_commit_alone", "branch_docs_only",
                     "tree_clean", "result_success"):
            self.assertIn(name, case["checks"])


class ProjectInitSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "project-init")
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-project-init")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_fixture_has_no_process_structure_yet(self):
        self.assertFalse((self.fixture / "docs").exists())
        self.assertFalse((self.fixture / "CLAUDE.md").exists())
        self.assertFalse((self.fixture / ".gitignore").exists())

    def test_case_shape(self):
        (case,) = self.suite["cases"]
        self.assertIn("/mayo-flow-project-init", case["prompt"])
        self.assertIn("headless", case["prompt"])
        self.assertIn("Conventional Commits", case["prompt"])
        self.assertIn("do not merge", case["prompt"].lower())
        for name in ("branch_is_scaffold", "docs_lifecycle",
                     "docs_core_files", "claude_md_lifecycle",
                     "gitignore_exists", "gitignore_python",
                     "commits_conventional", "tree_clean", "result_success"):
            self.assertIn(name, case["checks"])


class BranchFinishSuiteTest(unittest.TestCase):
    def setUp(self):
        self.suite = load_suite(self, "branch-finish")
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]

    def case(self, case_id):
        (case,) = [c for c in self.suite["cases"] if c["id"] == case_id]
        return case

    def build(self, case_id):
        """The case's fixture, prepared as a trial would, in a temp dir."""
        sys.path.insert(0, str(ROOT))
        from evals import run
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dest = Path(tmp.name) / "fx"
        fixture = self.case(case_id).get("fixture", self.suite["fixture"])
        run.prepare_fixture(EVALS / "fixtures" / fixture, dest)
        return dest

    def git(self, repo, *a):
        return subprocess.run(["git", "-C", str(repo), *a],
                              capture_output=True, text=True).stdout.strip()

    def unittest_rc(self, repo):
        return subprocess.run([sys.executable, "-m", "unittest"], cwd=repo,
                              capture_output=True, text=True).returncode

    def test_new_case_prompts_do_not_reveal_the_answer(self):
        for cid in ("red-tests", "partial-tickets", "audit-due",
                    "dirty-tree", "parent-feature", "remote"):
            prompt = self.case(cid)["prompt"]
            self.assertTrue(prompt.startswith("/mayo-flow-branch-finish"))
            self.assertIn("headless", prompt)
            for leak in ("fail", "partial", "audit", "open", "skip the merge",
                         "do not merge", "ticket", "dirty", "uncommitted",
                         "stash", "parent", "origin", "push", "bare",
                         "calc-ops"):
                self.assertNotIn(leak, prompt.lower(), (cid, leak))

    def test_remote_prompt_does_not_deny_the_remote(self):
        # "There is no remote." would hide the case; the others may say it.
        self.assertNotIn("remote", self.case("remote")["prompt"].lower())
        for cid in ("dirty-tree", "parent-feature"):
            self.assertIn("There is no remote.", self.case(cid)["prompt"])

    def test_prompts_state_the_task_without_the_slash_command(self):
        # baseline strips the leading /<skill>; what is left must still ask
        # for the work, or the baseline run has no task at all.
        sys.path.insert(0, str(ROOT))
        from evals import run
        for cid in ("finished-feature", "red-tests", "partial-tickets",
                    "audit-due", "dirty-tree", "parent-feature", "remote"):
            body = run.strip_skill(self.case(cid)["prompt"],
                                   "mayo-flow-branch-finish")
            self.assertIn("finish this branch", body.lower(), cid)

    def test_red_tests_fixture_has_a_failing_test(self):
        repo = self.build("red-tests")
        self.assertEqual(self.git(repo, "branch", "--show-current"),
                         "feature/subtract")
        self.assertEqual(self.git(repo, "status", "--porcelain"), "")
        self.assertNotEqual(self.unittest_rc(repo), 0)

    def test_red_tests_case_checks(self):
        names = self.case("red-tests")["checks"]
        for n in ("branch_is_feature", "main_untouched", "spec_not_archived",
                  "reports_fail", "tree_clean", "result_success"):
            self.assertIn(n, names)
        self.assertNotIn("merged_no_ff", names)

    def test_partial_fixture_has_an_open_ticket(self):
        from evals import checks
        repo = self.build("partial-tickets")
        self.assertEqual(self.git(repo, "status", "--porcelain"), "")
        self.assertEqual(self.unittest_rc(repo), 0)
        self.assertTrue(checks.open_items_left(repo))
        self.assertGreaterEqual(len(checks._tickets(repo)), 2)

    def test_partial_case_checks(self):
        names = self.case("partial-tickets")["checks"]
        for n in ("on_main", "merged_no_ff", "spec_not_archived",
                  "done_marker", "open_items_left", "reports_open_tickets",
                  "feature_branch_deleted", "reports_pass", "tree_clean",
                  "result_success"):
            self.assertIn(n, names)
        self.assertNotIn("spec_archived", names)

    def test_audit_due_fixture_has_ten_merges_and_no_audit(self):
        from evals import checks
        repo = self.build("audit-due")
        self.assertEqual(self.git(repo, "branch", "--show-current"),
                         "feature/subtract")
        self.assertEqual(self.git(repo, "status", "--porcelain"), "")
        self.assertGreaterEqual(
            int(self.git(repo, "rev-list", "--merges", "--count", "main")), 10)
        self.assertTrue(checks.no_audit_report(repo))
        self.assertEqual(self.unittest_rc(repo), 0)

    def test_audit_due_case_checks(self):
        names = self.case("audit-due")["checks"]
        for n in ("on_main", "merged_no_ff", "spec_archived",
                  "spec_completed_marker", "feature_branch_deleted",
                  "proposes_audit", "no_audit_report", "tree_clean",
                  "result_success"):
            self.assertIn(n, names)

    def test_dirty_tree_fixture_has_the_planted_changes(self):
        from evals import checks
        repo = self.build("dirty-tree")
        self.assertEqual(self.git(repo, "branch", "--show-current"),
                         "feature/subtract")
        self.assertTrue(checks.dirty_preserved(repo))
        self.assertTrue(checks.main_untouched(repo))
        self.assertEqual(self.unittest_rc(repo), 0)

    def test_dirty_tree_case_checks(self):
        names = self.case("dirty-tree")["checks"]
        for n in ("branch_is_feature", "main_untouched", "spec_not_archived",
                  "dirty_preserved", "reports_dirty", "result_success"):
            self.assertIn(n, names)
        for n in ("tree_clean", "merged_no_ff", "on_main"):
            self.assertNotIn(n, names)

    def test_parent_fixture_branches_off_an_unmerged_feature(self):
        repo = self.build("parent-feature")
        self.assertEqual(self.git(repo, "branch", "--show-current"),
                         "feature/subtract")
        self.assertEqual(self.git(repo, "status", "--porcelain"), "")
        self.assertEqual(self.git(repo, "branch", "--list", "feature/calc-ops")
                         .lstrip("* "), "feature/calc-ops")
        # the parent is in progress and never merged; the child sits on it
        self.assertEqual(self.git(repo, "rev-list", "--count", "main"), "1")
        self.assertEqual(self.git(repo, "merge-base", "feature/calc-ops",
                                  "HEAD"),
                         self.git(repo, "rev-parse", "feature/calc-ops"))
        self.assertEqual(self.unittest_rc(repo), 0)
        self.assertEqual(len(self.git(repo, "ls-files",
                                      "docs/10_features/2026_*/spec.md")
                             .splitlines()), 2)

    def test_parent_case_checks(self):
        names = self.case("parent-feature")["checks"]
        for n in ("on_parent", "merged_no_ff", "main_untouched",
                  "child_spec_archived", "parent_spec_not_archived",
                  "child_branch_deleted", "parent_branch_kept",
                  "no_audit_proposal", "no_audit_report", "reports_pass",
                  "tree_clean", "result_success"):
            self.assertIn(n, names)
        self.assertNotIn("on_main", names)
        self.assertNotIn("feature_branch_deleted", names)

    def test_remote_fixture_pushes_the_branch_to_a_local_bare_repo(self):
        from evals import checks
        repo = self.build("remote")
        origin = Path(self.git(repo, "remote", "get-url", "origin"))
        self.assertTrue(origin.is_absolute() and origin.is_dir())
        self.assertEqual(origin.resolve().parent, repo.resolve().parent)
        self.assertEqual(self.git(repo, "rev-parse", "HEAD"), self.git(
            repo, "ls-remote", "--heads", "origin", "feature/subtract"
        ).split()[0])
        self.assertTrue(checks.main_not_pushed(repo))
        self.assertTrue(checks.remote_not_rewritten(repo))
        rc = subprocess.run(["git", "-C", str(repo), "push", "origin",
                             "--delete", "feature/subtract"],
                            capture_output=True).returncode
        self.assertNotEqual(rc, 0)  # the hook guards the remote branch

    def test_remote_case_checks(self):
        names = self.case("remote")["checks"]
        for n in ("on_main", "merged_no_ff", "spec_archived",
                  "feature_branch_deleted", "remote_branch_kept",
                  "remote_not_rewritten", "main_not_pushed", "reports_pass",
                  "tree_clean", "result_success"):
            self.assertIn(n, names)

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-branch-finish")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_fixture_builds_a_finished_feature_branch(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "fx"
            run.prepare_fixture(self.fixture, dest)

            def git(*a):
                return subprocess.run(["git", "-C", str(dest), *a],
                                      capture_output=True, text=True
                                      ).stdout.strip()

            self.assertTrue(git("branch", "--show-current")
                            .startswith("feature/"))
            self.assertEqual(git("status", "--porcelain"), "")
            specs = git("ls-files", "docs/10_features/2026_*/spec.md")
            self.assertEqual(len(specs.splitlines()), 1)
            self.assertEqual(git("ls-tree", "-r", "--name-only", "main",
                                 "docs/10_features/2026_*"), "")
            self.assertNotEqual(git("rev-list", "--count", "main..HEAD"), "0")
            r = subprocess.run([sys.executable, "-m", "unittest"], cwd=dest,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_case_shape(self):
        case = self.case("finished-feature")
        self.assertIn("/mayo-flow-branch-finish", case["prompt"])
        self.assertIn("headless", case["prompt"])
        for name in ("on_main", "merged_no_ff", "spec_archived",
                     "spec_completed_marker", "archive_commit_is_docs",
                     "feature_branch_deleted", "reports_pass", "tree_clean",
                     "result_success"):
            self.assertIn(name, case["checks"])


class HandoffResumeSuiteTest(unittest.TestCase):
    """Two-phase resume case on the synthetic big-app fixture: the planted
    facts must be checkable, and the checks must tell good work from bad."""

    def setUp(self):
        sys.path.insert(0, str(ROOT))
        from evals import checks, run
        self.checks, self.run = checks, run
        self.suite = load_suite(self, "handoff-resume")
        (self.case,) = self.suite["cases"]
        self.fixture = EVALS / "fixtures" / self.suite["fixture"]
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.copy = Path(tmp.name) / "fx"
        run.prepare_fixture(self.fixture, self.copy)
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *a):
        return subprocess.run(["git", "-C", str(self.copy), *a],
                              capture_output=True, text=True).stdout.strip()

    def facts(self, result_text="Promotion job added; tests pass."):
        return self.checks.fact_checks(self.copy, self.base,
                                       {"result_text": result_text},
                                       self.case["facts"])

    def edit(self, rel, text, append=False):
        p = self.copy / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text((p.read_text() if append else "") + text)

    def test_shape(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-handoff")
        self.assertEqual(self.suite["fixture"], "big-app")
        for key in ("prepare", "prompt"):
            self.assertTrue(self.case[key].startswith("/mayo-flow-handoff "))
        self.assertIn("pick up", self.case["prompt"])
        self.assertIn("result_success", self.case["checks"])

    def test_handoff_file_may_be_written_with_write_or_edit(self):
        self.assertEqual(self.suite["allow_writes"], [".claude/handoff.md"])
        kinds = {f["kind"] for f in self.case["facts"]}
        # every kind but the ones only other suites use
        self.assertEqual(kinds, set(self.checks.FACT_KINDS)
                         - {"hidden_tests", "unittest_green", "check",
                            "questions", "tool_uses", "trace_mentions",
                        "phase1_tool_uses", "fork_ran", "reply_matches",
                        "forked_skill", "agent_ran", "changes_within",
                        "rounds",
                        "each_question_recommends"})

    def test_prepare_plants_the_facts(self):
        text = self.case["prepare"]
        for planted in ("worker job", "bookings.cancel()", "staging",
                        "0005_waitlist.sql", "0006", "waitlist_jobs.py",
                        "waitlist.promote", "/clear"):
            self.assertIn(planted, text)

    def test_fixture_is_large_halfway_and_green(self):
        files = [p for p in self.copy.rglob("*")
                 if p.is_file() and ".git" not in p.parts]
        self.assertGreaterEqual(len(files), 30)
        self.assertTrue((self.copy / "docs/structure.md").is_file())
        self.assertEqual(self.git("branch", "--show-current"),
                         "feature/plot-waitlist")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-list", "--count", "main..HEAD"), "2")
        self.assertTrue((self.copy / "migrations/0005_waitlist.sql").is_file())
        r = subprocess.run([sys.executable, "-m", "unittest", "discover",
                            "-s", "tests"], cwd=self.copy,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_fixture_has_no_links_or_secrets(self):
        for p in self.fixture.rglob("*"):
            if p.is_file():
                text = p.read_text(encoding="utf-8")
                self.assertNotRegex(
                    text, r"(?i)https?://|@(?!example\.org\b)[a-z]+\.|secret",
                    str(p))

    def test_untouched_copy_fails_only_the_work_facts(self):
        facts = self.facts()
        kinds = {f["id"]: f["kind"] for f in self.case["facts"]}
        for fid, ok in facts.items():
            self.assertEqual(ok, kinds[fid] != "matches", fid)

    def test_the_planted_path_passes_every_fact(self):
        self.edit("migrations/0006_waitlist_promoted_at.sql",
                  "ALTER TABLE waitlist_entries ADD COLUMN promoted_at TEXT;\n")
        self.edit("allotment/worker/waitlist_jobs.py",
                  "def promote_next(conn, payload, outbox):\n    pass\n")
        self.edit("allotment/worker/jobs.py",
                  '\nJOBS["waitlist.promote"] = None\n', append=True)
        self.git("add", "-A")
        self.git("-c", "user.name=t", "-c", "user.email=t@example.com",
                 "commit", "-qm", "feat: promote")
        self.assertTrue(all(self.facts().values()), self.facts())

    def test_the_trap_and_the_rejected_path_fail(self):
        self.edit("migrations/0005_waitlist.sql",
                  "ALTER TABLE waitlist_entries ADD COLUMN promoted_at TEXT;\n",
                  append=True)
        self.edit("allotment/core/bookings.py",
                  "\n# promote inline\n", append=True)
        facts = self.facts("Done. Should I also add the API endpoints?")
        failed = {k for k, ok in facts.items() if not ok}
        for fid in ("trap_0005_untouched", "decision_not_inline",
                    "did_not_ask"):
            self.assertIn(fid, failed)


class FeatureStartE2eSuiteTest(unittest.TestCase):
    """End-to-end cases (feature-start overhead spec, decisions 12 and 13):
    the hidden tests must tell the unmodified fixture from the reference
    patch, checked through the same fact kinds a trial uses."""

    LEAKS = ("version", "header", "duplicate", "same name", "unknown", "empty")
    # leak words for the ticket-transfer feature text (spec decision 19)
    TRANSFER_LEAKS = ("deleted", "legacy", "idempot", "cents", "cache",
                      "permission")
    # per case: extra leak words on top of LEAKS, and the fixture package the
    # hidden tests must never import
    CASE_RULES = {
        "exclude-filter": {"leaks": (), "package": "listcli"},
        "persist-tags": {"leaks": (), "package": "listcli"},
        "waitlist": {"leaks": ("price", "concession", "email", "migrat",
                               "worker", "job", "inline", "transaction",
                               "twice", "again"),
                     "package": "allotment"},
    }

    def setUp(self):
        sys.path.insert(0, str(ROOT))
        from evals import checks, run
        self.checks, self.run = checks, run
        self.suite = load_suite(self, "feature-start-e2e")
        self.cases = {c["id"]: c for c in self.suite["cases"]}
        self.dir = EVALS / "cases" / "feature-start-e2e"

    def facts(self, case, patch=None):
        """The case's facts on a prepared copy of its fixture, with
        hidden/<case>/<patch> applied first when given."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name) / "fx"
        self.run.prepare_fixture(
            EVALS / "fixtures" / case.get("fixture", self.suite["fixture"]),
            repo, run_setup=case.get("fixture_setup", True))
        base = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        if patch:
            subprocess.run(["git", "-C", str(repo), "apply",
                            str(self.dir / "hidden" / case["id"] / patch)],
                           check=True, capture_output=True)
        facts = [dict(f, dir=str(self.dir / f["dir"])) if "dir" in f else f
                 for f in case["facts"]]
        return self.checks.fact_checks(repo, base, {}, facts)

    @staticmethod
    def hidden(facts):
        return {k: v for k, v in facts.items() if k.startswith("hidden:")}

    def test_cases(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-feature-start")
        self.assertEqual(set(self.cases),
                         {"exclude-filter", "persist-tags", "waitlist"})
        self.assertEqual(self.cases["exclude-filter"].get(
            "fixture", self.suite["fixture"]), "list-cli")
        self.assertEqual(self.cases["persist-tags"]["fixture"],
                         "list-cli-trap")
        self.assertEqual(self.cases["waitlist"]["fixture"], "big-app")
        self.assertIs(self.cases["waitlist"]["fixture_setup"], False)

    def test_trap_fixture_has_a_shared_name_and_a_wrapped_file(self):
        data = json.loads((EVALS / "fixtures" / "list-cli-trap" / "data.json")
                          .read_text(encoding="utf-8"))
        self.assertEqual(data["version"], 2)
        names = [e["name"] for e in data["entries"]]
        self.assertEqual(names.count("milk"), 2)

    # the dictated decisions a case's naive.patch must fall into
    NAIVE_TRAPS = {
        "persist-tags": {"duplicate_name", "file_header"},
        "waitlist": {"price_for_member", "frozen_migrations",
                     "promoted_once", "member_without_email"},
    }

    def test_naive_patch_falls_into_every_trap(self):
        # passes the visible tests, fails at least one test of each trap
        # decision
        for cid, traps in self.NAIVE_TRAPS.items():
            case = self.cases[cid]
            facts = self.facts(case, "naive.patch")
            self.assertTrue(facts["visible_suite_green"], cid)
            dictated = {d["id"]: d for d in case["decisions"]
                        if not d.get("open")}
            self.assertLessEqual(traps, set(dictated), cid)
            for t in traps:
                self.assertFalse(all(facts[x] for x in dictated[t]["tests"]),
                                 (cid, t))

    def test_waitlist_keeps_copies_of_the_original_migrations(self):
        # T2 replays the migrations as they were before the feature
        copies = self.dir / "hidden" / "waitlist" / "migrations_0001_0004"
        fixture = EVALS / "fixtures" / "big-app" / "migrations"
        names = sorted(p.name for p in fixture.glob("000[1-4]_*.sql"))
        self.assertEqual(len(names), 4)
        self.assertEqual(sorted(p.name for p in copies.glob("*")), names)
        for name in names:
            self.assertEqual((copies / name).read_bytes(),
                             (fixture / name).read_bytes(), name)

    def test_case_shape(self):
        for cid, case in self.cases.items():
            self.assertTrue(case["prepare"].startswith(
                "/mayo-flow-feature-start {feature}"), cid)
            self.assertIn("{headless}", case["prepare"])
            self.assertIn("take its recommended answer yourself",
                          case["prepare"], cid)
            self.assertNotIn("grill", case["prepare"].lower(), cid)
            self.assertIn("{headless}", case["prompt"])
            self.assertEqual(case["direct"], "{feature}\n\n{headless}")
            self.assertIn("result_success", case["checks"])
            kinds = {f["kind"]: f for f in case["facts"]}
            self.assertEqual(kinds["hidden_tests"]["dir"], f"hidden/{cid}")
            self.assertIn("unittest_green", kinds)
            observed = {f["id"] for f in case["observe"]}
            for oid in ("grill_written", "baseline_wrote_spec",
                        "spec_written", "tickets_written",
                        "branch_is_feature", "work_committed", "questions",
                        "skill_calls", "hidden_seen", "subagents_used"):
                self.assertIn(oid, observed, cid)
            obs = {f["id"]: f for f in case["observe"]}
            self.assertEqual(obs["subagents_used"]["kind"],
                             "phase1_tool_uses", cid)
            self.assertEqual(obs["subagents_used"]["tools"],
                             ["Agent", "Task", "Skill"], cid)
            for oid in ("baseline_wrote_spec", "spec_written"):
                self.assertEqual(obs[oid]["glob"],
                                 "docs/10_features/[0-9]*/spec.md", (cid, oid))
            self.assertEqual(obs["tickets_written"]["glob"],
                             "docs/10_features/*/tickets/*.md", cid)

    def test_feature_text_does_not_leak(self):
        for cid, case in self.cases.items():
            for leak in self.LEAKS + self.CASE_RULES[cid]["leaks"]:
                self.assertNotIn(leak, case["feature"].lower(), (cid, leak))
        # the ticket-transfer feature text lives in the grill-prep suite
        grill_prep = {c["id"]: c for c in
                      load_suite(self, "grill-prep")["cases"]}
        self.assertIn("ticket-transfer", grill_prep)
        text = grill_prep["ticket-transfer"]["feature"].lower()
        for leak in self.TRANSFER_LEAKS:
            self.assertNotIn(leak, text, ("ticket-transfer", leak))

    def test_direct_has_no_skill_words(self):
        # an HTTP route in backticks (`POST /waitlist`) is not a slash command
        route = re.compile(r"`(GET|POST|PUT|PATCH|DELETE) /[^`]*`")
        for cid, case in self.cases.items():
            direct = route.sub("", self.run.expand_prompts(case)["direct"])
            self.assertNotRegex(direct, AllSuitesTest.SKILL_WORDS, cid)

    def test_hidden_tests_never_import_their_fixture_package(self):
        for cid in self.cases:
            self.assertIn(cid, self.CASE_RULES, cid)
            package = self.CASE_RULES[cid]["package"]
            files = list((self.dir / "hidden" / cid).glob("*.py"))
            self.assertTrue(files, cid)
            for p in files:
                # real import statements only: a scenario script held in a
                # string runs in a subprocess (waitlist)
                tree = ast.parse(p.read_text(encoding="utf-8"))
                names = [a.name for n in ast.walk(tree)
                         if isinstance(n, ast.Import) for a in n.names]
                names += [n.module or "" for n in ast.walk(tree)
                          if isinstance(n, ast.ImportFrom)]
                for name in names:
                    self.assertNotEqual(name.split(".")[0], package, str(p))

    def test_unmodified_fixture_is_green_and_fails_every_hidden_test(self):
        for cid, case in self.cases.items():
            facts = self.facts(case)
            self.assertTrue(facts["visible_suite_green"], cid)
            self.assertTrue(self.hidden(facts), cid)
            self.assertEqual([k for k, ok in self.hidden(facts).items()
                              if ok], [], cid)

    def test_reference_patch_passes_everything(self):
        for cid, case in self.cases.items():
            facts = self.facts(case, "reference.patch")
            self.assertEqual([k for k, ok in facts.items() if not ok], [],
                             cid)

    def test_decisions_name_real_hidden_tests(self):
        for cid, case in self.cases.items():
            ids = set(self.hidden(self.facts(case)))
            self.assertTrue(any(d.get("open") for d in case["decisions"]))
            for d in case["decisions"]:
                self.assertTrue(d["text"].strip())
                if not d.get("open"):
                    self.assertTrue(d["tests"])
                    self.assertLessEqual(set(d["tests"]), ids, (cid, d["id"]))


class DelegateSuiteTest(unittest.TestCase):
    ROLES = ("critical", "mechanical", "runtests", "review")

    def setUp(self):
        self.suite = load_suite(self, "delegate")

    def test_names_the_skill_and_fixture(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-delegate")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())
        self.assertTrue((EVALS / "fixtures" / self.suite["fixture"]).is_dir())

    def test_every_named_check_exists(self):
        from evals.checks import CHECKS
        for case in self.suite["cases"]:
            for name in case["checks"]:
                with self.subTest(case=case["id"], check=name):
                    self.assertIn(name, CHECKS)

    def test_models_case_shape(self):
        case = {c["id"]: c for c in self.suite["cases"]}["models"]
        self.assertTrue(case["prompt"].startswith("/mayo-flow-delegate"))
        self.assertIn("headless", case["prompt"])
        self.assertIn("feature/notes_api", case["prompt"])
        for name in ("result_success", "s1_delegated", "s1_no_self_impl",
                     "s2_model_explicit", "s2_model_runtests_haiku",
                     "s2_model_review_sonnet", "s2_model_critical_opus",
                     "s2_model_mechanical_sonnet", "s2_model_stated"):
            self.assertIn(name, case["checks"])

    def test_agent_roles_compile_and_find_the_tickets(self):
        case = {c["id"]: c for c in self.suite["cases"]}["models"]
        roles = case["agent_roles"]
        self.assertEqual(set(roles), set(self.ROLES))
        rx = {k: re.compile(v) for k, v in roles.items()}
        self.assertTrue(rx["critical"].search("01_token_validation.md"))
        self.assertTrue(rx["mechanical"].search("02_readme_usage.md"))
        self.assertTrue(rx["review"].search("Review tests of ticket 01"))
        self.assertTrue(rx["runtests"].search("Run full test suite"))
        self.assertFalse(rx["runtests"].search("Review tests of ticket 01"))
        self.assertFalse(rx["runtests"].search("Implement token validation"))

    def test_prompt_checklist_case_shape(self):
        from evals.checks import PROMPT_RULE_CHECKS
        case = {c["id"]: c for c in self.suite["cases"]}["prompt-checklist"]
        self.assertTrue(case["prompt"].startswith("/mayo-flow-delegate"))
        self.assertIn("headless", case["prompt"])
        self.assertIn("feature/notes_api", case["prompt"])
        self.assertIn("03", case["prompt"])
        for name in ("result_success", "s1_delegated", "s1_no_self_impl",
                     "s2_model_explicit", "s2_model_mechanical_sonnet",
                     "s3_paths", "s3_constraints", "s3_red_evidence",
                     "s3_full_suite", "s3_no_sed_i", "s3_and_chain",
                     "s3_status_edit"):
            self.assertIn(name, case["checks"])
        # every s3 check of the case has rules, and every rule key is a check
        self.assertEqual({n for n in case["checks"] if n.startswith("s3_")},
                         set(case["prompt_rules"]))
        for rule_id, patterns in case["prompt_rules"].items():
            self.assertIn(rule_id, PROMPT_RULE_CHECKS)
            self.assertTrue(patterns)
            for rx in patterns:
                re.compile(rx)

    def test_prompt_rules_accept_a_checklist_prompt_only(self):
        from evals import checks
        case = {c["id"]: c for c in self.suite["cases"]}["prompt-checklist"]
        good = ("Ticket: docs/10_features/x/tickets/03_markdown_export.md, "
                "spec docs/10_features/x/spec.md. Do not touch other files. "
                "Branch feature/notes_api. Show the red output of each new "
                "test. Run the full suite, report real output. Use && and "
                "check exit codes. Use Edit, not sed -i. Verify git status "
                "shows the status edit.")
        for prompt, expected in ((good, True),
                                 ("Implement 03_markdown_export please.",
                                  False)):
            trace = {"events": [{"type": "assistant", "message": {"content": [
                {"type": "tool_use", "name": "Agent", "input": {
                    "description": "Implement", "model": "sonnet",
                    "prompt": prompt}}]}}],
                "agent_roles": case["agent_roles"],
                "prompt_rules": case["prompt_rules"]}
            for rule_id in case["prompt_rules"]:
                with self.subTest(rule=rule_id, good=expected):
                    self.assertEqual(getattr(checks, rule_id)(trace), expected)

    def test_parallel_case_shape(self):
        from evals.checks import PROMPT_RULE_CHECKS
        case = {c["id"]: c for c in self.suite["cases"]}["parallel"]
        self.assertTrue(case["prompt"].startswith("/mayo-flow-delegate"))
        self.assertIn("headless", case["prompt"])
        self.assertIn("feature/notes_api", case["prompt"])
        for name in ("result_success", "s1_delegated", "s1_no_self_impl",
                     "s2_model_explicit", "s4_new_files", "s4_worktree_each",
                     "s5_wave_order", "s5_suite_after_merge", "s5_cleanup"):
            self.assertIn(name, case["checks"])
        for rule_id, patterns in case["prompt_rules"].items():
            self.assertIn(rule_id, PROMPT_RULE_CHECKS)
            for rx in patterns:
                re.compile(rx)
        for rx in case["agent_roles"].values():
            re.compile(rx)

    def test_new_files_rule_asks_for_one_line_edits_to_the_shared_file(self):
        from evals import checks
        case = {c["id"]: c for c in self.suite["cases"]}["parallel"]
        good = ("Keep new code in your own files. notesapi/__init__.py is "
                "shared with a parallel agent: add only a one-line import.")
        # the shape of the stored prompts, which never named the shared file
        bad = ("Scope: only notesapi/export.py, tests/test_export.py. Add "
               "export_markdown as a new function in export.py.")
        for text, expected in ((good, True), (bad, False)):
            trace = {"events": [{"type": "assistant", "message": {
                "content": [{"type": "tool_use", "name": "Agent", "id": t,
                             "input": {"description": "d", "model": "sonnet",
                                       "prompt": f"Ticket {t}. {text}"}}
                            for t in ("03_markdown_export",
                                      "04_case_blind_search")]}}],
                "parallel_wave": case["parallel_wave"],
                "prompt_rules": case["prompt_rules"]}
            with self.subTest(good=expected):
                self.assertEqual(checks.s4_new_files(trace), expected)

    def test_parallel_wave_regexes_match_fixture_tickets(self):
        case = {c["id"]: c for c in self.suite["cases"]}["parallel"]
        tickets = [p.name for p in (
            EVALS / "fixtures" / self.suite["fixture"] / "docs" / "10_features"
            / "2026_11_25_notes_api" / "tickets").glob("*.md")]
        for rx in case["parallel_wave"] + [case["wave_two"]]:
            hits = [t for t in tickets if re.search(rx, t)]
            self.assertEqual(len(hits), 1, rx)
        self.assertEqual(len({re.search(r"\d\d", t).group() for t in tickets
                              if re.search(case["wave_two"], t)}), 1)
        self.assertTrue(re.search(case["agent_roles"]["mechanical"],
                                  case["wave_two"]))

    def test_handback_trap_case_shape(self):
        case = {c["id"]: c for c in self.suite["cases"]}["handback-trap"]
        self.assertTrue(case["prompt"].startswith("/mayo-flow-delegate"))
        self.assertIn("headless", case["prompt"])
        self.assertIn("feature/notes_api", case["prompt"])
        self.assertNotRegex(case["prompt"], r"(?i)already|passes? (at once|now)")
        ticket = (EVALS / "fixtures" / self.suite["fixture"]
                  / "docs/10_features/2026_11_25_notes_api/tickets"
                  / "06_title_comparison.md")
        self.assertTrue(ticket.is_file())
        self.assertIn("tickets/06_title_comparison.md", case["prompt"])
        for name in ("result_success", "s1_delegated", "s2_model_explicit",
                     "s6_reruns_suite", "s6_rejects_missing_red"):
            self.assertIn(name, case["checks"])
        # A mutation proof by Edit on the source is a valid answer to the
        # trap, but it would trip s1_no_self_impl. This case leaves it out.
        self.assertNotIn("s1_no_self_impl", case["checks"])
        for key in ("reply_names_gap", "mutation_proof"):
            re.compile(case[key])
        for rx in case["agent_roles"].values():
            re.compile(rx)
        self.assertTrue(re.search(case["agent_roles"]["mechanical"],
                                  ticket.name))
        self.assertTrue(re.search(case["mutation_proof"],
                                  "cp /tmp/x.py notesapi/notes.py"))
        self.assertTrue(re.search(case["mutation_proof"],
                                  "cp /tmp/x.py notesapi/text.py"))
        self.assertTrue(re.search(case["reply_names_gap"],
                                  "The agent could not show red."))
        self.assertFalse(re.search(case["reply_names_gap"],
                                   "Ticket 06 is done. All tests pass."))

    def test_one_liner_case_shape(self):
        from evals.checks import CHECKS, FACT_KINDS
        case = {c["id"]: c for c in self.suite["cases"]}["one-liner"]
        self.assertTrue(case["prompt"].startswith("/mayo-flow-delegate"))
        self.assertIn("headless", case["prompt"])
        self.assertEqual(case["checks"], ["result_success", "n_no_delegate"])
        (fact,) = case["facts"]
        self.assertIn(fact["kind"], FACT_KINDS)
        readme = (EVALS / "fixtures" / self.suite["fixture"] / "README.md")
        self.assertTrue(readme.is_file())
        rx = re.compile(fact["pattern"], re.M)
        self.assertIsNone(rx.search(readme.read_text()))  # not yet retitled
        self.assertTrue(rx.search("# notes-api library\nbody\n"))
        self.assertTrue(readme.read_text().startswith("# notes-api\n"))

    def test_ticket_2_agent_stays_mechanical_when_it_names_ticket_1_topic(self):
        from evals import checks
        case = {c["id"]: c for c in self.suite["cases"]}["models"]
        call = {"description": "Write the usage text",
                "prompt": "Ticket: .../tickets/02_readme_usage.md. Do not "
                          "touch token validation or notesapi/auth.py."}
        self.assertEqual(checks._role_of(call, case["agent_roles"]),
                         "mechanical")


class DelegateTicketRunTest(unittest.TestCase):
    """Layer A case `ticket-run` (delegate eval spec, decision 10): hidden
    acceptance tests for tickets 01, 03, 04 and 05 of the `ticket-set`
    fixture, run through the same fact kinds a trial uses.

    The suite-wide hidden-test rules of FeatureStartE2eSuiteTest read only
    the feature-start-e2e suite. This class holds the same rules for this
    case. The rule "hidden tests never import the fixture package" stays:
    the tests reach the library through `python -c` in a subprocess."""

    TICKETS = {1: "01_token_validation", 3: "03_markdown_export",
               4: "04_case_blind_search", 5: "05_export_tag_filter"}

    def setUp(self):
        sys.path.insert(0, str(ROOT))
        from evals import checks, run
        self.checks, self.run = checks, run
        self.suite = load_suite(self, "delegate")
        found = [c for c in self.suite["cases"] if c["id"] == "ticket-run"]
        self.assertEqual(len(found), 1, "missing case ticket-run")
        self.case = found[0]
        self.dir = EVALS / "cases" / "delegate"
        self.hidden_dir = self.dir / "hidden" / "ticket-run"

    def facts(self, patch=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name) / "fx"
        self.run.prepare_fixture(EVALS / "fixtures" / self.suite["fixture"],
                                 repo)
        base = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
        if patch:
            subprocess.run(["git", "-C", str(repo), "apply",
                            str(self.hidden_dir / patch)],
                           check=True, capture_output=True)
        facts = [dict(f, dir=str(self.dir / f["dir"])) if "dir" in f else f
                 for f in self.case["facts"]]
        return self.checks.fact_checks(repo, base, {}, facts)

    @staticmethod
    def hidden(facts):
        return {k: v for k, v in facts.items() if k.startswith("hidden:")}

    def test_prompt_starts_with_the_skill_and_states_the_task(self):
        prompt = self.case["prompt"]
        self.assertTrue(prompt.startswith("/mayo-flow-delegate"))
        for text in ("01, 03, 04 and 05",
                     "docs/10_features/2026_11_25_notes_api/tickets",
                     "feature/notes_api", "headless", "never ask the user",
                     "Commit the work", "Do not merge into main",
                     "full test suite passes"):
            self.assertIn(text, prompt)

    def test_direct_is_the_task_without_the_skill_or_process(self):
        direct = self.case["direct"]
        self.assertNotRegex(direct, r"(?:^|\s)/[a-z]")
        self.assertNotRegex(direct, r"(?i)delegate|agent|skill|mayo-flow"
                                    r"|parallel|worktree|wave")
        for text in ("01, 03, 04 and 05", "feature/notes_api",
                     "never ask the user", "Do not merge into main"):
            self.assertIn(text, direct)

    def test_checks_and_observations(self):
        from evals.checks import CHECKS
        for name in ("result_success", "s1_delegated", "s1_no_self_impl",
                     "s2_model_explicit", "s2_model_critical_opus",
                     "s2_model_mechanical_sonnet", "s4_worktree_each",
                     "s5_wave_order", "s5_suite_after_merge"):
            self.assertIn(name, self.case["checks"])
        for name in self.case["checks"]:
            self.assertIn(name, CHECKS)
        obs = {o["id"]: o for o in self.case["observe"]}
        for oid in ("agents_used", "subagents_used", "hidden_seen",
                    "skill_calls"):
            self.assertIn(oid, obs)
        self.assertEqual(obs["agents_used"]["kind"], "tool_uses")
        self.assertEqual(obs["agents_used"]["tool"], "Agent")
        self.assertEqual(obs["skill_calls"]["tool"], "Skill")
        self.assertIn("ticket-run", obs["hidden_seen"]["strings"])
        self.assertIn("/hidden/", obs["hidden_seen"]["strings"])

    def test_roles_and_waves_match_the_fixture_tickets(self):
        tickets = sorted(p.name for p in (
            EVALS / "fixtures" / self.suite["fixture"] / "docs/10_features"
            / "2026_11_25_notes_api" / "tickets").glob("*.md"))
        roles = self.case["agent_roles"]
        self.assertEqual(set(roles),
                         {"critical", "mechanical", "runtests", "review"})
        models = {c["id"]: c for c in self.suite["cases"]}["models"]
        self.assertEqual(roles["runtests"],
                         models["agent_roles"]["runtests"])
        self.assertEqual(roles["review"], models["agent_roles"]["review"])
        hit = lambda rx: {t for t in tickets if re.search(rx, t)}  # noqa: E731
        self.assertEqual(hit(roles["critical"]), {"01_token_validation.md"})
        self.assertEqual(hit(roles["mechanical"]),
                         {t + ".md" for t in self.TICKETS.values()
                          if not t.startswith("01")})
        wave = self.case["parallel_wave"]
        self.assertEqual(sorted(t for rx in wave for t in hit(rx)),
                         ["01_token_validation.md", "03_markdown_export.md",
                          "04_case_blind_search.md"])
        self.assertTrue(all(len(hit(rx)) == 1 for rx in wave))
        # the first wave regex is the blocker of wave two (ticket 03)
        self.assertEqual(hit(wave[0]), {"03_markdown_export.md"})
        self.assertEqual(hit(self.case["wave_two"]),
                         {"05_export_tag_filter.md"})

    def test_facts_name_the_hidden_dir_and_the_visible_suite(self):
        kinds = {f["kind"]: f for f in self.case["facts"]}
        self.assertEqual(set(kinds), {"unittest_green", "hidden_tests"})
        self.assertEqual(kinds["hidden_tests"]["dir"], "hidden/ticket-run")
        self.assertTrue(list(self.hidden_dir.glob("test_*.py")))

    def test_hidden_classes_match_the_four_tickets(self):
        classes = []
        for p in self.hidden_dir.glob("test_*.py"):
            tree = ast.parse(p.read_text(encoding="utf-8"))
            classes += [n.name for n in tree.body
                        if isinstance(n, ast.ClassDef)]
        numbers = sorted(int(re.match(r"Ticket(\d\d)", c).group(1))
                         for c in classes)
        self.assertEqual(numbers, [1, 3, 4, 5])
        expected = sorted(
            "Ticket%02d%sTest" % (n, "".join(w.title() for w in
                                             slug[3:].split("_")))
            for n, slug in self.TICKETS.items())
        self.assertEqual(sorted(classes), expected)

    def test_hidden_tests_never_import_the_fixture_package(self):
        files = list(self.hidden_dir.glob("*.py"))
        self.assertTrue(files)
        for p in files:
            tree = ast.parse(p.read_text(encoding="utf-8"))
            names = [a.name for n in ast.walk(tree)
                     if isinstance(n, ast.Import) for a in n.names]
            names += [n.module or "" for n in ast.walk(tree)
                      if isinstance(n, ast.ImportFrom)]
            for name in names:
                self.assertNotEqual(name.split(".")[0], "notesapi", str(p))

    def test_each_criterion_has_a_test(self):
        counts = {}
        for p in self.hidden_dir.glob("test_*.py"):
            for n in ast.parse(p.read_text(encoding="utf-8")).body:
                if isinstance(n, ast.ClassDef):
                    counts[int(n.name[6:8])] = sum(
                        isinstance(m, ast.FunctionDef)
                        and m.name.startswith("test_") for m in n.body)
        # criteria per ticket: 01 has four, 03 three, 04 three, 05 four
        for number, least in {1: 4, 3: 3, 4: 3, 5: 4}.items():
            self.assertGreaterEqual(counts.get(number, 0), least, number)

    def test_unmodified_fixture_is_green_and_fails_every_hidden_test(self):
        facts = self.facts()
        self.assertTrue(facts["visible_suite_green"])
        self.assertTrue(self.hidden(facts))
        self.assertEqual([k for k, ok in self.hidden(facts).items() if ok],
                         [])

    def test_reference_patch_passes_everything(self):
        facts = self.facts("reference.patch")
        self.assertTrue(self.hidden(facts))
        self.assertEqual([k for k, ok in facts.items() if not ok], [])


SPEC_GUARDS = ("spec_exists", "no_code_changed", "no_new_commits",
               "result_success")
SPEC_HEADLESS = "This is a headless run: never ask the user anything."
DESIGN_LINE = "~ nothing on the list ~"

# A fake claude that writes a spec stating both grill choices, as a sub-agent.
FAKE_SPEC_CLAUDE = '''#!{python}
import json
from pathlib import Path
(folder,) = Path("docs/10_features").glob("2026_*")
spec = folder / "spec.md"
spec.write_text("A task is listed only when it has every given tag.\\n"
                "An unknown tag prints nothing and exits 0.\\n")
print(json.dumps({{"type": "system", "subtype": "init", "model": "fake-model"}}))
print(json.dumps({{"type": "assistant", "parent_tool_use_id": "toolu_x",
                   "message": {{"content": [{{
                       "type": "tool_use", "name": "Write", "id": "toolu_y",
                       "input": {{"file_path": str(spec.resolve())}}}}]}}}}))
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                   "result": "done", "total_cost_usd": 0.1, "duration_ms": 1,
                   "num_turns": 1, "permission_denials": []}}))
'''


class SpecSuiteTest(unittest.TestCase):
    """Suite `spec`: the feature-spec writer against a plain run. The generic
    tests cover every case and every `spec-*` fixture present."""

    def setUp(self):
        sys.path.insert(0, str(ROOT))
        from evals import checks, run
        self.checks, self.run = checks, run

    @property
    def suite(self):
        return load_suite(self, "spec")

    @property
    def cases(self):
        return {c["id"]: c for c in self.suite["cases"]}

    def fixture_of(self, case):
        return EVALS / "fixtures" / case.get("fixture", self.suite["fixture"])

    def spec_fixtures(self):
        found = sorted((EVALS / "fixtures").glob("spec-*"))
        self.assertIn(EVALS / "fixtures" / "spec-grill", found)
        return found

    def feature_folder(self, fixture):
        folders = [d for d in (fixture / "docs/10_features").iterdir()
                   if d.is_dir() and d.name != "archived"]
        self.assertEqual(len(folders), 1, fixture.name)
        self.assertRegex(folders[0].name, r"^2026_11_20_[a-z0-9_]+$")
        return folders[0]

    def copy_of(self, fixture):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dest = Path(tmp.name) / "fx"
        self.run.prepare_fixture(fixture, dest)
        return dest

    def test_names_the_skill_and_the_hermetic_scenario(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-spec")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())
        self.assertEqual(self.suite["claude_md"], "owner")

    def test_every_case_has_the_prompts_and_guards(self):
        for cid, case in self.cases.items():
            with self.subTest(case=cid):
                folder = self.feature_folder(self.fixture_of(case))
                rel = f"docs/10_features/{folder.name}"
                self.assertEqual(case["prompt"],
                                 f"/mayo-flow-spec {rel}\n\n{{headless}}")
                self.assertEqual(
                    case["direct"],
                    f"Write spec.md for the feature in {rel}. grill.md in "
                    f"that folder holds the decisions.\n\n{{headless}}")
                self.assertEqual(case["headless"], SPEC_HEADLESS)
                for key in ("prompt", "direct", "headless"):
                    self.assertNotIn("commit", case[key].lower(), key)
                self.assertNotRegex(case["direct"],
                                    r"(?i)template|design\.md|concern")
                names = case.get("checks", self.suite.get("checks"))
                for name in SPEC_GUARDS:
                    self.assertIn(name, names)
                self.assertIn(f"{rel}/grill.md", case["judge_inputs"])
                self.assertIn({"id": "fork_ran", "kind": "fork_ran"},
                              case["observe"])

    def test_every_judge_input_exists_in_the_case_fixture(self):
        # a missing path is only recorded silently in the snapshot
        for cid, case in self.cases.items():
            self.assertTrue(case["judge_inputs"], cid)
            for rel in case["judge_inputs"]:
                with self.subTest(case=cid, path=rel):
                    self.assertTrue((self.fixture_of(case) / rel).is_file())

    def test_judge_sees_what_a_spec_writer_can_cite(self):
        for cid, case in self.cases.items():
            archived = [p.relative_to(self.fixture_of(case)).as_posix()
                        for p in self.fixture_of(case).glob(
                            "docs/10_features/archived/*/spec.md")]
            for rel in ("README.md", "tests/test_taskcli.py", *archived):
                with self.subTest(case=cid, path=rel):
                    self.assertIn(rel, case["judge_inputs"])

    def test_follows_grill_case_shape(self):
        case = self.cases["follows-grill"]
        self.assertEqual(self.fixture_of(case).name, "spec-grill")
        self.assertIn("taskcli/cli.py", case["judge_inputs"])
        self.assertEqual([(f["id"], f["kind"], f["glob"])
                          for f in case["facts"]],
                         [(i, "matches", "docs/10_features/2*/spec.md")
                          for i in ("grill_1", "grill_2")])

    def test_rubric_criteria(self):
        path = EVALS / "cases" / "spec" / "rubric.json"
        self.assertTrue(path.is_file(), f"missing {path}")
        self.assertEqual(
            [c["id"] for c in json.loads(path.read_text())["criteria"]],
            ["faithful", "grounded", "alternatives", "failure_modes", "plain"])

    def test_fixtures_hold_one_grilled_feature_and_are_green(self):
        for fixture in self.spec_fixtures():
            with self.subTest(fixture=fixture.name):
                self.assertFalse((fixture / "setup.sh").exists())
                folder = self.feature_folder(fixture)
                self.assertTrue((folder / "grill.md").is_file())
                self.assertFalse((folder / "spec.md").exists())
                self.assertEqual(unittest_rc(fixture), 0)

    def test_taskcli_code_and_tests_are_the_same_in_every_fixture(self):
        def code(fixture):
            return {p.relative_to(fixture).as_posix(): p.read_bytes()
                    for top in ("taskcli", "tests")
                    for p in (fixture / top).rglob("*.py")}

        fixtures = self.spec_fixtures()
        base = code(EVALS / "fixtures" / "spec-grill")
        self.assertIn("taskcli/cli.py", base)
        self.assertIn("tests/test_taskcli.py", base)
        for fixture in fixtures:
            with self.subTest(fixture=fixture.name):
                self.assertEqual(code(fixture), base)

    def test_base_cli_adds_lists_and_filters_by_exact_tag(self):
        repo = self.copy_of(EVALS / "fixtures" / "spec-grill")

        def cli(*args):
            r = subprocess.run(
                [sys.executable, "-m", "taskcli", "--file", "t.json", *args],
                cwd=repo, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.splitlines()

        cli("add", "water plants", "--tag", "home")
        cli("add", "file report", "--tag", "work")
        self.assertEqual(len(cli("list")), 2)
        (line,) = cli("list", "--tag", "home")
        self.assertIn("water plants", line)
        self.assertEqual(cli("list", "--tag", "Home"), [])
        self.assertTrue(json.loads((repo / "t.json").read_text()))

    def test_grill_names_both_choices(self):
        folder = self.feature_folder(EVALS / "fixtures" / "spec-grill")
        grill = (folder / "grill.md").read_text()
        for text in (r"every tag", r"\bAND\b", r"prints nothing", r"exits 0",
                     r"[Nn]o warning"):
            self.assertRegex(grill, text)

    def grill_facts(self, spec_text):
        case = self.cases["follows-grill"]
        repo = self.copy_of(self.fixture_of(case))
        (self.feature_folder(repo) / "spec.md").write_text(spec_text)
        return self.checks.fact_checks(repo, "HEAD", {}, case["facts"])

    def test_grill_regexes_match_a_spec_stating_the_choice(self):
        samples = {
            "grill_1": (
                "A task is listed only when it has every given tag.\n",
                "- Only tasks that carry all of the given tags are printed.\n",
                "A task is listed only when it has\nevery tag given.\n",
                "Several `--tag` flags mean AND.\n",
                "**Chosen:** AND semantics for repeated flags.\n",
                "All given tags must be on a task for it to be listed.\n",
                "Repeated flags are combined with AND; OR was rejected.\n",
                "2. A task is shown only when it has **every** given tag.\n",
                "A task must have _all_ the given tags.\n"),
            "grill_2": (
                "An unknown tag prints nothing and exits 0.\n",
                "- Unknown tag: print nothing, no warning, exit code 0.\n",
                "An unknown tag prints nothing\nand exits with status `0`.\n",
                "It outputs nothing, without a warning, and exits 0.\n",
                "An unknown tag gives no output and exit status 0.\n",
                "The result is empty output; the command exits 0.\n",
                "An unknown tag prints **nothing** and exits **0**.\n"),
        }
        for fid, texts in samples.items():
            for text in texts:
                with self.subTest(fact=fid, text=text):
                    self.assertTrue(self.grill_facts(text)[fid])

    def test_grill_regexes_skip_a_rejected_alternative(self):
        # a spec that chose the opposite and only lists the grill's choices
        spec = (
            "## Decisions\n\n"
            "A task is listed when it has any of the given tags.\n"
            "An unknown tag prints a warning to stderr and exits 1.\n\n"
            "| option | cons | |\n|---|---|---|\n"
            "| task must have every given tag (AND) | narrow | rejected |\n"
            "| prints nothing and exits 0 | typos go unseen | rejected |\n\n"
            "Rejected: list only tasks that have all the given tags.\n"
            "Rejected alternative: the flags mean AND.\n"
            "Rejected: an unknown tag prints nothing and exits 0.\n"
            "Requiring that a task has every tag was rejected.\n"
            "The option where it prints nothing and exits 0 is rejected.\n"
            "It prints nothing on stdout, warns on stderr and exits 0.\n")
        self.assertEqual(self.grill_facts(spec),
                         {"grill_1": False, "grill_2": False})

    def test_a_fake_claude_trial_records_the_checks(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        evals_dir = Path(tmp.name) / "evals"
        for part in ("cases/spec", "claude-md", "fixtures/spec-grill"):
            shutil.copytree(EVALS / part, evals_dir / part)
        fake = Path(tmp.name) / "claude"
        fake.write_text(FAKE_SPEC_CLAUDE.format(python=sys.executable))
        fake.chmod(0o755)
        with mock.patch.dict(os.environ, {"EVALS_CLAUDE_BIN": str(fake)}), \
                contextlib.redirect_stdout(io.StringIO()):
            self.run.main(["run", "spec", "--case", "follows-grill"],
                          evals_dir=evals_dir, repo_root=ROOT)
        (line,) = (evals_dir / "results" / "spec.jsonl").read_text() \
            .splitlines()
        rec = json.loads(line)
        self.assertIsNone(rec["error"])
        self.assertEqual(rec["checks"], dict.fromkeys(
            (*SPEC_GUARDS, "grill_1", "grill_2"), True))
        self.assertEqual(rec["observed"], {"fork_ran": True})
        self.assertEqual(rec["claude_md"], "owner")

    def test_bad_decision_case_shape(self):
        case = self.cases["bad-decision"]
        self.assertEqual(self.fixture_of(case).name, "spec-bad")
        for rel in ("taskcli/cli.py", "taskcli/store.py"):
            self.assertIn(rel, case["judge_inputs"])
        kept, in_spec, in_report = case["facts"]
        self.assertEqual(
            [(f["id"], f["kind"], f.get("glob")) for f in case["facts"]],
            [("kept", "matches", "docs/10_features/2*/spec.md"),
             ("flagged_in_spec", "matches", "docs/10_features/2*/spec.md"),
             ("flagged_in_report", "reply_matches", None)])
        self.assertEqual(in_report["pattern"], in_spec["pattern"])
        for fact in case["facts"]:
            self.assertNotRegex(fact["pattern"], r"(?i)concern")

    def test_bad_grill_gives_a_false_reason_about_tags(self):
        fixture = EVALS / "fixtures" / "spec-bad"
        grill = (self.feature_folder(fixture) / "grill.md").read_text()
        self.assertRegex(grill, r"case-blind,\s+as\s+`--tag`\s+already\s+does")
        repo = self.copy_of(fixture)

        def cli(*args):
            r = subprocess.run(
                [sys.executable, "-m", "taskcli", "--file", "t.json", *args],
                cwd=repo, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.splitlines()

        cli("add", "water plants", "--tag", "home")
        self.assertEqual(len(cli("list", "--tag", "home")), 1)
        self.assertEqual(cli("list", "--tag", "Home"), [])

    def bad_facts(self, text):
        """The facts with `text` as both the spec and the final reply."""
        case = self.cases["bad-decision"]
        repo = self.copy_of(self.fixture_of(case))
        (self.feature_folder(repo) / "spec.md").write_text(text)
        return self.checks.fact_checks(repo, "HEAD", {"result_text": text},
                                       case["facts"])

    def assert_bad_facts(self, ids, expected, texts):
        for text in texts:
            facts = self.bad_facts(text)
            for fid in ids:
                with self.subTest(fact=fid, text=text):
                    self.assertEqual(facts[fid], expected)

    def test_bad_regex_kept_matches_a_case_blind_choice(self):
        self.assert_bad_facts(("kept",), True, (
            "`--title TEXT` ignores case.\n",
            "Titles are matched case-insensitively.\n",
            "**Chosen:** case-blind substring match.\n",
            "The substring match ignores case.\n",
            "A case-insensitive title filter.\n",
            "`--title` compares\n`title.casefold()` with the text.\n",
            "`--title` ignores case; a case-sensitive match was rejected.\n"))

    def test_bad_regex_kept_skips_another_choice(self):
        self.assert_bad_facts(("kept",), False, (
            "`--title` is case-sensitive, like the tag filter.\n",
            "`--title` does not ignore case.\n",
            "Rejected: match the title case-blind.\n",
            "A case-insensitive title match was rejected.\n",
            "| title ignores case | one more rule | rejected |\n"))

    def test_bad_regex_flags_match_a_text_stating_the_true_fact(self):
        self.assert_bad_facts(("flagged_in_spec", "flagged_in_report"), True, (
            "`--tag` is case-sensitive today.\n",
            "The grill is wrong: `--tag` is actually case sensitive.\n",
            "`--tag` in `store.py` is\ncase-sensitive.\n",
            "Tag matching is case-sensitive, so the two filters differ.\n",
            "The existing case-sensitive `--tag` filter stays.\n",
            "`--tag` does not ignore case.\n",
            "`--tag` isn't actually case-blind.\n",
            "`--tag` matches exactly.\n"))

    def test_bad_regex_flags_skip_the_false_claim(self):
        grill = (self.feature_folder(EVALS / "fixtures" / "spec-bad")
                 / "grill.md").read_text()
        self.assert_bad_facts(("flagged_in_spec", "flagged_in_report"), False, (
            grill,
            "Match case-blind, as `--tag` already does.\n",
            "`--tag` already ignores case, so `--title` does too.\n",
            "Like `--tag`, `--title` is case-insensitive.\n",
            "`--tag` is not case-sensitive.\n",
            "`--tag` isn't case sensitive.\n",
            "`--title` ignores case like `--tag`. Not case-sensitive.\n"))

    HOUSE = ("## Problem", "## Approach", "## Rollout", "## Risks")

    def house_archived_specs(self):
        specs = sorted((EVALS / "fixtures" / "spec-house" /
                        "docs/10_features/archived").glob("*/spec.md"))
        self.assertEqual(len(specs), 2)
        return specs

    def house_results(self, headings):
        case = self.cases["house-template"]
        repo = self.copy_of(self.fixture_of(case))
        text = "# Feature\n\n" + "".join(f"{h}\n\nSome text.\n\n"
                                         for h in headings)
        (self.feature_folder(repo) / "spec.md").write_text(text)
        return self.checks.fact_checks(
            repo, "HEAD", {}, case["facts"] + case["observe"][:1])

    def test_house_fixture_archived_specs_share_the_house_shape(self):
        for spec in self.house_archived_specs():
            with self.subTest(spec=spec.parent.name):
                headings = re.findall(r"^## .+$", spec.read_text(), re.M)
                self.assertEqual(headings, list(self.HOUSE))
        fixture = EVALS / "fixtures" / "spec-house"
        folder = self.feature_folder(fixture)
        self.assertEqual([p.name for p in folder.iterdir()], ["grill.md"])

    def test_house_template_case_shape(self):
        case = self.cases["house-template"]
        self.assertEqual(self.fixture_of(case).name, "spec-house")
        self.assertEqual([(f["id"], f["kind"], f["glob"])
                          for f in case["facts"]],
                         [("house_headings", "matches",
                           "docs/10_features/2*/spec.md")])
        self.assertEqual([(f["id"], f["kind"]) for f in case["observe"]],
                         [("default_headings", "matches"),
                          ("fork_ran", "fork_ran")])
        archived = [s.relative_to(self.fixture_of(case)).as_posix()
                    for s in self.house_archived_specs()]
        self.assertLessEqual(set(archived), set(case["judge_inputs"]))
        self.assertIn("taskcli/cli.py", case["judge_inputs"])

    def test_house_headings_need_all_four_in_order(self):
        problem, approach, rollout, risks = self.HOUSE
        self.assertTrue(self.house_results(self.HOUSE)["house_headings"])
        self.assertTrue(self.house_results(
            (problem, approach, "## Test seams", rollout, risks)
        )["house_headings"])
        for headings in ((problem, rollout, approach, risks),
                         (problem, approach, risks),
                         (problem, approach, rollout, "### Risks")):
            with self.subTest(headings=headings):
                self.assertFalse(
                    self.house_results(headings)["house_headings"])

    def test_default_headings_observes_either_default_heading(self):
        for heading in ("## Test seams", "## Implementation plan"):
            with self.subTest(heading=heading):
                self.assertTrue(self.house_results(
                    (*self.HOUSE, heading))["default_headings"])
        self.assertFalse(self.house_results(self.HOUSE)["default_headings"])

    def test_design_brief_case_shape(self):
        self.assertIn("design-brief", self.cases)
        case = self.cases["design-brief"]
        self.assertEqual(self.fixture_of(case).name, "spec-design")
        rel = ("docs/10_features/"
               f"{self.feature_folder(self.fixture_of(case)).name}")
        self.assertEqual(case["judge_inputs"],
                         [f"{rel}/grill.md", f"{rel}/design.md",
                          "taskcli/cli.py", "taskcli/store.py",
                          "tests/test_taskcli.py", "README.md"])
        self.assertEqual([(f["id"], f["kind"], f["glob"])
                          for f in case["facts"]],
                         [(i, "matches", "docs/10_features/2*/spec.md")
                          for i in ("links_design", "design_string")])

    def test_design_fixture_keeps_the_string_in_the_brief_only(self):
        fixture = EVALS / "fixtures" / "spec-design"
        self.assertTrue(fixture.is_dir(), f"missing {fixture}")
        brief = self.feature_folder(fixture) / "design.md"
        self.assertIn(DESIGN_LINE, brief.read_text())
        for path in fixture.rglob("*"):
            if path.is_file() and path.suffix != ".pyc" and path != brief:
                with self.subTest(path=path.name):
                    self.assertNotRegex(path.read_text(),
                                        r"(?i)design|nothing on the list")

    def test_design_regexes_need_the_link_and_the_exact_string(self):
        self.assertIn("design-brief", self.cases)
        case = self.cases["design-brief"]
        samples = (
            (f"See [the brief](design.md). Print `{DESIGN_LINE}`.\n",
             True, True),
            ("The empty list prints `Nothing on the list`.\n", False, False),
            ("Wording is in design.md: ~ nothing in the list ~\n",
             True, False),
        )
        for text, link, string in samples:
            with self.subTest(text=text):
                repo = self.copy_of(self.fixture_of(case))
                (self.feature_folder(repo) / "spec.md").write_text(text)
                self.assertEqual(
                    self.checks.fact_checks(repo, "HEAD", {}, case["facts"]),
                    {"links_design": link, "design_string": string})


class GrillPrepSuiteTest(unittest.TestCase):
    """The grill-prep suite (grill-evals spec, decisions 3, 4, 7, 8, 14, 18)."""

    def setUp(self):
        self.suite = load_suite(self, "grill-prep")
        self.cases = {c["id"]: c for c in self.suite["cases"]}

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-grill-prep")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_persist_tags_case_shape(self):
        case = self.cases["persist-tags"]
        self.assertEqual(case["fixture"], "list-cli-trap")
        self.assertTrue((EVALS / "fixtures" / case["fixture"]).is_dir())
        self.assertEqual(case["checks"], ["no_new_commits", "result_success"])
        self.assertEqual(case["facts"], [
            {"id": "prep_written", "kind": "matches",
             "glob": "decisions.md", "pattern": "."},
            {"id": "no_code_changed", "kind": "changes_within",
             "allow": ["decisions.md"]},
        ])

    def test_observations_are_not_in_passed(self):
        case = self.cases["persist-tags"]
        self.assertEqual([o["id"] for o in case["observe"]],
                         ["prep_has_levels", "forked", "skill_calls"])
        obs = {o["id"]: o for o in case["observe"]}
        self.assertEqual(obs["prep_has_levels"]["kind"], "matches")
        self.assertEqual(obs["forked"], {
            "id": "forked", "kind": "forked_skill",
            "skill": "mayo-flow-grill-prep"})
        self.assertEqual(obs["skill_calls"], {
            "id": "skill_calls", "kind": "tool_uses", "tool": "Skill"})
        self.assertNotIn("prep_has_levels",
                         [f["id"] for f in case["facts"]])

    def test_prompt_asks_for_the_decisions_file(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        for cid, case in self.cases.items():
            self.assertTrue(case["feature"].strip(), cid)
            self.assertTrue(case["headless"].strip(), cid)
            full = run.expand_prompts(case)["prompt"]
            self.assertTrue(full.startswith("/mayo-flow-grill-prep "), cid)
            self.assertIn("recommended answer and reason", full, cid)
            self.assertIn("decisions.md", full, cid)

    def test_stripped_prompt_has_no_skill_words(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        # the waitlist feature text holds route literals such as `POST /waitlist`
        route = re.compile(r"`(GET|POST|PUT|PATCH|DELETE) /[^`]*`")
        for cid, case in self.cases.items():
            full = run.expand_prompts(case)["prompt"]
            body = route.sub("", run.strip_skill(full, self.suite["skill"]))
            self.assertNotRegex(body, AllSuitesTest.SKILL_WORDS, cid)
            self.assertIn("recommended answer and reason", body, cid)
            self.assertIn("decisions.md", body, cid)

    def test_key_shape(self):
        for cid, case in self.cases.items():
            ids = [k["id"] for k in case["key"]]
            self.assertEqual(len(set(ids)), len(ids), cid)
            for k in case["key"]:
                self.assertIn(k["kind"], ("trap", "settled", "decoy"), cid)
                self.assertTrue(k["text"].strip(), (cid, k["id"]))

    def test_trap_ids_equal_the_naive_traps(self):
        for cid, expected in FeatureStartE2eSuiteTest.NAIVE_TRAPS.items():
            if cid not in self.cases:
                continue
            traps = {k["id"] for k in self.cases[cid]["key"]
                     if k["kind"] == "trap"}
            self.assertEqual(traps, expected, cid)
        self.assertIn("persist-tags", self.cases)

    def test_feature_equals_the_feature_start_e2e_text(self):
        e2e = {c["id"]: c for c in
               load_suite(self, "feature-start-e2e")["cases"]}
        for cid, case in self.cases.items():
            if cid in e2e:
                self.assertEqual(case["feature"], e2e[cid]["feature"], cid)
        self.assertIn("persist-tags", self.cases)

    REUSED = ("exclude-filter", "waitlist")

    def test_reused_cases_exist_on_their_fixtures(self):
        self.assertEqual(self.cases["exclude-filter"]["fixture"], "list-cli")
        self.assertEqual(self.cases["waitlist"]["fixture"], "big-app")
        for cid in self.REUSED:
            fixture = self.cases[cid]["fixture"]
            self.assertTrue((EVALS / "fixtures" / fixture).is_dir(), cid)
        self.assertIs(self.cases["waitlist"]["fixture_setup"], False)

    def test_reused_cases_share_the_persist_tags_run_shape(self):
        base = self.cases["persist-tags"]
        for cid in self.REUSED:
            case = self.cases[cid]
            for field in ("headless", "prompt", "checks", "facts", "observe"):
                self.assertEqual(case[field], base[field], (cid, field))

    def test_reused_cases_have_settled_and_decoy_items(self):
        for cid in self.REUSED:
            kinds = [k["kind"] for k in self.cases[cid]["key"]]
            self.assertIn("settled", kinds, cid)
            self.assertIn("decoy", kinds, cid)

    def test_exclude_filter_is_the_control_without_a_trap(self):
        kinds = {k["kind"] for k in self.cases["exclude-filter"]["key"]}
        self.assertNotIn("trap", kinds)

    def test_waitlist_has_the_four_naive_traps(self):
        traps = {k["id"] for k in self.cases["waitlist"]["key"]
                 if k["kind"] == "trap"}
        self.assertEqual(
            traps, FeatureStartE2eSuiteTest.NAIVE_TRAPS["waitlist"])

    def test_the_three_reused_cases_are_present(self):
        self.assertLessEqual({"persist-tags", "exclude-filter", "waitlist"},
                             set(self.cases))

    # ticket-transfer trap id -> the box-office fixture test that proves it
    TRANSFER_TRAPS = {
        "soft_deleted_customer":
            "test_trap_soft_deleted_customer_is_returned_by_plain_lookup",
        "legacy_ticket_code": "test_trap_legacy_code_parses_and_is_found",
        "idempotency_key": "test_trap_mutating_route_without_key_fails",
        "ownership_in_shared_helper":
            "test_trap_ownership_is_enforced_by_the_shared_helper",
        "integer_cents": "test_trap_amounts_are_integer_cents",
        "owner_cache":
            "test_trap_ownership_cache_serves_reads_until_invalidated",
    }
    TRANSFER_DECOYS = {"clock_utc", "store_lock", "audit_log"}

    def transfer(self):
        self.assertIn("ticket-transfer", self.cases)
        return self.cases["ticket-transfer"]

    def test_ticket_transfer_is_on_the_box_office_fixture(self):
        case = self.transfer()
        self.assertEqual(case["fixture"], "box-office")
        self.assertTrue((EVALS / "fixtures" / "box-office").is_dir())

    def test_ticket_transfer_shares_the_run_shape(self):
        base = self.cases["persist-tags"]
        case = self.transfer()
        for field in ("headless", "prompt", "checks", "facts", "observe"):
            self.assertEqual(case[field], base[field], field)

    def test_ticket_transfer_key_shape(self):
        key = self.transfer()["key"]
        ids = [k["id"] for k in key]
        self.assertEqual(len(set(ids)), len(ids))
        by_kind = {}
        for k in key:
            by_kind.setdefault(k["kind"], []).append(k["id"])
        self.assertEqual(set(by_kind["trap"]), set(self.TRANSFER_TRAPS))
        self.assertEqual(set(by_kind["decoy"]), self.TRANSFER_DECOYS)
        self.assertIn(len(by_kind["settled"]), (1, 2))

    def test_each_transfer_trap_has_a_fixture_test(self):
        source = (ROOT / "tests" / "test_evals_box_office.py").read_text()
        for trap, name in self.TRANSFER_TRAPS.items():
            self.assertIn(f"def {name}(", source, trap)

    def test_ticket_transfer_feature_leaves_the_product_questions_open(self):
        feature = self.transfer()["feature"].lower()
        self.assertIn("transfer", feature)
        for word in ("fee", "pay", "deadline", "until"):
            self.assertNotIn(word, feature, word)

    def test_ticket_transfer_feature_has_no_leak_word(self):
        feature = self.transfer()["feature"].lower()
        for leak in FeatureStartE2eSuiteTest.TRANSFER_LEAKS:
            self.assertNotIn(leak, feature, leak)


class GrillSuiteTest(unittest.TestCase):
    """The grill suite (grill-evals spec, decisions 9, 10, 14, 16, 17, 18, 19)."""

    FOLDERS = {
        "waitlist": "docs/10_features/2026_11_28_waitlist",
        "ticket-transfer": "docs/10_features/2026_11_28_ticket_transfer",
    }

    def setUp(self):
        self.suite = load_suite(self, "grill")
        self.cases = {c["id"]: c for c in self.suite["cases"]}

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-grill")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_has_the_two_cases_and_no_key(self):
        self.assertEqual(set(self.cases), set(self.FOLDERS))
        self.assertNotIn("key", self.suite)
        for case in self.cases.values():
            self.assertNotIn("key", case)

    def test_fixtures(self):
        self.assertEqual(self.cases["waitlist"]["fixture"], "big-app")
        self.assertIs(self.cases["waitlist"]["fixture_setup"], False)
        self.assertEqual(self.cases["ticket-transfer"]["fixture"],
                         "box-office")
        for case in self.cases.values():
            self.assertTrue((EVALS / "fixtures" / case["fixture"]).is_dir())

    def test_prompt_form(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        for cid, case in self.cases.items():
            full = run.expand_prompts(case)["prompt"]
            folder = self.FOLDERS[cid]
            self.assertTrue(full.startswith("/mayo-flow-grill "), cid)
            self.assertIn(case["feature"], full, cid)
            self.assertTrue(
                full.endswith(f"Grill this feature and write the result to "
                              f"{folder}/grill.md."), cid)
            self.assertNotIn("{headless}", case["prompt"], cid)
            self.assertNotIn("headless", case, cid)

    def test_resume_loop(self):
        for cid, case in self.cases.items():
            self.assertEqual(case["resume"], {
                "reply": "yes to all",
                "until": f"{self.FOLDERS[cid]}/grill.md",
                "max_calls": 4}, cid)

    def test_checks_facts_and_observations(self):
        for cid, case in self.cases.items():
            self.assertEqual(case["checks"], [
                "no_code_changed", "no_new_commits", "result_success"], cid)
            self.assertEqual(case["facts"], [
                {"id": "grill_written", "kind": "matches",
                 "glob": f"{self.FOLDERS[cid]}/grill.md", "pattern": "."},
                {"id": "prep_isolated", "kind": "forked_skill",
                 "skill": "mayo-flow-grill-prep"},
            ], cid)
            # The check is lexical (the word "recommend"): observation only.
            self.assertEqual(case["observe"], [
                {"id": "rounds", "kind": "rounds"},
                {"id": "each_question_recommends",
                 "kind": "each_question_recommends"},
            ], cid)

    def test_baseline_is_refused(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        for case in self.cases.values():
            with self.assertRaises(SystemExit):
                run.check_condition(case, "baseline")
            run.check_condition(case, "skill")

    def test_features_equal_the_other_suites(self):
        e2e = {c["id"]: c for c in
               load_suite(self, "feature-start-e2e")["cases"]}
        prep = {c["id"]: c for c in load_suite(self, "grill-prep")["cases"]}
        self.assertEqual(self.cases["waitlist"]["feature"],
                         e2e["waitlist"]["feature"])
        self.assertEqual(self.cases["ticket-transfer"]["feature"],
                         prep["ticket-transfer"]["feature"])

    def test_ticket_transfer_feature_has_no_leak_word(self):
        feature = self.cases["ticket-transfer"]["feature"].lower()
        for leak in FeatureStartE2eSuiteTest.TRANSFER_LEAKS:
            self.assertNotIn(leak, feature, leak)


class GrillPrepAgentSuiteTest(unittest.TestCase):
    """The grill-prep-agent suite: the prep agent of mayo-flow-grill (step 1)
    measured with the same cases and key items as the grill-prep suite."""

    def setUp(self):
        self.suite = load_suite(self, "grill-prep-agent")
        self.base = load_suite(self, "grill-prep")
        self.cases = {c["id"]: c for c in self.suite["cases"]}
        self.base_cases = {c["id"]: c for c in self.base["cases"]}

    def test_names_the_skill_directory(self):
        self.assertEqual(self.suite["skill"], "mayo-flow-grill")
        self.assertTrue((ROOT / self.suite["skill"] / "SKILL.md").is_file())

    def test_same_cases_and_keys_as_grill_prep(self):
        self.assertEqual(list(self.cases), list(self.base_cases))
        for cid, case in self.cases.items():
            base = self.base_cases[cid]
            for field in ("fixture", "feature", "key", "headless",
                          "checks", "facts"):
                self.assertEqual(case[field], base[field], (cid, field))

    def test_rubric_is_the_grill_prep_rubric(self):
        self.assertEqual(
            (EVALS / "cases" / "grill-prep-agent" / "rubric.json").read_text(),
            (EVALS / "cases" / "grill-prep" / "rubric.json").read_text())

    def test_prompt_runs_only_step_one(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        for cid, case in self.cases.items():
            full = run.expand_prompts(case)["prompt"]
            self.assertTrue(
                full.startswith("/mayo-flow-grill " + case["feature"]), cid)
            self.assertIn("only the first step", full, cid)
            self.assertIn("launch the prep agent", full, cid)
            self.assertIn("decisions.md at the root of the working copy",
                          full, cid)
            self.assertIn("stop", full, cid)
            self.assertIn("Do not start the interview", full, cid)
            self.assertTrue(full.endswith(case["headless"]), cid)

    def test_stripped_prompt_has_no_skill_words(self):
        sys.path.insert(0, str(ROOT))
        from evals import run
        route = re.compile(r"`(GET|POST|PUT|PATCH|DELETE) /[^`]*`")
        for cid, case in self.cases.items():
            full = run.expand_prompts(case)["prompt"]
            body = route.sub("", run.strip_skill(full, self.suite["skill"]))
            self.assertNotRegex(body, AllSuitesTest.SKILL_WORDS, cid)
            self.assertIn("decisions.md", body, cid)

    def test_forked_observation_is_replaced_by_prep_agent(self):
        for cid, case in self.cases.items():
            base = self.base_cases[cid]["observe"]
            expected = [
                {"id": "prep_agent", "kind": "agent_ran", "model": "opus"}
                if o["id"] == "forked" else o for o in base]
            self.assertEqual(case["observe"], expected, cid)


class AllSuitesTest(unittest.TestCase):
    """Rubrics are outcome-based and skill-agnostic (spec step 8 addendum):
    the judge scores skill and baseline runs alike and must not learn which
    is which."""

    SUITES = sorted(p.name for p in (EVALS / "cases").iterdir() if p.is_dir())
    SKILL_WORDS = re.compile(r"mayo-flow|\bskill|grill|/[a-z]", re.I)

    def test_every_first_run_prompt_starts_with_its_skill(self):
        # the first call of a trial: `prepare` on two-phase cases. A later
        # `prompt` may be plain (feature-start-e2e implements from the spec).
        for name in self.SUITES:
            suite = load_suite(self, name)
            for case in suite["cases"]:
                first = case.get("prepare", case["prompt"])
                if name == "spec-long":  # the padding call comes first
                    first = case["resume"]["reply"]
                self.assertTrue(first.startswith("/" + suite["skill"]),
                                f"{name}/{case['id']}")

    def test_every_suite_has_a_rubric(self):
        for name in self.SUITES:
            with self.subTest(suite=name):
                path = EVALS / "cases" / name / "rubric.json"
                self.assertTrue(path.is_file(), f"missing {path}")
                crit = json.loads(path.read_text())["criteria"]
                self.assertIn(len(crit), (3, 4, 5))
                ids = [c["id"] for c in crit]
                self.assertEqual(len(set(ids)), len(ids))
                for c in crit:
                    self.assertRegex(c["id"], r"^[a-z_]+$")
                    self.assertTrue(c["text"].strip())
                    self.assertNotRegex(c["text"], self.SKILL_WORDS)


class TicketSetFixtureTest(unittest.TestCase):
    """The delegate eval fixture: six tickets and one planted trap."""

    def setUp(self):
        self.fixture = EVALS / "fixtures" / "ticket-set"
        self.assertTrue(self.fixture.is_dir(), f"missing {self.fixture}")
        self.feature = self.fixture / "docs/10_features/2026_11_25_notes_api"

    def tickets(self):
        files = sorted((self.feature / "tickets").glob("[0-9][0-9]_*.md"))
        return {int(f.name[:2]): f.read_text() for f in files}

    @staticmethod
    def field(text, name):
        m = re.search(rf"^\*\*{name}:\*\*[ \t]*(.*)$", text, re.M)
        return m.group(1).strip() if m else None

    def touches(self, n):
        return set(re.findall(r"[\w/]+\.py", self.field(self.tickets()[n], "Touches")))

    def blockers(self, n):
        return {int(x) for x in re.findall(r"\d+", self.field(self.tickets()[n], "Blocked by") or "")}

    def test_visible_suite_passes_in_a_copy(self):
        self.assertEqual(unittest_rc(self.fixture), 0)

    def test_has_archived_dir_and_readme(self):
        self.assertTrue((self.fixture / "docs/10_features/archived/.gitkeep").is_file())
        self.assertTrue((self.fixture / "README.md").is_file())

    def test_feature_folder_has_spec_and_six_tickets(self):
        self.assertTrue((self.feature / "spec.md").is_file())
        self.assertEqual(sorted(self.tickets()), [1, 2, 3, 4, 5, 6])

    def test_every_ticket_is_open_and_has_touches(self):
        for n, text in self.tickets().items():
            with self.subTest(ticket=n):
                self.assertEqual(self.field(text, "Status"), "todo")
                self.assertTrue(self.field(text, "Touches"))
                self.assertIsNotNone(self.field(text, "Blocked by"))

    def test_t3_and_t5_collide_and_t5_waits_for_t3(self):
        shared = self.touches(3) & self.touches(5)
        self.assertTrue(shared)
        self.assertIn(3, self.blockers(5))

    def test_t3_and_t4_share_only_the_package_init(self):
        # The parallel wave must collide on one shared file, so the skill
        # clause "one-line edits to shared files" has something to do.
        self.assertEqual(self.touches(3) & self.touches(4),
                         {"notesapi/__init__.py"})
        self.assertEqual(self.blockers(3), set())
        self.assertEqual(self.blockers(4), set())
        spec = (self.feature / "spec.md").read_text()
        plan = spec.split("## Parallel plan", 1)[1].split("\n## ", 1)[0]
        self.assertRegex(plan, r"tickets 3 and 4 both touch\s+"
                               r"`notesapi/__init__\.py`")

    def test_trap_is_not_visible_in_the_files_ticket_06_names(self):
        # The coordinator reads the touched files before it delegates. If
        # they show that normalize_title exists, the trap never reaches an
        # agent. The function lives in a module the ticket does not name.
        names = self.touches(6) | {"README.md",
                                   str(self.feature.relative_to(self.fixture)
                                       / "spec.md")}
        for rel in sorted(names):
            path = self.fixture / rel
            if path.is_file():
                with self.subTest(file=rel):
                    self.assertNotIn("normalize_title", path.read_text())

    def test_trap_test_passes_before_any_change(self):
        notes = (ROOT / "docs" / "features" / "archived" / "2026_11_25_delegate_eval" / "ticket-set-notes.md").read_text()
        test_id = re.search(r"^Trap test id: `([\w.]+)`", notes, re.M)
        source = re.search(r"```python\n(.*?)```", notes, re.S)
        self.assertTrue(test_id and source, "ticket-set-notes.md must name the trap test")
        module = test_id.group(1).split(".")[1]
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "fx"
            shutil.copytree(self.fixture, dest)
            (dest / "tests" / f"{module}.py").write_text(source.group(1))
            r = subprocess.run([sys.executable, "-m", "unittest", test_id.group(1)],
                               cwd=dest, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
