---
name: mayo-flow-tickets
description: "Split a feature spec into tracer-bullet tickets (thin vertical slices with blocking edges) as markdown files in the feature folder, drafted by a fresh Opus agent that reads only the spec. Called by mayo-flow-feature-start for medium/large features, or when the user asks to split a spec into work items. Not for writing the spec."
version: 2.0.0
---

# Break a spec into tickets

Adapted from Matt Pocock's `to-tickets`
(<https://github.com/mattpocock/skills>, MIT). Tickets live as markdown files in the
repo, next to the spec. No external tracker.

Argument: path to the feature folder (or its `spec.md`). If none was given,
use the feature folder matching the current `feature/<slug>` branch.

## 1. When to use it

Medium and large features only: more than about three implementation steps,
or steps that depend on each other. For a small feature the spec's
"Implementation plan" is enough. Say so and stop.

## 2. Launch the drafting agent

The draft is written by a **fresh agent** (the Agent tool, general-purpose,
`model: opus`; never the `fork` type, which inherits the whole conversation).
Its brief is `spec.md`. If something from the chat matters for the slicing and
is not in the spec, add it to the spec first, written so it makes sense
without this conversation. Nothing else from the chat goes to the agent.

Say the model line first (see `mayo-flow-delegate`):
`Models: tickets -> opus (slicing and blocking edges for the whole feature)`.
Call Agent with `subagent_type: general-purpose`, `model: opus`, and a prompt
that only says: read `<this skill's base directory>/worker.md` and draft the
tickets for the feature folder `<path>` as it instructs. No conversation text.

## 3. Review and commit

Show the user the agent's numbered list and Parallel plan, and iterate on the
files until granularity and dependencies are approved. The caller then commits
the `tickets/` folder alone as `docs: add tickets for <slug>` (or the repo's
own documented convention).

## 4. Working the tickets

Pick a ticket whose blockers are all `done`, run the TDD loop, and set
`**Status:** done` in the same commit as its code.
`mayo-flow-branch-finish` checks that every ticket is `done` before it
archives the feature.

Update the status with the Edit tool, not `sed -i` (BSD sed on
macOS parses `-i` differently), and check that `git status` shows the ticket file modified before
committing. To hand tickets to agents, see `mayo-flow-delegate`.
