"""Eval runner CLI: `run <suite>`, `judge <suite>`, `decisions <suite>`,
`recall <suite>`, `recheck <suite>` and `report <suite>`.

suite.json shape: {"skill": "<skill dir>", "fixture": "<name>",
"checks": [<check names>], "cases": [{"id": ..., "prompt": ...}]}
"checks" (default: the feature-start set, see evals/checks.py) and "fixture"
may be overridden per case. An optional suite-level "allow_writes" lists
protected paths (relative to the fixture, e.g. ".claude/handoff.md") that
Write/Edit may change: see evals/allow_writes_hook.py.
An optional suite-level "claude_md" names a CLAUDE.md scenario
(evals/claude-md/<name>.md; `run --claude-md NAME` overrides it). With a
scenario every condition runs hermetic: see evals/mutant.py. Without one the
runs load the user's ~/.claude/.
The suite name (evals/cases/<suite>/) names the results file and traces;
"skill" is the skill directory under the repo root.
`--evals-dir DIR` swaps evals/ for another dir with the same layout (cases/,
fixtures/, results/, traces/): how a private suite stays out of this public repo.
The fixture source is evals/fixtures/<name>/ (an optional setup.sh in it
builds branches after the initial commit, see prepare_fixture).
"""
import argparse
import functools
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from evals import (block_skills_hook, judge, mutant as mutant_mod, record,
                   recheck, snapshot)
from evals.checks import CASE_TRACE_KEYS, Q_ITEM_RE, fact_checks, run_checks
from evals.claude_env import claude_env
from evals.report import load_results, render_report
from evals.skillref import WORKING_TREE
from evals.trace import UsageLimit, parse_trace, usage_limit

ALLOWED_TOOLS = "Bash Skill Agent Read Write Edit Glob Grep"
ALLOW_WRITES_HOOK = Path(__file__).resolve().parent / "allow_writes_hook.py"
BLOCK_SKILLS_HOOK = Path(__file__).resolve().parent / "block_skills_hook.py"

# Claude Code 2.1.327 has no verified way to run one skill version in
# isolation: --plugin-dir namespaces the skill (plugin:skill) while the
# user's own ~/.claude skill of the same name stays loaded, and skills that
# the skill calls (grill, spec, ...) would be missing from an isolated run.
REF_UNSUPPORTED = ("not supported yet: claude cannot be pointed at an "
                   "alternate skill version without shadowing or losing "
                   "~/.claude skills; only --skill-ref working-tree works")


def _git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True,
                   capture_output=True)


def _join(first, second):
    return f"{first}; {second}" if first else second


SETUP_SCRIPT = "setup.sh"


def prepare_fixture(source, dest, run_setup=True):
    """Copy the fixture into a fresh git repo on main (one initial commit).

    A fixture may ship a `setup.sh`: it is not copied, but run (bash, cwd =
    the copy) after the initial commit, to build branches or further commits.
    run_setup=False skips it (a case's `"fixture_setup": false`).
    """
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns(SETUP_SCRIPT))
    if not (dest / ".git").exists():
        _git(dest, "init", "-q", "-b", "main")
        _git(dest, "config", "user.email", "eval@example.com")
        _git(dest, "config", "user.name", "eval")
        _git(dest, "add", "-A")
        _git(dest, "commit", "-q", "-m", "chore: fixture")
    setup = Path(source).resolve() / SETUP_SCRIPT
    if run_setup and setup.is_file():
        subprocess.run(["bash", str(setup)], cwd=dest, check=True,
                       capture_output=True)


def strip_skill(prompt, skill):
    """The prompt without its leading `/<skill>` slash command (unchanged
    when it has none)."""
    head = f"/{skill}"
    if not (prompt.startswith(head)
            and prompt[len(head):len(head) + 1] in ("", " ", "\n")):
        return prompt
    return prompt[len(head):].lstrip()


