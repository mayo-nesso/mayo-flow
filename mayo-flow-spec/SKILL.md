---
name: mayo-flow-spec
description: "Write a feature's spec.md from its grill.md in a fresh Opus agent that reads only the feature folder, never the conversation. Called only by mayo-flow-feature-start after the grill; never asks the user."
version: 2.0.0
---

# Write the feature spec

The spec is written by a **fresh agent** (the Agent tool, general-purpose,
`model: opus`; never the `fork` type, which inherits the whole conversation).
Its brief is the feature folder: `grill.md` (and `design.md` when present).
Before launching, make sure `grill.md` holds everything the spec needs: every
decision, its answer and reason, the open items, constraints, out of scope,
and file paths. If something from the chat matters and is not in it, add it
to `grill.md` first, written so it makes sense without this conversation.
Nothing else from the chat goes to the agent.

Argument: path to the feature folder (`.../YYYY_MM_DD_<slug>/`). If
`grill.md` is missing the grill was skipped for a small feature: write a
short `grill.md` yourself from the feature description first, so the agent
still reads a brief and not the chat.

## 1. Launch

Say the model line first (see `mayo-flow-delegate`):
`Models: spec -> opus (design decisions the tickets build on)`.
Call Agent with `subagent_type: general-purpose`, `model: opus`, and a prompt
that only says: read `<this skill's base directory>/worker.md`, then write the
spec for the feature folder `<path>` as it instructs. No conversation text.

## 2. Handle the report

The agent cannot ask questions. Anything it flagged as an open concern comes
back in its report: relay it to the user and settle it before committing. It
does not commit; the caller does.
