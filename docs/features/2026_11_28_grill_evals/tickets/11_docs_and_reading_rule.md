# 11. Docs and the reading rule

**Status:** todo
**Blocked by:** 04, 06, 10
**Touches:** README.md (Evals section), docs/features/2026_11_18_skill_evals/spec.md

## Behavior

The README Evals section describes the `resume` case key, the `recall`
command, the two new suites and their recommended flags (`--model opus`,
n=3, `--max-budget-usd 6`, `--timeout 1800` for the grill suite). The
skill-evals spec gets the new layout, the result record (`calls`,
`kind: "recall"`), and a new "Grill evals results" section with the
reading rule of spec decision 15. This is committed before any real run.

## Acceptance criteria

- README documents `resume`, `recall`, both suites and the flags.
- Skill-evals spec: Layout and Result record updated; "Grill evals
  results" section holds the reading rule word for word (pays off /
  matches / inconclusive at n=3, trials paired by number, no judge-mean
  thresholds).
- The commit lands before the first real run of ticket 12.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- Docs only: no new test. Run the full suite before the commit.
