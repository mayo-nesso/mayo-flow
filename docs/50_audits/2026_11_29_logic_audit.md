# Logic and patterns audit — 2026-11-29

Scope: contradictions and gaps between the skills, `CLAUDE.md` and `README.md`;
bugs in the eval harness that could falsify a result; duplicated logic in
`evals/`; mutation check of the most result-critical tests.

Branch `chore/audit-2026-11-29`, HEAD `d4ce3f5`. Reviewer: a fresh agent that
did not write the code. Read-only on the repo. All experiments ran in a scratch
copy of the repo. No `claude` call was made (tests use their own fake binary).

Known and not re-reported: the project spec template without "Test seams"
versus the TDD loop of `mayo-flow-feature-start` (skill backlog in
`docs/features/2026_11_18_skill_evals/spec.md`).

Verification run (scratch copy): `python3 -m unittest discover -s tests` ->
`Ran 650 tests in 103.748s OK`.

## Tally

| Severity | Count |
|---|---|
| CRITICAL | 0 |
| HIGH | 0 |
| MEDIUM | 5 |
| LOW | 13 |
| INFO | 2 |

## 1. Eval harness: bugs that can falsify a result

### M1. MEDIUM — `recheck` never rechecks a row with hidden tests

- **Where:** `evals/recheck.py:19-22`, `:27-28`.
- **What:** `_expected` builds the expected check set from
  `case["checks"]` plus each fact's `id`. A `hidden_tests` fact does not store
  its `id`. It stores one `hidden:<Class>.<method>` key per test
  (`evals/checks.py:1201`). So the sets never match for those cases, and every
  such row is skipped as "check set differs".
- **Evidence (scratch copy):**
  `recheck feature-start-e2e` -> `rechecked 0 rows, 0 outcomes changed, 33 rows skipped`, every one
  `check set differs from the suite's current one`.
  `recheck delegate` -> `16 rows skipped` (all `ticket-run`).
- **Why it matters:** `recheck` is the tool for fixing stored reply checks
  (`result_success`) after a check is corrected. On the end-to-end suites it
  silently does nothing, and its summary looks like a normal skip.
- **Fix:** expand `hidden_tests` facts to the `hidden:` names found in the row
  (or compare only the non-`hidden:` keys). Add a test with a hidden-tests row.

### M2. MEDIUM — `recheck` crashes on a suite without a `checks` list

- **Where:** `evals/recheck.py:21-22`.
- **What:** `names = case.get("checks", suite.get("checks"))` is `None` when
  the suite uses the default set (`FEATURE_START`, `evals/checks.py:1068`).
  `{*None}` raises `TypeError`. The broad `except` at `:65` reports it as
  "trace unreadable".
- **Evidence:** `recheck feature-start` -> `skipped ...: trace unreadable: TypeError("'NoneType' object is not iterable")`.
- **Why it matters:** wrong diagnosis; the row is never rechecked.
- **Fix:** `names = ... or FEATURE_START`, same default as `run_checks`.

### M3. MEDIUM — one fallback row makes `report` crash for the whole suite

- **Where:** `evals/run.py:386-392` writes `skill_hash=None` when the record
  fails. `evals/report.py:40` does `r['skill_hash'][:7]`.
- **Evidence (scratch):** a row built like the fallback ->
  `render_report` raises `TypeError("'NoneType' object is not subscriptable")`.
  `tests/test_evals_run.py:218` tests that the fallback row is written, but no
  test runs `report` on it.
- **Why it matters:** one bad trial hides every result of the suite.
- **Fix:** `(r['skill_hash'] or 'none')[:7]` in `_column`, plus a test.

### M4. MEDIUM — the judge cannot see deleted files

- **Where:** `evals/snapshot.py:48-51`.
- **What:** paths from `git diff --name-only` that no longer exist are skipped
  (`if not path.is_file(): continue`). Nothing records them. The judge prompt
  is "Files created or changed" only (`evals/judge.py:40-46`).
