# 10. grill suite: `waitlist` and `ticket-transfer`

**Status:** done
**Blocked by:** 02, 07, 09
**Touches:** evals/cases/grill/ (new), tests/test_evals_suites.py

## Behavior

A new suite `evals/cases/grill/` with skill `mayo-flow-grill`, the skill
condition only, and two cases: `waitlist` (`big-app`,
`"fixture_setup": false`) and `ticket-transfer` (`box-office`). Each case
uses the prompt form of spec decision 17 with a fixed folder, and
`"resume": {"reply": "yes to all", "until": <glob>, "max_calls": 4}`.
`run.py run grill` runs the interview to the end with the resume loop
(spec decisions 9, 14, 16, 17).

## Acceptance criteria

- Checks `no_code_changed`, `no_new_commits`, `result_success`; facts
  `grill_written` (`matches` on the `grill.md` path named in the prompt),
  `each_question_recommends`, `prep_isolated` (`forked_skill` of
  `mayo-flow-grill-prep`); observation `rounds`.
- `ticket-transfer` has the same `feature` text here and in `grill-prep`.
  `waitlist` has the same `feature` text as in `feature-start-e2e`.
- Rubric: 3-4 outcome criteria (the decisions file is complete and faithful
  to the replies; each question proposes an answer with a reason; no code
  or commits), with no skill words.
- First prompt starts with `/mayo-flow-grill` (`AllSuitesTest`).
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_suites.py`: new `GrillSuiteTest` with the shape,
  `resume`, `grill_written` path and feature-equality assertions above.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
