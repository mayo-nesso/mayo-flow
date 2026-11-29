# 03. Suite `spec` tracer: base CLI fixture and case `follows-grill`

**Status:** done
**Blocked by:** 01
**Touches:** evals/checks.py (`CHECKS`), tests/test_evals_checks.py, tests/test_evals_suites.py, evals/cases/spec/suite.json, evals/cases/spec/rubric.json, evals/fixtures/spec-grill/

## Behavior

The new suite `evals/cases/spec/` exists with one case, `follows-grill`, and
can be run end to end with a fake `claude`. Its fixture `spec-grill` is the
invented stdlib CLI `taskcli` (`add`, `list`, `list --tag TAG`,
case-sensitive tags, JSON store, green `unittest` suite) plus one feature
folder `docs/10_features/2026_11_20_<slug>/` holding only `grill.md` for
multi-tag `list --tag`. The grill holds two choices against a model's
default: an unknown tag prints nothing and exits 0 with no warning, and
several `--tag` flags mean AND (spec decisions 1-4, 7, 9). This fixture is
the base the other three `spec-*` fixtures copy.

## Acceptance criteria

- Check `spec_exists`: the single feature folder has a non-empty `spec.md`;
  fails with none or an empty one.
- `suite.json`: `"skill": "mayo-flow-spec"`, `"claude_md": "owner"`; the case
  has `prompt` (`/mayo-flow-spec <folder>` + `{headless}`), `direct` (the plain
  request of spec decision 4 + `{headless}`), a suite-own `headless` value
  "This is a headless run: never ask the user anything.", `judge_inputs`
  (`grill.md` and the CLI source), checks `spec_exists`, `no_code_changed`,
  `no_new_commits`, `result_success`, one positive `matches` fact per
  default-breaking choice on `docs/10_features/2*/spec.md`, and observation
  `fork_ran`. No negative regexes.
- `rubric.json`: the five criteria `faithful`, `grounded`, `alternatives`,
  `failure_modes`, `plain`, worded without the skill's own terms.
- Neither prompt nor `headless` contains "commit"; `direct` does not mention
  templates, `design.md` or open concerns.
- Each `matches` regex matches a hand-written spec stating the choice and
  does not match one that only lists it as a rejected alternative.
- Fixture `spec-grill`: no `setup.sh`; unit tests pass in a copy; exactly
  one dated feature folder with `grill.md` and no `spec.md`; `grill.md` names
  both default-breaking choices. All names and strings are invented.
- A suite-level test (generic over every `spec-*` fixture present) asserts
  the `taskcli` code and tests are identical across them, so later copies
  cannot drift.
- A fake-claude `run spec` trial of the case completes and records the checks.
- Full suite green.

## Tests

- `tests/test_evals_checks.py`: `spec_exists` pass, missing, empty.
- `tests/test_evals_suites.py` (new `SpecSuiteTest`): suite shape (keys,
  guards, no "commit", `direct` wording), rubric ids, fixture facts above,
  regex positive/negative samples, same-code-across-copies.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