- **Why it matters:** a run that deletes a test, a doc or a migration looks the
  same to the judge as a run that kept it. That can raise a score.
- **Fix:** add `"deleted": [...]` to the snapshot and list it in the prompt.

### M5. MEDIUM — `result_success` ignoring `is_error` survives the tests

- **Where:** `evals/checks.py:84-85`; test `tests/test_evals_checks.py:157-160`.
- **What:** mutant K32 (`return trace.get("subtype") == "success"`) passes all
  tests. The only negative case also has a non-success subtype. The harness
  itself shows a real event with `"subtype": "success", "is_error": True`
  (`tests/test_evals_run.py:23`).
- **Why it matters:** `result_success` is in almost every suite and in
  `passed`. Its guard is not protected.
- **Fix:** add a test with `subtype success, is_error True` -> False.

### L1. LOW — checks fail open when git fails

- **Where:** `evals/checks.py:17-20` returns `""` on any git error.
- **Evidence (scratch, a dir with no `.git`):** `tree_clean True`,
  `no_code_changed True`, `feature_branch_deleted True`,
  `child_branch_deleted True`.
- **Why it matters:** a trial that breaks the repo passes those checks.
- **Fix:** return `None` on error and make each check treat it as failure.

### L2. LOW — stored delegate snapshots still hold the harness files

- **Where:** `evals/traces/delegate/*.snapshot.json` (local, gitignored).
- **Evidence:** 121 delegate rows with snapshots; 66 contain
  `.claude/skills/...` and 18 contain the scenario `CLAUDE.md`. These predate
  fix `7ac2853`.
- **Stored results:** none are affected. `delegate.jsonl` has 0 judge lines.
  All 32 `spec` trials and judge lines are dated after the fix, and no `spec`
  snapshot contains harness files (scan of all 380 snapshots).
- **Risk:** `evals/cases/delegate/rubric.json` exists, so `run.py judge
  delegate` would judge those snapshots as they are.
- **Fix:** filter `.claude/` and the scenario `CLAUDE.md` at judge time for
  hermetic rows, or mark these snapshots as not judgeable.

### L3. LOW — the hermetic scenario overwrites the fixture's own `CLAUDE.md`

- **Where:** `evals/mutant.py:86-94` copies the scenario to
  `<fixture>/CLAUDE.md`.
- **What:** no fixture has a `CLAUDE.md` today, so no result is affected. But a
  fixture with a project `CLAUDE.md`, or a hermetic `project-init` run (it must
  write `CLAUDE.md`; `claude_md_lifecycle` reads it, `evals/checks.py:306`),
  would be measured against the scenario file.
- **Fix:** refuse a scenario when the fixture has a `CLAUDE.md`, and note it
  for suites whose skill writes one.

### L4. LOW — error paths that no test exercises

- `snapshot failed` (`evals/run.py:350-351`) and `checks failed`
  (`evals/run.py:364-367`): grep of `tests/` finds no test that reaches them.
- `recheck` with a `decisions` line: mutant C5 (treat only `judge` lines as
  non-trial) survives. On a real file it would raise `KeyError` on
  `case_id` outside the `try`.

## 2. Duplicated logic and risky abstractions in `evals/`

### L5. LOW — the delegate trace keys are listed twice

- **Where:** `evals/run.py:333-334` and `evals/recheck.py:33-34`.
- **Why it matters:** a key added in one place only makes `recheck` recompute
  a check with missing data. Mutant C3 (drop `mutation_proof` from the
  `recheck` list) survives, so no test would catch it.
- **Fix:** one constant in `evals/checks.py`, used by both.

### L6. LOW — `passed` is computed in two places

- `evals/record.py:44` and `evals/recheck.py:79`. Mutant C1 (drop
  `row["error"] is None` in `recheck`) survives. A timed-out row with all
  checks true would turn into a pass on recheck.
- **Fix:** one `passed(checks, error)` helper, plus a test.

### INFO. Other duplication, no fix needed now

