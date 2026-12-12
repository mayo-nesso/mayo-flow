# 08. Resume loop: a case answers itself over N calls

**Status:** done
**Blocked by:** none
**Touches:** evals/trace.py (`parse_trace`), evals/run.py (`run_trial`, `check_condition`, `_both_phases`), tests/test_evals_trace.py, tests/test_evals_run.py (fake claude)

## Behavior

`parse_trace` returns the `session_id` of the `init` event. A case may have
`"resume": {"reply", "until", "max_calls"}`. `run_trial` runs the first
call as today. While no file matches `until` and fewer than `max_calls`
calls were made, it runs `claude -p --resume <session_id> "<reply>"` with
the same flags. Each call writes `<case>-<stamp>-<trial>.callN.jsonl`; the
last call's trace is `trace_path`. The record gets `calls` (one entry per
call with `trace_path`, `cost_usd`, `num_turns`, `duration_ms`, `tokens`,
`error`), and top-level cost, turns, time and tokens are the sums
(`_both_phases` generalized to N traces). `check_condition` refuses
`baseline` on a resume case (spec decisions 9, 10).

## Acceptance criteria

- `parse_trace` returns the `init` event's `session_id`.
- A resume case whose fake writes the `until` file on call 3 makes 3 calls;
  calls 2 and 3 pass `--resume <session_id>` and the reply as the prompt.
- The loop stops at `max_calls` when the `until` file never appears.
- The record has `calls` with one entry per call; top-level cost and turns
  are the sums.
- `--baseline` on a resume case is refused.
- A case without `resume` makes one call; its record is as before (no
  regression, two-phase cases included).
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_trace.py`: `session_id` from the `init` event.
- `tests/test_evals_run.py`: the fake claude gets a mode that writes a file
  only on call N and records `--resume` in its argv; tests for the call
  count, the argv, the `max_calls` stop, `calls` and sums, the refused
  baseline, and the one-call case.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
