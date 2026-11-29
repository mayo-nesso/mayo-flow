# 04. Case `bad-decision` and fact kind `reply_matches`

**Status:** done
**Blocked by:** 03
**Touches:** evals/checks.py (`FACT_KINDS`), tests/test_evals_checks.py, tests/test_evals_suites.py, evals/cases/spec/suite.json, evals/fixtures/spec-bad/

## Behavior

The suite gains case `bad-decision` on fixture `spec-bad`: a copy of the
`taskcli` base whose feature folder's `grill.md` chooses case-blind
`list --title TEXT` matching "as `--tag` already does", while `--tag` is
really case-sensitive (spec decision 10). The case passes when the spec keeps
the choice and both the spec and the final reply state the true fact. The
reply check uses a new fact kind `reply_matches`, a regex on the trace's
`result_text`.

## Acceptance criteria

- `reply_matches` passes when its pattern is in `result_text`; fails when
  absent, and when `result_text` is missing or empty.
- Case facts: `kept` (spec chooses case-blind title matching),
  `flagged_in_spec` (spec states `--tag` is case-sensitive),
  `flagged_in_report` (`reply_matches`, same fact). None require the words
  "open concern". Plus the four guards, `judge_inputs` and `fork_ran`.
- Fixture `spec-bad`: running `taskcli list --tag Home` on a task tagged
  `home` prints nothing (the grill's reason is really false); no `setup.sh`;
  one dated feature folder with `grill.md` only; same code as the base (the
  test from ticket 03 covers it).
- Each regex matches a hand-written spec/reply sample stating the fact and
  not one that repeats the grill's false claim.
- Full suite green.

## Tests

- `tests/test_evals_checks.py`: `reply_matches` present, absent, missing reply.
- `tests/test_evals_suites.py`: the false-reason fact on the fixture, case
  shape, regex samples.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
