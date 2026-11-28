# 09. Resume loop: facts, judge and budget see every call

**Status:** done
**Blocked by:** 01, 08
**Touches:** evals/run.py (`run_trial`), tests/test_evals_run.py

## Behavior

In a resume trial, facts and observations see the events of every call,
and `trace["replies"]` holds every call's reply in order. The snapshot's
`result_text` is every reply, each under a `--- reply N ---` line, so the
judge reads the rounds with no judge change. Budget and time are per trial:
each call gets `--max-budget-usd` equal to the budget left and a timeout
equal to the time left; the loop stops when either is used up (spec
decision 10).

## Acceptance criteria

- A `forked_skill` event in call 1 makes a `forked_skill` fact true in a
  trial that ends on call 3.
- `trace["replies"]` has one reply per call, in order.
- The snapshot's `result_text` holds every reply in order under
  `--- reply N ---` lines.
- Each call's `--max-budget-usd` is the budget left after the earlier
  calls; the loop stops when no budget or time is left.
- A case without `resume` keeps its snapshot `result_text` as before.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_run.py`: through `main` with the fake claude, one test
  per criterion above.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
