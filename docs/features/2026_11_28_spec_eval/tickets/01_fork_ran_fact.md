# 01. Fact kind `fork_ran`

**Status:** todo
**Blocked by:** none
**Touches:** evals/checks.py (`FACT_KINDS`), tests/test_evals_checks.py

## Behavior

A case can declare `{"id": "fork_ran", "kind": "fork_ran"}` (as an
observation) and learn whether the spec was written inside a forked sub-agent.
It is true when a `Write` or `Edit` whose path ends in `spec.md` sits in an
event with a non-empty `parent_tool_use_id` (spec decision 8). The trace shape
is assumed here and confirmed on the first smoke trace (ticket 07).

## Acceptance criteria

- True for a fake trace with a sub-agent `Write` of
  `docs/10_features/<folder>/spec.md`.
- True for a sub-agent `Edit` of the same file.
- False for the same `Write` on the main thread (no or empty
  `parent_tool_use_id`).
- False for a sub-agent `Write` of another file, and for a trace with no
  `Write` at all.
- Reached only through `fact_checks`; an unknown kind still raises.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_checks.py`: one test per criterion above, through
  `fact_checks` on hand-built fake traces.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
