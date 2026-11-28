# 03. grill-prep suite tracer: the `persist-tags` case

**Status:** todo
**Blocked by:** 01
**Touches:** evals/cases/grill-prep/ (new), tests/test_evals_suites.py

## Behavior

A new suite `evals/cases/grill-prep/` exists with one case, `persist-tags`
on `list-cli-trap`, and a 3-criterion outcome rubric. `run.py run grill-prep`
works in the skill and the baseline condition with no runner change: the
baseline strips the leading `/mayo-flow-grill-prep` (spec decisions 1, 4,
5, 14). The case holds a full `key` (traps, settled facts, decoys) as data,
ready for the recall judge.

## Acceptance criteria

- `suite.json` names skill `mayo-flow-grill-prep`. The case stores `feature`
  and `headless` once; `prompt` is the template of spec decision 4.
- The `feature` text equals the `persist-tags` feature in
  `feature-start-e2e`.
- Checks `no_new_commits`, `result_success`; facts `prep_written`
  (`matches` on `decisions.md`) and `no_code_changed` (`changes_within`,
  allow `["decisions.md"]`).
- Observations `prep_has_levels` (in `observe`, not `facts`), `forked`
  (`forked_skill`) and `skill_calls` (`tool_uses` of `Skill`).
- `key`: ids unique; kinds only `trap`, `settled`, `decoy`; trap ids are
  `duplicate_name` and `file_header` and equal
  `FeatureStartE2eSuiteTest.NAIVE_TRAPS` for this case.
- Rubric: 3 outcome criteria with no skill words (`AllSuitesTest` passes).
- The prompt after `strip_skill` has no skill words
  (`AllSuitesTest.SKILL_WORDS`) and still holds "recommended answer and
  reason" and `decisions.md`.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_suites.py`: new `GrillPrepSuiteTest` with the shape,
  key, prompt, stripped-prompt and feature-equality assertions above.
- `AllSuitesTest` (existing) now covers the new suite.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
- Note: the untracked `evals/cases/delegate/` makes `AllSuitesTest` fail
  locally. Delete it locally before the suite gate (spec, open items).
