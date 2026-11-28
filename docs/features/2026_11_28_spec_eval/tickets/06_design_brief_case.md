# 06. Case `design-brief`

**Status:** todo
**Blocked by:** 03
**Touches:** tests/test_evals_suites.py, evals/cases/spec/suite.json, evals/fixtures/spec-design/

## Behavior

The suite gains case `design-brief` on fixture `spec-design`: the `taskcli`
base plus a feature folder holding `grill.md` and a short `design.md` for a
visible CLI output line with one exact invented string (for example
`3 open, 1 done`). The grill does not mention `design.md` and the brief does
not conflict with the grill (spec decision 12). The case passes when the spec
links `design.md` and contains the exact string. A skill fix, if needed,
is out of scope (separate `fix/` branch after merge).

## Acceptance criteria

- Pass facts `links_design` (spec mentions `design.md`) and `design_string`
  (spec contains the exact string, regex-escaped). Plus the four guards,
  `judge_inputs` (grill, `design.md`, CLI source) and `fork_ran`.
- Fixture `spec-design`: `design.md` holds the exact string; `grill.md` does
  not mention `design.md` nor the string; no `setup.sh`; one dated feature
  folder with `grill.md` and `design.md` and no `spec.md`; same code as the
  base.
- Full suite green.

## Tests

- `tests/test_evals_suites.py`: fixture facts, case shape.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