def expand_prompts(case):
    """The case with `{feature}` and `{headless}` expanded in prepare, prompt
    and direct. Plain replace on those two names, so any other brace in the
    feature text stays as it is."""
    out = dict(case)
    for key in ("prepare", "prompt", "direct"):
        if key in out:
            for name in ("feature", "headless"):
                out[key] = out[key].replace("{%s}" % name, case.get(name, ""))
    return out


# skill: the prompt as written. baseline (one-phase cases) and casual and
# floor (two-phase cases): the prompt without its leading /<skill>, slash
# commands disabled and ~/.claude/skills unreadable (block_skills_hook.py).
# floor also skips phase 1, so phase 2 starts cold. baseline on a two-phase
# case needs a "direct" prompt: it skips phase 1 and runs that, as the last
# (only) call.
CONDITIONS = ("skill", "baseline", "casual", "floor")
TWO_PHASE_CONDITIONS = ("skill", "casual", "floor")


def check_condition(case, condition):
    """SystemExit if `condition` does not apply to `case`."""
    two_phase = "prepare" in case
    if (two_phase and condition not in TWO_PHASE_CONDITIONS
            and not (condition == "baseline" and "direct" in case)):
        raise SystemExit(f"case {case['id']} has two phases: use --condition "
                         f"skill, casual or floor, not {condition} (baseline "
                         f"needs a \"direct\" prompt)")
    if "resume" in case and condition == "baseline":
        raise SystemExit(f"case {case['id']} has a resume loop: --condition "
                         f"baseline has no interview to compare")
    if not two_phase and condition in ("casual", "floor"):
        raise SystemExit(f"--condition {condition} needs a two-phase case "
                         f"(with \"prepare\"); {case['id']} has none")


def _hook_settings(allow_writes, block_skills):
    """--settings JSON, or None when no hook is needed. allow_writes: a
    PermissionRequest hook that approves Write/Edit and Bash `rm` of those
    paths only (protected paths that acceptEdits still prompts for).
    block_skills: a PreToolUse hook that denies reads of ~/.claude/skills."""
    hooks = {}
    if allow_writes:
        command = shlex.join(
            [sys.executable, str(ALLOW_WRITES_HOOK), *allow_writes])
        hooks["PermissionRequest"] = [
            {"matcher": "Write|Edit|Bash",
             "hooks": [{"type": "command", "command": command}]}]
    if block_skills:
        command = shlex.join([sys.executable, str(BLOCK_SKILLS_HOOK)])
        hooks["PreToolUse"] = [
            {"matcher": "Bash|Read|Glob|Grep",
             "hooks": [{"type": "command", "command": command}]}]
    return json.dumps({"hooks": hooks}) if hooks else None


def _claude_cmd(claude_bin, prompt, *, model, budget, plain,
                allow_writes=(), extra=(), resume_id=None):
    cmd = [claude_bin, "-p", prompt, "--output-format", "stream-json",
           "--verbose", "--permission-mode", "acceptEdits",
           "--allowed-tools", ALLOWED_TOOLS]
    if resume_id:
        cmd += ["--resume", resume_id]
    settings = _hook_settings(allow_writes, block_skills=plain)
    if settings:
        cmd += ["--settings", settings]
    if plain:
        cmd.append("--disable-slash-commands")
    cmd += extra
    if model:
        cmd += ["--model", model]
    if budget:
        cmd += ["--max-budget-usd", str(budget)]
    return cmd


# A pending ScheduleWakeup keeps `claude -p` alive after its final result.
# When the trace is finished and stays quiet this long, the runner stops it.
SETTLE_SECONDS = 30


def _finished(trace_path):
    """True when the trace ends with a result event and no background task
    still runs (the last background_tasks_changed event lists none)."""
    last, tasks = None, []
    for line in Path(trace_path).read_text(encoding="utf-8").splitlines():
        try:
            last = json.loads(line)
        except ValueError:
            continue
        if last.get("subtype") == "background_tasks_changed":
            tasks = last.get("tasks") or []
    return bool(last) and last.get("type") == "result" and not tasks


