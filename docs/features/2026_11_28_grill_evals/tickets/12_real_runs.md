# 12. Real runs and results

**Status:** todo
**Blocked by:** 11
**Touches:** evals/results/grill-prep.jsonl, evals/results/grill.jsonl, docs/features/2026_11_18_skill_evals/spec.md ("Grill evals results")

## Behavior

Manual runs, not TDD. First one smoke trial per suite and condition. Then
n=3 per cell, `recall` and `judge`, and the results written into the
"Grill evals results" section (spec step 10).

## Acceptance criteria

- Smoke trials checked before the batch:
  - `prep_written` true. If not, change the prompt to say the path is
    inside the repo on purpose (spec decision 3 concern).
  - `forked` true in the grill-prep skill condition; `skill_calls` 0 in the
    baseline.
  - `prep_isolated` true in the grill suite. If every trial fails it, check
    one trace for a changed `parent_tool_use_id` shape first (decision 6).
  - Per-call `cost_usd` is not cumulative, checked against one manual
    resumed run (decision 10).
- n=3 per cell: grill-prep skill and baseline (`--model opus`), grill skill
  (`--model opus`, `--max-budget-usd 6`, `--timeout 1800`). One batch per
  condition per suite at a time.
- `recall grill-prep` and `judge` run on every trial.
- The results section states the reading-rule outcome, cost per cell, and
  the limits: key blind spots (decision 7) and judge condition inference
  (decision 11).

## Tests

- None (manual runs). The full suite stays green for any commit.