- Three `_git` helpers with different error rules (`checks.py:17`, `run.py:53`,
  `snapshot.py:21`); see L1.
- The `docs:` subject regex appears three times in `checks.py` (`:68`, `:273`,
  `:357`).
- The role lookup `_role_of({"description": ..., "prompt": ...})` is built four
  times (`checks.py:823`, `:853`, `:902`, `:921`).
- `judge_trial` and `judge_decisions` repeat the snapshot loading
  (`judge.py:179-182`, `:220-223`); so do the `judge` and `decisions` loops in
  `run.py:501-549`.

## 3. Skills versus `CLAUDE.md` and `README.md`

### L7. LOW — default features folder differs

- `CLAUDE.md:49`: "Default location: `docs/features/`".
  `mayo-flow-feature-start/SKILL.md:42`: with no folder, create
  `docs/10_features/`. `mayo-flow-project-init` also creates `10_features`.
- **Fix:** make `CLAUDE.md` say `docs/10_features/`.

### L8. LOW — branch from a parent feature: "automatically" versus "ask"

- `CLAUDE.md:43`: feature-start and fix-start "apply this automatically".
  `mayo-flow-feature-start/SKILL.md:21-24`: "ask whether to branch from that
  feature branch". `mayo-flow-fix-start/SKILL.md:21-25` branches off it and
  asks only when unclear.
- Also `mayo-flow-feature-start/SKILL.md:25-27` cites another project's
  history (a feature branch name), which this repo does not have.
- **Fix:** pick one rule and say it the same way in all three places.

### L9. LOW — fix-start order: description says plan then branch, body branches first

- Description (`mayo-flow-fix-start/SKILL.md:3`) and `CLAUDE.md:106`:
  "fix-plan first, then `fix/<slug>` branch". Body: step 2 creates the branch,
  step 5 writes the plan.
- **Fix:** align the description and `CLAUDE.md` with the body (branch, then
  plan committed alone).

### L10-L13. LOW — workflow gaps between skills

- **Grill writes files nobody commits.** `mayo-flow-grill/SKILL.md:52-56` adds
  terms to `docs/GLOSSARY.md` "at once" and may add ADRs in `docs/adr/`.
  `mayo-flow-feature-start/SKILL.md:74` commits "only the feature folder". No
  skill commits the glossary or ADRs, and `mayo-flow-branch-finish` requires a
  clean tree (`SKILL.md:14`). Fix: commit them with the spec in step 6.
- **The Parallel plan is never saved.** `mayo-flow-tickets/SKILL.md:75-84`
  puts it in the subagent's reply only. `mayo-flow-delegate/SKILL.md:63-65`
  relies on it later. After a `/clear` it is gone. Fix: write it to
  `tickets/README.md` or the spec.
- **Handoff "clean repo".** `CLAUDE.md:112` and the handoff description say it
  leaves a clean repo; `mayo-flow-handoff/SKILL.md:34` says "Do NOT commit or
  stash". The body is right; reword the description.
- **`prototype/<name>` branch** (`mayo-flow-grill/SKILL.md:57`) is outside the
  allowed prefixes of `CLAUDE.md:44`. Add it there as an exception.

### INFO. README claims

- `README.md:73` calls `discover -s tests` the "SKILL.md frontmatter check"; it
  runs the whole harness suite (650 tests).
- `README.md:93` lists suites without `delegate` and `spec`.

## 4. Mutation check of the tests

80 mutants on `snapshot.py`, `judge.py`, `record.py`, `recheck.py`,
`report.py` and `checks.py`, each run against its test modules in a scratch
copy (script and log kept in the scratchpad, not in the repo). 56 killed, 24
survived. Of the survivors, 6 are equivalent or near-equivalent and 18 show a
test gap.

Real gaps (the mutant is a plausible bug that no test catches):