def _invoke(cmd, repo, trace_path, timeout):
    """One claude call streaming into trace_path; an error string or None."""
    with open(trace_path, "w", encoding="utf-8") as out, \
            tempfile.TemporaryFile("w+") as err:
        proc = subprocess.Popen(cmd, cwd=repo, stdin=subprocess.DEVNULL,
                                stdout=out, stderr=err, text=True,
                                env=claude_env())
        start = quiet_since = time.monotonic()
        size = 0
        while proc.poll() is None:
            now = time.monotonic()
            if now - start >= timeout:
                proc.kill()
                proc.wait()
                return f"timeout after {timeout}s"
            if os.path.getsize(trace_path) != size:
                size, quiet_since = os.path.getsize(trace_path), now
            elif now - quiet_since >= SETTLE_SECONDS and _finished(trace_path):
                proc.kill()
                proc.wait()
                print(f"claude did not exit after its final result; stopped "
                      f"it ({trace_path})", file=sys.stderr)
                return None
            time.sleep(0.2)
        err.seek(0)
        stderr = err.read()
    if proc.returncode != 0:
        limit = usage_limit(_parse(trace_path).get("result_event"), stderr)
        if limit:
            raise UsageLimit(limit)
        return f"claude exited {proc.returncode}: {stderr[-300:]}"
    return None


def _phase(trace, trace_path, error):
    """What a two-phase record keeps of one phase."""
    return {"trace_path": trace_path, "cost_usd": trace.get("cost_usd"),
            "num_turns": trace.get("num_turns"),
            "duration_ms": trace.get("duration_ms"),
            "tokens": trace.get("tokens"), "error": error}


def _add(a, b):
    if a is None or b is None:
        return b if a is None else a
    if isinstance(a, dict):
        return {k: a.get(k, 0) + b.get(k, 0) for k in {**a, **b}}
    return a + b


def _both_phases(first, second):
    """Phase 2's trace summary with cost, turns, time and tokens summed over
    both phases, so a two-phase trial's top-level numbers are its total."""
    total = dict(second)
    for key in ("cost_usd", "num_turns", "duration_ms", "tokens"):
        total[key] = _add(first.get(key), second.get(key))
    total["permission_denials"] = (first.get("permission_denials", [])
                                   + second.get("permission_denials", []))
    return total


def _all_calls(traces):
    """The last trace summary with turns, time and tokens summed over all
    calls of a resume trial. The cost is not summed: the cost of a resumed
    call is cumulative, so the trial cost is the last cost reported."""
    total = functools.reduce(_both_phases, traces)
    costs = [t["cost_usd"] for t in traces if t.get("cost_usd") is not None]
    total["cost_usd"] = costs[-1] if costs else None
    return total


def _parse(trace_path):
    try:
        return parse_trace(trace_path)
    except Exception:  # noqa: BLE001  (empty or cut trace of a failed call)
        return {}


def _resume_trace(traces):
    """The summed trace of a resume trial (see `_all_calls`), with the events
    of every call and `replies`: one reply per call, in order."""
    total = _all_calls(traces)
    total["events"] = [e for t in traces for e in t.get("events", [])]
    total["replies"] = [t.get("result_text") or "" for t in traces]
    return total


def _reply_text(replies):
    """Every reply, each under a `--- reply N ---` line."""
    return "\n".join(f"--- reply {n} ---\n{r}"
                     for n, r in enumerate(replies, 1))


