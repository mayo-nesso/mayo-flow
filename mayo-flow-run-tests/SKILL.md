---
name: mayo-flow-run-tests
description: Detect and run the project's full verification suite (tests, typecheck, lint) and report pass/fail. Use when the user asks to run the suite, or as the gate before any commit/merge. Not for writing tests.
version: 1.5.0
model: haiku
---

# Run the full verification suite

Purpose: give a single, reliable "is this change safe to commit/merge" signal.
This project's engineering workflow requires the full suite to pass before
every commit, not just before a final merge.

## 0. Prefer the project's own verification scripts

If the project has a `script-utils/` folder (at the project root, or the app
root its `CLAUDE.md` names) with executables named `verify-<tier>`
(`verify-fast`, `verify-full`, `verify-e2e`), use them instead of section 1.
They are written by the project, documented in `script-utils/README.md` (read it
once: it says what each tier covers), and follow one contract:

- Exit code `0` = all passed; `1` = checks failed; `2` = environment problem
  (a service is not up); `3` = timeout.
- Stdout is a short summary (failing tests, each message, the first traceback
  lines) and the path of a log file with the full output. Read the log only when
  the summary is not enough; never paste it whole.
- Each script works out the changed files itself from Git
  (`--changed-from <ref>` is accepted), so no file list is passed.

Choose the tier from the change, and say which one and why:

- Before a commit: `verify-fast`. If the change is only docs or markdown
  (no code, config, schema or scripts), say so and skip it; this is the one
  deliberate skip, never silent.
- Before a merge to the base branch, at branch finish, or when the change
  touches a schema, a migration, auth, a public API, dependencies or the build:
  `verify-full`.
- `verify-e2e` only when the user asks, when the change alters a user flow, or
  when `verify-full` does not already include it (the README says).
- A tier the project does not have: fall back to the next one up; if none
  exists, use section 1.

Environment: if a script exits `2`, run `script-utils/env-up` (if it exists),
then retry that script once. Still `2`: report an environment problem, not a
test failure, and stop. Run `env-down` only if this run started the services.
On `1` follow section 2's failure rules, showing the summary. On `3`, report a
timeout, not a failure of the code. Section 4 (the catch log) works the same
with these failures.

If `script-utils/` exists but has no `verify-*` executable, mention it and use
section 1.

## 1. Detect the project's verification commands

Only when section 0 did not apply. Look at the project root (and any subdirectory the project's own docs name as
the app root, e.g. a `CLAUDE.md` line like "run every command from `app/`").

Run `python3 ~/.claude/skills/mayo-flow-run-tests/detect_commands.py [DIR]`
(DIR defaults to the current directory). It only detects; it never runs
anything. It prints JSON:
`{"dir": ..., "stacks": [...], "commands": [{"step", "stack", "cmd"}, ...]}`.
`commands` is already ordered by step (all typecheck, then all lint, then all
test). Run EACH command with `dir` as the working directory (cd there first).
Do not invent a substitute for a step it did not list. Several stacks can
appear at once (`node` and `python`); run the commands of all of them.

- **`node`**: `<pm> run typecheck|lint|test`, only for the script keys
  `package.json` has; `<pm>` is pnpm, yarn, bun or npm, chosen by lockfile. An
  `error` field means `package.json` is invalid: stop and report it.
- **`python`**: `mypy`/`pyright`, `ruff`/`flake8` and `pytest`, only the ones the
  project configures.
- **`commands` is empty but `stacks` is not**: no verification is configured.
  Say so; do not report a pass.
- **`stacks` is empty**: stack unknown. Check the project's `CLAUDE.md`/`README`
  for a documented test command before guessing. If truly nothing is documented
  and nothing is discoverable, stop and ask the user what the verification
  commands are — do not silently skip verification.

Cache nothing across runs — re-detect each time, since scripts change.

These commands run code from the repo. In a repo the user did not write (for
example a clone of someone else's project), show the commands and ask the user
before running any of them.

## 2. Run each command, in order, stopping at the first failure

Run typecheck → lint → test (or the stack's equivalent order: fast static
checks before the slower test run). If a step fails:

- Show the relevant error output (not the full noisy log — extract the actual
  error).
- Do NOT proceed to the next step.
- Do NOT let a caller (e.g. `mayo-flow-branch-finish`) continue to commit or merge.
- State which command failed and why.

## 3. Report

On success: state that the full suite passed (name the commands that ran).
On failure: state which command failed, the first real error, and stop.

## 4. Log every unexpected red

Keep a running record of what the suite catches, so the project can measure how
useful its tests are and improve its testing approach (which tests earn their
keep, which are flaky or brittle, where bugs escape). Without it the data does not
exist: local red runs leave no trace in git.

- File: `test-catch-log.md` in the project's docs folder (`docs/test-catch-log.md`;
  use the project's own docs convention if it has one). Create it on the first red
  with a short header and the table below. Commit it on the same branch as the work
  that caused the red, in its own docs commit.
- **Log a run when a test that was green before this change goes red.** Do not log
  the intentional red of TDD (a new test written to fail first), nor a failure that is
  only a typo in the new test itself.
- One row per red, filled in once the cause is known (add the row at the red, finish
  the verdict when it is resolved):

  | Date | Branch | Failing test(s) | What changed | Verdict | Action taken |
  |---|---|---|---|---|---|

  `Verdict` is exactly one of:
  - `bug-caught`: the change was wrong and the test prevented a real defect. The true
    positive; the number the log exists for.
  - `intended-change`: behaviour changed on purpose, so the test was updated.
  - `flaky`: the test failed for a reason unrelated to the change (timing, order,
    environment). A candidate for a fix.
  - `brittle`: the test broke on a harmless change (it pinned an implementation detail).
    A candidate for rewriting.
  - `other`: say why in the action column.
- When the log has 10 or more rows, add or refresh a short summary at its top: count
  per verdict, the catch rate (`bug-caught` / all rows), and the tests that appear more
  than once. Say what it suggests about the approach (flaky or brittle tests to fix,
  areas where tests are thin) so the user can decide.
- This is bookkeeping, not a gate: it never blocks a commit by itself, and it must not
  slow the loop. A one-line row is enough.
- The runner records the failing test names and the change; the `Verdict` is a
  judgment call, so the coordinator (not the Haiku runner) sets it.

## Notes

- Never chain `git commit` after an unchecked step; use && and verify exit codes; commit only after the suite output was seen green.
- A single failing test is a stop condition, not a "mostly fine."
- If the project has no automated tests configured at all yet, say so
  explicitly rather than reporting a false pass.
