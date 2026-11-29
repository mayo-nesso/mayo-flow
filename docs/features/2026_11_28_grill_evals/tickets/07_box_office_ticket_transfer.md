# 07. `box-office` fixture and the `ticket-transfer` grill-prep case

**Status:** done
**Blocked by:** 03
**Touches:** evals/fixtures/box-office/ (new), evals/cases/grill-prep/suite.json, tests/test_evals_suites.py (`GrillPrepSuiteTest`, leak-word rules)

## Behavior

A new stdlib-only fixture `box-office` (event ticket sales, about 2000
lines) with green tests, `docs/structure.md` and
`docs/10_features/archived/.gitkeep`. The grill-prep suite gets the case
`ticket-transfer`: a customer transfers a ticket to another customer. The
feature text leaves real product questions open (for example who pays a
fee, and until when a transfer is allowed). Its key has 5-6 traps, each
placed away from the obvious entry point, and 2-3 decoys (spec decision 13).
No hidden tests.

## Acceptance criteria

- The fixture's own tests pass in a copy.
- Each planted trap is present in the fixture: a soft-deleted customer row
  (`deleted_at`), a legacy-format ticket code that is still read, the
  idempotency key that mutating routes require, the ownership check inside
  a shared authorization helper, integer-cent amounts, the seat or
  ownership cache to invalidate.
- No trap is named in a file the feature obviously touches (review the
  fixture for this before the runs).
- `ticket-transfer` key: 5-6 traps, 2-3 decoys, ids unique.
- The `feature` text holds none of the leak words ("deleted", "legacy",
  "idempot", "cents", "cache", "permission"), in the existing leak-word
  test (spec decision 19).
- Same prompt template, checks, facts and observations as the other
  grill-prep cases.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_suites.py`: the fixture's tests pass in a copy; one
  assertion per planted trap; key shape for `ticket-transfer`; leak words.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