def _run_resume(resume, prompt, *, repo, trace_path, claude_bin, call,
                timeout):
    """The calls of a resume case: the first call runs `prompt`, each next
    one resumes the session with the reply. Stops when a file matches
    `until` and the last reply holds no `Q<n>` item, at `max_calls`, after a
    failed call, or when the budget or the time of the trial is used up. Each call gets the budget and the time
    that are left.
    Returns a list of (path, trace summary, error), one per call."""
    calls = []
    budget = float(call["budget"]) if call.get("budget") else None
    deadline = time.monotonic() + timeout
    spent = 0.0
    for n in range(1, resume["max_calls"] + 1):
        path = trace_path.with_name(f"{trace_path.stem}.call{n}.jsonl")
        time_left = deadline - time.monotonic()
        if n > 1 and (budget is not None and budget - spent <= 0
                      or time_left <= 0):
            break
        call_args = dict(call)
        if budget is not None:
            call_args["budget"] = f"{budget - spent:g}"
        if n == 1:
            cmd = _claude_cmd(claude_bin, prompt, **call_args)
        else:
            session_id = calls[-1][1].get("session_id")
            if not session_id:
                calls[-1] = calls[-1][:2] + (
                    "no session_id in the trace, cannot resume",)
                break
            cmd = _claude_cmd(claude_bin, resume["reply"],
                              resume_id=session_id, **call_args)
        error = _invoke(cmd, repo, path, time_left)
        summary = _parse(path)
        # The reported cost is cumulative over the session: keep the latest.
        spent = summary.get("cost_usd") or spent
        calls.append((path, summary, error))
        # A draft file may come before the user answers: wait for a reply
        # that holds no open question.
        asks = Q_ITEM_RE.search(summary.get("result_text") or "")
        if error or (any(repo.glob(resume["until"])) and not asks):
            break
    return calls


