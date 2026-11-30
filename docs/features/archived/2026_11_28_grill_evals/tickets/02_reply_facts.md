# 02. Reply fact kinds `rounds` and `each_question_recommends`

**Status:** done
**Blocked by:** none
**Touches:** evals/checks.py (`FACT_KINDS`), tests/test_evals_checks.py,
tests/test_evals_suites.py

## Behavior

Two fact kinds read the model's replies. They use `trace["replies"]` (one
reply per call, filled by the resume loop in ticket 09) and fall back to
`[trace["result_text"]]` when `replies` is missing. `rounds` is the number
of replies with at least one numbered question (`Q\d+`).
`each_question_recommends` is true when at least one `Q\d+` item exists and
the block of every item (to the next item or the end of the reply) holds
"recommend", case-insensitive (spec decision 14).

## Acceptance criteria

- `rounds` counts the replies that hold at least one `Q\d+` item; it is 0
  when no reply holds one.
- `each_question_recommends` is true when every `Q` item says
  "recommended"; false when one item lacks it; false when there are no `Q`
  items.
- Both kinds fall back to `result_text` when `replies` is missing.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_checks.py`: the cases above through `fact_checks`, with
  hand-built traces (multi-reply, single `result_text`, no questions,
  one item without "recommend").
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
