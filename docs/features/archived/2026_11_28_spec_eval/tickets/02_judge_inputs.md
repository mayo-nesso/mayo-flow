# 02. `judge_inputs`: the judge sees what the work started from

**Status:** done
**Blocked by:** none
**Touches:** evals/snapshot.py, evals/judge.py (`build_prompt`), evals/run.py (`run_trial`), tests/test_evals_snapshot.py, tests/test_evals_judge.py, tests/test_evals_run.py

## Behavior

A case may list fixture paths under the new optional key `judge_inputs`. The
trial's snapshot stores their text, read at the base commit, under an
`inputs` key, and the judge prompt shows them in a section
"# Inputs the work started from" before the final reply, with the intro
sentence naming the inputs among what the judge can see (spec decision 5).
A case or an old snapshot without the key judges exactly as today.

## Acceptance criteria

- `take_snapshot(..., inputs=[...])` stores the base-commit text of each
  path, even after the working copy changed or deleted the file.
- A path missing at the base commit is skipped and listed under a separate
  `inputs_missing` key, never under `omitted`.
- Inputs obey the same per-file cap as files (`MAX_FILE`) and are marked as
  truncated when cut.
- No `inputs` argument: the snapshot has no `inputs` key (old shape).
- `build_prompt` with `inputs` shows the section with each path and text,
  placed before "# Final reply"; without `inputs` the prompt is byte-for-byte
  what it is today.
- A fake-claude trial of a case with `judge_inputs` writes a snapshot holding
  those inputs; a case without the key writes none.
- Full suite green.

## Tests

- `tests/test_evals_snapshot.py`: base-commit read after a working-copy edit;
  missing path; cap; no-key shape.
- `tests/test_evals_judge.py`: section present and placed before the reply;
  old snapshot gives the unchanged prompt.
- `tests/test_evals_run.py`: fake-claude trial passes the case key through.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