def run_trial(*, name, case, suite, suite_hash, trial, evals_dir, repo_root,
              claude_bin, model, budget, timeout, condition="skill",
              mutant=None, claude_md=None, scenario=None):
    """One trial. A case with "prepare" has two phases in the same working
    copy: phase 1 runs `prepare` (the earlier session, about to /clear),
    phase 2 runs `prompt` as a new claude call with no history.

    `claude_md` is the CLAUDE.md file of the run. With a `scenario` (its
    name) the run is hermetic: project settings only, `claude_md` copied
    into the fixture, and the skills too for the skill condition. Without
    one, the run loads ~/.claude/ (a mutant run copies `claude_md`)."""
    evals_dir = Path(evals_dir)
    case = expand_prompts(case)
    # fact dirs (hidden tests) are relative to the suite folder
    facts = [dict(f, dir=str(evals_dir / "cases" / name / f["dir"]))
             if "dir" in f else f for f in case.get("facts", [])]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    trace_path = evals_dir / "traces" / name / f"{case['id']}-{stamp}-{trial}.jsonl"
    trace_path.parent.mkdir(parents=True, exist_ok=True)
    phase1_path = trace_path.with_name(trace_path.stem + ".phase1.jsonl")
    rel = lambda p: p.relative_to(evals_dir.parent).as_posix()  # noqa: E731
    skill = suite["skill"]
    two_phase = "prepare" in case
    plain = condition != "skill"
    hermetic = mutant or scenario
    call = dict(model=model, budget=budget, plain=plain,
                allow_writes=suite.get("allow_writes", ()),
                extra=mutant_mod.SETTING_FLAGS if hermetic else ())
    installed_hash = None
    # The task without the skill: what a plain run gets, and the only prompt
    # the judge ever sees, so the judge cannot tell the condition.
    task = case.get("direct") or strip_skill(case["prompt"], skill)
    if two_phase and "direct" not in case:
        task = (f"Earlier session:\n{strip_skill(case['prepare'], skill)}\n\n"
                f"New session, after the context was cleared:\n{task}")

    error, phase1, first, resumed = None, None, {}, []
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "fixture"
        # Read the suite fixture only when the case has none: a suite may
        # set the fixture per case and have no top-level key.
        fixture = case["fixture"] if "fixture" in case else suite["fixture"]
        prepare_fixture(
            evals_dir / "fixtures" / fixture,
            repo, run_setup=case.get("fixture_setup", True))
        if hermetic and plain:
            # No skills to block in the fixture, and project settings hide
            # the user skills. block_skills_hook.py stays on: the files in
            # ~/.claude/skills are still readable by Bash or Read.
            mutant_mod.install_claude_md(repo, claude_md)
        elif hermetic:
            installed_hash = record.skill_hash(mutant_mod.install(
                repo, repo_root, skill,
                mutant_mod.resolve(evals_dir / "cases" / name, mutant)
                if mutant else None, claude_md))
        base = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                              check=True, capture_output=True,
                              text=True).stdout.strip()
        planted = mutant_mod.planted(repo) if hermetic else None
        if two_phase and condition not in ("floor", "baseline"):
            prepare = case["prepare"]
            p1_error = _invoke(_claude_cmd(
                claude_bin, strip_skill(prepare, skill) if plain else prepare,
                **call), repo, phase1_path, timeout)
            first = _parse(phase1_path)
            phase1 = _phase(first, rel(phase1_path), p1_error)
            if p1_error:
                error = f"phase 1 failed, phase 2 not run: {p1_error}"
        if error is None:
            last = (case["direct"] if condition == "baseline"
                    and "direct" in case else
                    strip_skill(case["prompt"], skill) if plain
                    else case["prompt"])
            if "resume" in case:
                resumed = _run_resume(
                    case["resume"], last, repo=repo, trace_path=trace_path,
                    claude_bin=claude_bin, call=call, timeout=timeout)
                trace_path = resumed[-1][0]
                error = next((e for _, _, e in resumed if e), None)
            else:
                error = _invoke(_claude_cmd(claude_bin, last, **call),
                                repo, trace_path, timeout)
        else:
            trace_path.touch()
        # Past this point the (expensive) claude call is done: never lose it.
        trace, checks, check_error, observed = {}, {}, None, {}
        try:
            trace = parse_trace(trace_path)
            if resumed:  # facts see every call, not only the last
                trace = _resume_trace([t for _, t, _ in resumed])
            for key in CASE_TRACE_KEYS:  # read by the delegate checks
                if key in case:
                    trace[key] = case[key]
        except Exception as e:  # noqa: BLE001
            check_error = e
        # Keep what the trial left, so a judge can score it after the fixture
        # is gone (see evals/snapshot.py). Before the checks: they may run
        # code that writes into the repo.
        try:
            snapshot.write_snapshot(
                snapshot.snapshot_path(trace_path),
                snapshot.take_snapshot(
                    repo, base, prompt=task,
                    result_text=_reply_text(trace.get("replies", [])) if resumed
                    else trace.get("result_text"),
                    inputs=case.get("judge_inputs"), planted=planted))
        except Exception as e:  # noqa: BLE001
            error = _join(error, f"snapshot failed: {e!r}")
        if check_error is None:
            try:
                checks = run_checks(
                    repo, trace, case.get("checks", suite.get("checks")))
                checks.update(fact_checks(repo, base, trace, facts))
                # observations see both phases' events
                observed = fact_checks(
                    repo, base,
                    dict(trace, events=first.get("events", [])
                         + trace.get("events", []),
                         phase1_events=first.get("events", [])),
                    case.get("observe", []))
            except Exception as e:  # noqa: BLE001
                check_error = e
        if check_error is not None:
            error = _join(error, f"checks failed: {check_error!r}")

    rel_trace = rel(trace_path)
    extra = {}
    if two_phase:
        extra = {"phase1": phase1,
                 "phase2": _phase(trace, rel_trace,
                                  "not run" if phase1 and phase1["error"]
                                  else error)}
        trace = _both_phases(first, trace)
    if resumed:
        # Each call's cost_usd is the raw value: cumulative over the session.
        extra = {"calls": [_phase(t, rel(p), e) for p, t, e in resumed]}
        trace = _resume_trace([t for _, t, _ in resumed])
    skill_dir = Path(repo_root) / skill
    try:
        rec = record.build_record(
            skill=skill, skill_version=record.skill_version(skill_dir),
            skill_hash=installed_hash or record.skill_hash(skill_dir),
            skill_ref=WORKING_TREE,
            case_id=case["id"], suite_hash=suite_hash, trial=trial,
            checks=checks, trace=trace, trace_path=rel_trace,
            error=error, condition=condition)
    except Exception as e:  # noqa: BLE001
        rec = record.build_record(
            skill=skill, skill_version=None, skill_hash=None,
            skill_ref=WORKING_TREE, case_id=case["id"], suite_hash=suite_hash,
            trial=trial, checks={}, trace=trace, trace_path=rel_trace,
            error=_join(error, f"record failed for {skill_dir}: {e!r}"),
            condition=condition)
    rec.update(extra)
    if "observe" in case:
        rec["observed"] = observed  # descriptive: never part of `passed`
    # suite_hash covers suite.json only, so the hidden tests get their own
    hidden = [Path(f["dir"]) for f in facts if f["kind"] == "hidden_tests"]
    if hidden and hidden[0].is_dir():
        rec["hidden_hash"] = record.skill_hash(hidden[0])
    if plain:
        rec["isolation"] = "skills-blocked"  # see block_skills_hook.py
        rec["skill_read"] = block_skills_hook.reads_a_skill(
            first.get("events", []) + trace.get("events", []))
    elif hermetic:
        rec["isolation"] = "project-sources"  # see evals/mutant.py
    if mutant:
        rec["mutant"] = mutant
    rec["claude_md"] = scenario or mutant_mod.USER
    rec["claude_md_hash"] = (record.file_hash(claude_md)
                             if claude_md and Path(claude_md).is_file()
                             else None)
    record.append_result(evals_dir / "results" / f"{name}.jsonl", rec)
    return rec