| Id | File:line | Mutant | Gap |
|---|---|---|---|
| K32 | checks.py:85 | drop `is_error is False` | see M5 |
| C1 | recheck.py:79 | drop `error is None` from `passed` | see L6 |
| C3 | recheck.py:33 | drop `mutation_proof` from copied keys | see L5 |
| C5 | recheck.py:54 | skip only `judge` lines | see L4 |
| J1 | judge.py:95 | accept score 0 | lower bound untested |
| S4 | snapshot.py:61 | `>` -> `>=` file cap | boundary untested |
| S5 | snapshot.py:63 | `>` -> `>=` total cap | boundary untested |
| S9 | snapshot.py:36 | `>` -> `>=` input cap | boundary untested |
| K1 | checks.py:221 | `"docs/"` -> `"doc"` | `docker/` or `doc_x.py` would count as docs |
| K2 | checks.py:212 | `>= n` -> `> n` | a ticket blocked by itself passes |
| K4 | checks.py:328 | drop `--first-parent` | fast-forward of a branch that holds a merge passes |
| K14 | checks.py:1103 | any line ends with `?` | only the last-line rule is tested one way |
| K16 | checks.py:126 | drop "not the first commit" | guard untested |
| K17 | checks.py:34 | first -> last dated folder | two dated folders never tested |
| K18 | checks.py:68 | regex -> `startswith("docs")` | `docsx:` would pass |
| K20 | checks.py:147 | `<=` -> `<` 55 lines | boundary untested |
| K28 | checks.py:426 | ignore `*_summary.md` outside `docs/` | root summary never tested |
| K35 | checks.py:482 | drop "old child folder gone" | copy instead of move passes |

Equivalent or near-equivalent (no action): S11 (`is_file` -> `exists`), J3
(the brace slice also finds fenced JSON), J11 (an `is_error` reply then fails
to parse and is still recorded as an error, with a different message), P7
(`>=` -> `>` at 2/3: float rounding still passes 3/3 vs 1/3), K13 (`git diff`
already fails on a deleted path), K33 (the hand-back position is never a
tool use).

## Checked and fine

- Snapshot: planted files skipped only when unchanged (S1, S2 killed); binary
  skip, untracked and ignored files, commit range all guarded (S3, S6-S8,
  S10 killed). No fixture has files `git add -A` skips, so no fixture file
  leaks into a snapshot as "created".
- Judge: score type, missing criteria, `unjudged` keys (rubric, model,
  error), decisions hash and `unlabelled`, usage-limit stop (J2, J4-J10,
  J12-J14 killed).
- Record: `passed` and `skill_hash` (R1-R3 killed).
- Report: error filter, latest rubric, isolation filter, grouping by
  `CLAUDE.md`, older-suite flag, `MIN_TRIALS`, stand-in controls, e2e error
  filter, decisions hash, pass counts (P1-P6, P8-P13 killed).
- Fact globs: `spec_written` / `baseline_wrote_spec` use `[0-9]*` and the
  `waitlist` case skips `setup.sh`, so the pre-built spec does not count.
- Skills: spec, tickets and feature-start agree on who commits (the caller).
  Folder names `10_features`, `20_fix-plans`, `50_audits` agree between
  feature-start, fix-start, project-init and the audit skill. The design brief
  path `<feature-folder>/design.md` agrees between feature-start, spec and
  design. Branch-finish's audit count and the audit skill's due rule agree.
- The repo `CLAUDE.md` is identical to the global one.

## Not verified

- `evals/trace.py` and `evals/hidden_runner.py` were read only in part and
  not mutated.
- `allow_writes_hook.py` and `block_skills_hook.py` were read, not mutated.
- Checks only reachable with real `claude` output (stream events, background
  tasks) were judged from the code and the test fixtures, not from a live run.
- Skills `initial-discovery`, `store-preflight`, `audit` (beyond sections 0-4),
  `run-tests` and `gitignore` were not cross-checked in depth.

## Side effects of this audit

- This file, `docs/50_audits/2026_11_29_logic_audit.md` (new, uncommitted).
- Nothing else in the repo changed. Mutations, `recheck` runs and the test run
  happened in a scratch copy outside the repo.
