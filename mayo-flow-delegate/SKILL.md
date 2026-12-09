---
name: mayo-flow-delegate
description: "Delegate implementation, tests, refactors, reviews and doc rewrites to fresh agents while the main thread coordinates. Use while working a ticket set, or when the user says delegate, parallel or agents. Not for answering questions or one-line edits."
version: 1.3.0
---

# Delegate the work, coordinate the result

## 1. Roles

The main thread coordinates: decisions, questions to the user, merges,
conflict resolution, short verifications and one-line or trivial edits. Agents
take the pieces big enough to repay their start-up reading: implementation,
tests, refactors, reviews and doc rewrites. Each agent starts fresh, so give it
specific context; it does not see this conversation.

**Brief rule.** The prompt or brief file of an agent carries only what the
task needs: the goal, the decisions already made (verbatim, with reasons), the
constraints and the paths to read. Never a copy of the conversation, and never
earlier topics unrelated to the task (other features, audits, past fixes). A
long conversation is mostly noise to the agent and a cost to the user. When
the context is more than a few lines, write it to a brief file (the session
scratchpad, or the feature folder when it belongs in the repo, as `grill.md`
and `spec.md` do) and point the agent at the path. Use a general-purpose
agent, not the `fork` type, because a fork inherits the whole conversation.
The skills `mayo-flow-spec` and `mayo-flow-tickets` follow this rule. Their
input is in files, and they run late, when the conversation is long.
`mayo-flow-grill-prep` is a fork on purpose: it runs at the start of a
feature, when the conversation is short and a fork costs less.

## 2. Models

Pass `model` explicitly in every Agent call. A skill's frontmatter `model:` only
sets the model when that skill itself runs; it does not carry over to an Agent call.

- Running and reporting the suite (`mayo-flow-run-tests`): `haiku`. It is
  command execution, not judgment.
- Reviewing tests (red evidence, weak or brittle assertions, mocks that hide
  behaviour): `sonnet`.
- Implementation, refactors and doc rewrites: pick by how critical the work
  is, not `haiku` by default.
  - `opus` only for critical work: security, authentication and authorization,
    row-level security and tenant isolation, database and schema design
    (tables, constraints, triggers, definer functions, migrations), payments,
    anything destructive or hard to reverse, and cross-cutting design choices
    that later tickets build on.
  - `sonnet` for everything else that is mechanical or well bounded: small
    refactors, UI wiring and copy, seed and preview data, test fixes and
    locators, docs, config.
  - When a ticket mixes both, use `opus` only if the critical part is a real
    part of the diff; otherwise split it or use `sonnet`.
- Model line: the turn that launches agents starts with one line of visible
  text, before any tool call and before the Agent call. It lists every agent
  you plan (implementation, review, suite run) in this format:
  `Models: <ticket or role> -> <model> (<reason>); ...`
  If a skill has to write the agent's input first (the brief in
  `mayo-flow-grill-prep`, `grill.md` for `mayo-flow-spec`, spec edits for
  `mayo-flow-tickets`), write the line after that, right before the Agent call.
  Thinking does not count; the user must see the line to overrule it. If you
  add a model later, write a new `Models:` line before the Agent call that
  first uses it. A project memory or the user's instruction wins over these
  defaults.

## 3. Prompt checklist

Every agent prompt includes:

- The ticket and spec paths, and the files to read first. Context only from
  the brief rule in section 1, not from the conversation.
- Constraints: scope, files it must not touch, the branch it works on.
- Strict TDD: run each new test and see it fail for the right reason before
  implementing, and report that red output in the hand-back.
- Run the full suite and report the real output (`mayo-flow-run-tests`).
- Never chain `git commit` after an unchecked step; use && and check exit codes.
- Use Edit, not `sed -i` (BSD sed on macOS parses `-i` differently).
- Verify `git status` shows the ticket status edit before committing.

## 4. Parallel agents

- One worktree per parallel agent, branching from the current feature branch
  and merging back into it.
- Put new code in new files and wire it in with one-line edits to shared
  files, to avoid conflicts. The tickets' `Touches` fields and the Parallel plan
  in `tickets/README.md` show where tickets collide.

## 5. Merging back

- Merge in wave order.
- Resolve additive conflicts by keeping both sides.
- Re-run the suite after each merge.
- Remove merged worktrees and branches.

## 6. Verify every hand-back

A hand-back is a claim, not a fact. The coordinator re-runs the suite and
checks the diff. Reject and redo any hand-back that admits missing red, even
in a footnote.