def _stop(limit, what):
    """End the batch: the usage limit makes every further call fail."""
    raise SystemExit(f"usage limit reached: {limit} - stopped before "
                     f"writing {what}; rerun after the reset")


def recall_suite(*, evals_dir, results_path, suite, claude_bin, model):
    """Label the key items of every unlabelled trial of `suite`."""
    suite_path = evals_dir / "cases" / suite / "suite.json"
    cases = json.loads(suite_path.read_text(encoding="utf-8"))["cases"]
    by_case = {c["id"]: c["key"] for c in cases if c.get("key")}
    for rec in judge.unrecalled(load_results(results_path), by_case, model):
        label = f"{rec['case_id']} trial {rec['trial']} ({rec['trace_path']})"
        if not snapshot.snapshot_path(
                evals_dir.parent / rec["trace_path"]).is_file():
            print(f"{label}: no snapshot, skipped")
            continue
        try:
            line = judge.judge_recall(
                evals_dir=evals_dir, trace_path=rec["trace_path"],
                key=by_case[rec["case_id"]], claude_bin=claude_bin,
                model=model)
        except UsageLimit as e:
            _stop(e, f"the recall of {label}")
        record.append_result(results_path, line)
        print(f"{label}: " + (f"recall error: {line['error']}"
                              if line["labels"] is None else
                              "recall labelled"))


def judge_and_record(trial_rec, *, results_path, evals_dir, rubric_path,
                     claude_bin, model):
    """Judge one trial, append the judge line, return a one-line summary."""
    j = judge.judge_trial(evals_dir=evals_dir,
                          trace_path=trial_rec["trace_path"],
                          rubric_path=rubric_path, claude_bin=claude_bin,
                          model=model, hermetic=judge.hermetic(trial_rec))
    record.append_result(results_path, j)
    if j["judge"] is None:
        return f"judge error: {j['error']}"
    return f"judge {judge.mean(j['judge']):.2f}"


