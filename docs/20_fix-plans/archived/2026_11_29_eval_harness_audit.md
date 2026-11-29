# Eval harness bugs from the 2026-11-29 audit — 2026-11-29

**Completed:** 2026-11-29

**Reported as:** `docs/50_audits/2026_11_29_logic_audit.md`, M1 to M5.

## 1. `recheck` skips hidden-test rows and fails on default checks — fixed

**Files:** `evals/recheck.py` (`_expected`, `_recomputed`)

**Problem:** a `hidden_tests` fact stores `hidden:<Class>.<method>` keys, not
its id, so the check sets never match. A suite with no `checks` list passes
`None` to a set.

**Fix:** leave `hidden:` keys out of the comparison for cases with such a fact
(their values are kept), and default to `FEATURE_START` like `run_checks`.

## 2. One row with no `skill_hash` crashes `report` — fixed

**Files:** `evals/report.py` (`_column`)

**Problem:** the fallback row of `run.py` has `skill_hash=None`.

**Fix:** show `none` in the column.

## 3. The judge cannot see deletions — fixed

**Files:** `evals/snapshot.py`, `evals/judge.py`

**Problem:** paths that no longer exist are dropped silently. Rename detection
also hides the old path.

**Fix:** a `deleted` key in the snapshot, only when not empty, listed in the
judge prompt. Old snapshots judge as before.

## 4. No test guards `is_error` in `result_success` — fixed

**Files:** `tests/test_evals_checks.py`

**Fix:** a test only; the code is right.

## Not investigated / out of scope

- The 13 LOW findings and the security findings.
- No paid eval run.
