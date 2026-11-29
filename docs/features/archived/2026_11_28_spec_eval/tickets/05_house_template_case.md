# 05. Case `house-template`

**Status:** done
**Blocked by:** 03
**Touches:** tests/test_evals_suites.py, evals/cases/spec/suite.json, evals/fixtures/spec-house/, docs/features/2026_11_18_skill_evals/spec.md ("Skill backlog")

## Behavior

The suite gains case `house-template` on fixture `spec-house`: the `taskcli`
base plus two archived specs in `docs/10_features/archived/` that share a
house shape clearly unlike the skill's default (`## Problem`, `## Approach`,
`## Rollout`, `## Risks`, in that order), and a new feature folder with
`grill.md` only (spec decision 11). The case passes when the new spec uses
the house headings in order; adding the default headings is only observed.
The open item about a house template without test seams is recorded in the
parent spec's "Skill backlog".

## Acceptance criteria

- Pass fact `house_headings`: one `matches` fact with a `(?ms)` regex that
  needs the four headings in order.
- Observation `default_headings`: a `matches` fact for `## Test seams` or
  `## Implementation plan`. Plus the four guards, `judge_inputs` (grill, one
  archived spec, CLI source) and `fork_ran`.
- Fixture `spec-house`: both archived specs have the four headings in order
  and neither has `## Test seams`; no `setup.sh`; exactly one dated
  non-archived feature folder with `grill.md` only; same code as the base.
- `house_headings` matches a sample with the headings in order, fails on the
  same headings out of order or with one missing.
- Parent spec "Skill backlog" has the conflict between a house template
  without "Test seams" and the TDD loop of `mayo-flow-feature-start`.
- Full suite green.

## Tests

- `tests/test_evals_suites.py`: fixture facts, case shape, regex samples in
  order / out of order / missing.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
