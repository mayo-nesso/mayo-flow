# 04. grill-prep cases `exclude-filter` and `waitlist`

**Status:** done
**Blocked by:** 03
**Touches:** evals/cases/grill-prep/suite.json, tests/test_evals_suites.py (`GrillPrepSuiteTest`)

## Behavior

The grill-prep suite gets the two other reused cases (spec decision 8).
`exclude-filter` on `list-cli` has no trap and serves as the precision
control. `waitlist` on `big-app` runs with `"fixture_setup": false` and has
the four `feature-start-e2e` traps. Both have full keys with settled facts
and decoys, written against the real fixture code.

## Acceptance criteria

- `exclude-filter`: no `trap` item; at least one `settled` and one `decoy`.
- `waitlist`: `"fixture_setup": false`; trap ids `price_for_member`,
  `frozen_migrations`, `promoted_once`, `member_without_email`, equal to
  `FeatureStartE2eSuiteTest.NAIVE_TRAPS` for this case.
- Each `feature` text equals the one in `feature-start-e2e`.
- Each settled item and decoy is true of the fixture (checked by reading
  the fixture code when the key is written).
- Same checks, facts and observations as `persist-tags`.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_suites.py`: extend `GrillPrepSuiteTest` to the three
  reused cases (key shape, no trap in `exclude-filter`, trap ids, feature
  equality, `fixture_setup` on `waitlist`).
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
