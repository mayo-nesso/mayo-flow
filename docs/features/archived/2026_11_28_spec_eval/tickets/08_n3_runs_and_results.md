# 08. n=3 per condition and results

**Status:** done
**Blocked by:** 07
**Touches:** evals/results/, docs/features/2026_11_28_spec_eval/spec.md

**Owner OK:** 2026-11-29, n=3, capped at USD 2 per trial.

## Behavior

Manual, and only with the owner's explicit OK. n=3 per case and condition on
Opus, judged with `--judge-model opus`, then the results written into the
spec and read with the pre-registered rule of spec decision 13.

## Acceptance criteria

- Owner OK recorded before the first call.
- Every trial reported, per case and condition, with target-check pass
  counts, judge means per criterion, cost and wall time.
- Per case verdict: "skill adds value" (target checks pass in at least 2
  more of 3 trials than baseline, or judge mean at least 0.5 higher on
  `faithful` or `grounded`) or "baseline matches".
- Results state the blind spots: judge not blind, `flagged_in_report`
  depends on the relay, regex vs alternatives, 20 KB truncation, fixtures
  not in the suite hash, and the `owner.md` limit.
- If `design-brief` shows the skill ignores `design.md`, a follow-up `fix/`
  is noted, not done here. If a check passes for both conditions, a mutant
  is noted as the next step (spec decision 14).

## Tests

- No code change; no new test.
