# 06. Recall table in `report`

**Status:** todo
**Blocked by:** 05
**Touches:** evals/report.py (`render_report`), evals/run.py (report wiring), tests/test_evals_report.py

## Behavior

`run.py report <suite>` passes the suite's keys (`{case id: key}`) to
`render_report`. When `recall` lines exist, the report adds one table per
case and condition: trap recall (named over total, summed over trials, plus
the per-trial named counts), settled-stated rate, count of settled items
asked as questions, decoys flagged, cost, tokens, n. Only labels whose
`key_hash` matches the current key count (spec decision 12).

## Acceptance criteria

- With `recall` lines, the table shows every column above per case and
  condition.
- `recall` lines with an old `key_hash` are ignored.
- Rows without `recall` lines render exactly as before.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_report.py`: the three cases above, asserted as text on
  hand-built records.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
