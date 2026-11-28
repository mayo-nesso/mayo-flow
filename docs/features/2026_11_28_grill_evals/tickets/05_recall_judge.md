# 05. Recall judge: `run.py recall <suite>`

**Status:** todo
**Blocked by:** none
**Touches:** evals/judge.py, evals/run.py (new subcommand), tests/test_evals_judge.py, tests/test_evals_run.py

## Behavior

`run.py recall <suite>` labels each key item of every unlabelled trial of a
suite whose cases have a `key`. It appends one line per trial:
`{"kind": "recall", "trace_path", "labels", "judge_model", "key_hash",
"cost_usd", "error"}`. Labels per kind: `trap` named | missed, `settled`
stated | asked | absent, `decoy` flagged | not_flagged. Default model opus.
It reuses `judge._call`, `judge._json_object` and `judge._work_lines`, and
stops on the usage limit like `judge` and `decisions` (spec decision 11).
Stored `feature-start-e2e` data is not touched.

## Acceptance criteria

- The recall prompt lists every key item with the labels valid for its
  kind, and never names the condition.
- The parser rejects a missing item and a label not valid for the item's
  kind (for example `stated` on a trap).
- `key_hash` hashes `[id, kind, text]` of every item; it changes when an
  item's kind or text changes.
- `recall <suite>` appends one `kind: "recall"` line per unlabelled trial,
  and skips trials already labelled under the current `key_hash` and model.
- A usage-limit reply stops the command without a line for that trial.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_judge.py`: `build_recall_prompt`, `parse_recall`
  (missing item, wrong label for kind), `key_hash`, `unrecalled`.
- `tests/test_evals_run.py`: `main(["recall", ...])` with the fake claude
  on a tmp suite with a `key`: one line per trial, skip on a matching
  `key_hash`, relabel on a changed key, stop on the usage limit.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
