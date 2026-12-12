# 01. Fact kinds `forked_skill` and `changes_within`

**Status:** done
**Blocked by:** none
**Touches:** evals/checks.py (`FACT_KINDS`), tests/test_evals_checks.py,
tests/test_evals_suites.py (excluded fact kinds of the handoff-resume suite)

## Behavior

A case can declare a `forked_skill` fact or observation (field `skill`). It
is true only when the trace shows that the skill ran in a fork and did work:
either a `Skill` tool use with `input.skill` equal to the name and at least
one event whose `parent_tool_use_id` is that tool use's id, or events under
`forked-command-<skill>` (spec decision 6). A case can also declare
`changes_within` with an `allow` list. It is true when every changed or
untracked path is allowed (spec decision 14).

## Acceptance criteria

- `forked_skill` is true for a `Skill` use whose `input.skill` equals the
  name and that has a child event under its id.
- `forked_skill` is false for the same `Skill` use with no child event.
- `forked_skill` is true for events under `forked-command-<skill>`.
- `forked_skill` is false when only another skill forked.
- `changes_within` is true when only allowed paths are changed or
  untracked. A path passes if it equals an entry, or starts with an entry
  that ends in `/`.
- `changes_within` is false for any other path, including a change to a
  tracked file.
- Both kinds work through `fact_checks(repo, base, trace, facts)`, in
  `facts` and in `observe`.
- Full suite green: `python3 -m unittest discover -s tests`.

## Tests

- `tests/test_evals_checks.py`: the four `forked_skill` cases above, with
  hand-built traces.
- `tests/test_evals_checks.py`: `changes_within` on a tmp repo: allowed
  untracked file, allowed directory prefix, other untracked file, change to
  a tracked file.
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
