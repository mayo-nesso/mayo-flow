---
name: mayo-flow-delegate
description: "Delegate implementation, tests, refactors, reviews and doc rewrites to fresh agents while the main thread coordinates. Use while working a ticket set, or when the user says delegate, parallel or agents. Not for answering questions or one-line edits."
version: 1.4.0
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
agent, not the `fork` agent type, because that type inherits the whole
conversation. A skill with `context: fork` is a different case: see "Fork or
fresh agent" below.

## Fork or fresh agent

A skill with `context: fork` runs in its own subagent. It sees only its
arguments and the files, not the conversation, and the main thread takes no
extra turns. An Agent call is isolated in the same way, but the main thread
takes extra turns to launch it and to read its result. Each turn reads the
whole conversation again. Measured in `docs/evals/fork-vs-agent.md`: a fork
costs about 0.20 USD per call at any conversation size. An agent costs about
0.40 USD plus 0.10 USD for each 100k tokens of conversation.

`mayo-flow-grill-prep`, `mayo-flow-spec` and `mayo-flow-tickets` are forks.
Default to a fork. Use a fresh agent when 3 of these 5 are true:

1. More than one worker must run at the same time.
2. The model or the tools change from call to call.
3. The main thread must read and check the content, not only the file path.
4. The worker needs facts from the conversation that do not fit in the
   arguments or in a file.
5. The user wants to send follow-up messages to the worker.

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
