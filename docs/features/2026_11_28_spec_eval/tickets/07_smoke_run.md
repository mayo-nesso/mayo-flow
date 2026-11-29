# 07. Smoke run: n=1 per case and condition, validity only

**Status:** done
**Blocked by:** 02, 04, 05, 06
**Touches:** evals/results/, docs/features/2026_11_28_spec_eval/spec.md

**Owner OK:** 2026-11-29, smoke run only, capped at USD 2 per trial.

## Behavior

Manual, real runs (they cost money: confirm with the owner before the first
call). `run spec --model opus` and `run spec --model opus --condition
baseline`, one trial per case each, then `judge spec --judge-model opus`.
Every trace is read to confirm the run is valid: the fork shape behind
`fork_ran`, the regexes against the real specs, and the judge inputs. No
verdict is drawn (spec decision 13).

## Acceptance criteria

- Owner OK recorded before the first call.
- Eight trials (4 cases x 2 conditions), each reported, plus judge lines
  with `judge_model` opus.
- The first skill trace confirms or corrects the `parent_tool_use_id` shape
  assumed by `fork_ran`; a correction goes through ticket 01's tests first.
- If the skill condition shows no fork under `--setting-sources project`,
  stop and ask the owner before ticket 08.
- Every regex verdict checked against the real `spec.md`/reply by hand; a
  wrong regex is fixed through the suite tests (new suite hash).
- Cost and wall time per condition written into the spec, with the
  `owner.md` limit stated.

## Tests

- No new code expected. Any fix found here (fork shape, regex) is a code
  change: failing test first, red observed and shown, then the fix.
