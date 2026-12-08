# Worker instructions: break a spec into tickets

Input: path to the feature folder (or its `spec.md`). Tickets live as markdown
files in the repo, next to the spec. No external tracker. Your brief is the
spec; read it fully.

## 1. Gather context

Read `spec.md` fully. Explore the code the feature touches, so slices match
the real architecture and vocabulary. If a small prefactor makes the change
easier, make it the first ticket: make the change easy, then make the easy
change.

## 2. Draft vertical slices

- Each ticket cuts a complete path through every layer it needs and can be
  demonstrated on its own. Not "the database", then "the API", then "the UI".
- Each ticket fits in one working session / one context window.
- Exception: a large mechanical change across the codebase. Sequence it as
  expand, migrate in batches, contract.
- Describe end-to-end behavior and acceptance criteria. Do not name files or
  paste code, unless a snippet captures a decision more precisely than prose.
- Record blockers: which tickets must be `done` first.
- A ticket that changes a screen gets the UI acceptance criteria listed in
  `mayo-flow-design` (states, touch targets, contrast, copy, `critique` clean).

## 3. Write the files

You are a fresh agent. You did not see any conversation and you cannot ask the
user questions. You write a draft; the caller reviews it with the user and
edits the files until granularity and dependencies are approved.

In `<feature-folder>/tickets/`, one file per ticket, written in dependency
order, named `NN_<slug>.md`:

```markdown
# NN. <Title>

**Status:** todo
**Blocked by:** none | NN, NN
**Touches:** <shared wiring files>

## Behavior
<what works end to end when this ticket is done, 2-4 sentences>

## Acceptance criteria
- <observable, testable criterion>

## Tests
- <the failing tests to write first>
- Red must be observed: run each new test and see it fail for the right
  reason (missing behavior, not a typo or missing import) before
  implementing, and show that output.
```

## 4. Report

Reply with the numbered list: title, blocked-by, and what can be demonstrated
when done. Then add a **Parallel plan** block, derived from the spec and code
only (this skill cannot ask questions):

- Waves: groups of tickets whose blockers are all in earlier waves, so each
  wave can run together.
- Overlaps: the shared files (from each ticket's `Touches`) that more than one
  ticket in the same wave touches.
- Rule: colliding tickets are serialized, or told to put new code in new files
  and wire it in with a one-line edit to the shared file.

Save the same block to `<feature-folder>/tickets/README.md`.

Do not commit; the caller commits the `tickets/` folder alone after the
user approves.