def main(argv=None, *, evals_dir=None, repo_root=None, claude_md=None):
    here = Path(__file__).resolve().parent
    evals_dir = Path(evals_dir or here)
    repo_root = Path(repo_root or here.parent)

    p = argparse.ArgumentParser(prog="run.py")
    p.add_argument("--evals-dir", help="use this dir (with cases/, fixtures/, "
                   "results/, traces/) instead of evals/, e.g. a private "
                   "suite kept outside this public repo")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("skill", metavar="suite")
    r.add_argument("--trials", type=int, default=1)
    r.add_argument("--skill-ref", default=WORKING_TREE)
    r.add_argument("--model")
    r.add_argument("--max-budget-usd", default="5")
    r.add_argument("--timeout", type=int, default=900)
    r.add_argument("--condition", choices=CONDITIONS, default="skill",
                   help="skill, baseline (one-phase cases), or casual / "
                        "floor (two-phase cases)")
    r.add_argument("--baseline", action="store_true",
                   help="same as --condition baseline")
    r.add_argument("--case", action="append", metavar="ID",
                   help="run only this case; repeat to name more")
    r.add_argument("--mutant", help="run with a changed SKILL.md from "
                   "cases/<suite>/mutants/NAME, or `control` (the unchanged "
                   "one, same mode); skill condition only")
    r.add_argument("--claude-md", metavar="NAME",
                   help="run hermetic with evals/claude-md/NAME.md as the "
                        "CLAUDE.md; overrides the suite's \"claude_md\"")
    r.add_argument("--judge", action="store_true",
                   help="score each trial with the LLM judge (extra call)")
    r.add_argument("--judge-model", default=judge.DEFAULT_MODEL)
    j = sub.add_parser("judge", help="judge stored snapshots not yet judged")
    j.add_argument("skill", metavar="suite")
    j.add_argument("--judge-model", default=judge.DEFAULT_MODEL)
    d = sub.add_parser("decisions", help="label the open decisions of stored "
                       "snapshots (explicit or silent) not yet labelled")
    d.add_argument("skill", metavar="suite")
    d.add_argument("--judge-model", default="opus")
    c = sub.add_parser("recall", help="label the key items of stored "
                       "snapshots not yet labelled")
    c.add_argument("skill", metavar="suite")
    c.add_argument("--judge-model", default="opus")
    sub.add_parser("recheck", help="recompute stored reply checks from "
                   "local traces with the current evals/checks.py (no "
                   "model call)").add_argument("skill", metavar="suite")
    sub.add_parser("report").add_argument("skill", metavar="suite")
    args = p.parse_args(argv)
    if args.evals_dir:
        evals_dir = Path(args.evals_dir).resolve()

    results_path = evals_dir / "results" / f"{args.skill}.jsonl"
    if args.cmd == "report":
        suite_path = evals_dir / "cases" / args.skill / "suite.json"
        cases = (json.loads(suite_path.read_text(encoding="utf-8"))["cases"]
                 if suite_path.is_file() else [])
        mutants_path = evals_dir / "cases" / args.skill / "mutants.json"
        mutants = (json.loads(mutants_path.read_text(encoding="utf-8"))
                   if mutants_path.is_file() else None)
        print(render_report(load_results(results_path), decisions={
            c["id"]: c["decisions"] for c in cases if "decisions" in c},
            mutants=mutants,
            keys={c["id"]: c["key"] for c in cases if c.get("key")}))
        return

    if args.cmd == "recheck":
        print(recheck.render_summary(recheck.recheck(
            evals_dir, args.skill,
            today=datetime.now(timezone.utc).strftime("%Y-%m-%d"))))
        return

    claude_bin = os.environ.get("EVALS_CLAUDE_BIN", "claude")
    if args.cmd == "recall":
        return recall_suite(evals_dir=evals_dir, results_path=results_path,
                            suite=args.skill, claude_bin=claude_bin,
                            model=args.judge_model)
    if args.cmd == "decisions":
        suite_path = evals_dir / "cases" / args.skill / "suite.json"
        cases = json.loads(suite_path.read_text(encoding="utf-8"))["cases"]
        by_case = {c["id"]: c["decisions"] for c in cases if "decisions" in c}
        for rec in judge.unlabelled(load_results(results_path), by_case,
                                    args.judge_model):
            label = (f"{rec['case_id']} trial {rec['trial']} "
                     f"({rec['trace_path']})")
            if not snapshot.snapshot_path(
                    evals_dir.parent / rec["trace_path"]).is_file():
                print(f"{label}: no snapshot, skipped")
                continue
            try:
                line = judge.judge_decisions(
                    evals_dir=evals_dir, trace_path=rec["trace_path"],
                    decisions=by_case[rec["case_id"]], claude_bin=claude_bin,
                    model=args.judge_model, hermetic=judge.hermetic(rec))
            except UsageLimit as e:
                _stop(e, f"the decisions of {label}")
            record.append_result(results_path, line)
            print(f"{label}: " + (f"decisions error: {line['error']}"
                                  if line["decisions"] is None else
                                  "decisions labelled"))
        return

    rubric_path = evals_dir / "cases" / args.skill / "rubric.json"
    judging = args.cmd == "judge" or args.judge
    if judging and not rubric_path.is_file():
        raise SystemExit(f"no rubric at {rubric_path}")
    judge_kw = dict(results_path=results_path, evals_dir=evals_dir,
                    rubric_path=rubric_path, claude_bin=claude_bin,
                    model=args.judge_model) if judging else {}

    if args.cmd == "judge":
        pending = judge.unjudged(load_results(results_path),
                                 judge.rubric_hash(rubric_path),
                                 args.judge_model)
        for rec in pending:
            label = (f"{rec['case_id']} trial {rec['trial']} "
                     f"({rec['trace_path']})")
            if not snapshot.snapshot_path(
                    evals_dir.parent / rec["trace_path"]).is_file():
                print(f"{label}: no snapshot, skipped")
                continue
            try:
                print(f"{label}: {judge_and_record(rec, **judge_kw)}")
            except UsageLimit as e:
                _stop(e, f"the judge line of {label}")
        return

    if args.skill_ref != WORKING_TREE:
        raise SystemExit(REF_UNSUPPORTED)
    suite_path = evals_dir / "cases" / args.skill / "suite.json"
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    suite_hash = record.file_hash(suite_path)
    condition = "baseline" if args.baseline else args.condition
    for case in suite["cases"]:
        check_condition(case, condition)
    known = {c["id"] for c in suite["cases"]}
    for name in args.case or []:
        if name not in known:
            raise SystemExit(f"unknown case: {name}")
    cases = [c for c in suite["cases"]
             if not args.case or c["id"] in args.case]
    scenario = args.claude_md or suite.get("claude_md")
    if args.mutant:
        if condition != "skill":
            raise SystemExit("--mutant works with --condition skill only")
        mutant_mod.resolve(suite_path.parent, args.mutant)  # name and dir
    # claude_md: the user file unless a scenario is set (also hashed for
    # the row when it is not copied)
    claude_md = Path(claude_md or mutant_mod.DEFAULT_CLAUDE_MD)
    if scenario:
        claude_md = mutant_mod.scenario(evals_dir, scenario)
    elif args.mutant:
        if not claude_md.is_file():
            raise SystemExit(f"--mutant needs the user CLAUDE.md: "
                             f"{claude_md} is missing")
    stored = [r for r in load_results(results_path) if "kind" not in r]
    for case in cases:
        # number after the highest stored trial of this suite, case and
        # condition, so batches never repeat a number
        first = 1 + max((r["trial"] for r in stored
                         if r["suite_hash"] == suite_hash
                         and r["case_id"] == case["id"]
                         and r.get("condition", "skill") == condition
                         and r.get("mutant") == args.mutant),
                        default=0)
        for trial in range(first, first + args.trials):
            try:
                rec = run_trial(
                    name=args.skill, case=case, suite=suite,
                    suite_hash=suite_hash, trial=trial, evals_dir=evals_dir,
                    repo_root=repo_root, claude_bin=claude_bin,
                    model=args.model, budget=args.max_budget_usd,
                    timeout=args.timeout, condition=condition,
                    mutant=args.mutant, claude_md=claude_md,
                    scenario=scenario)
            except UsageLimit as e:
                _stop(e, f"{case['id']} trial {trial}")
            line = f"{case['id']} trial {trial}: " \
                   f"{'pass' if rec['passed'] else 'FAIL'}"
            if args.judge:
                try:
                    line += f", {judge_and_record(rec, **judge_kw)}"
                except UsageLimit as e:
                    _stop(e, f"the judge line of {case['id']} trial {trial}")
            print(line)


if __name__ == "__main__":
    main()
