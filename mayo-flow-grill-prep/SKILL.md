---
name: mayo-flow-grill-prep
description: "Prepare a grill's decision tree in a fresh Opus agent that gets only a feature brief, never the conversation: every open decision ordered by dependency, each with a recommended answer and reason. Called only by mayo-flow-grill; non-interactive."
version: 2.0.0
---

# Prepare a grill

The heavy thinking runs in a **fresh agent** (the Agent tool, general-purpose,
`model: opus`; never the `fork` type, which inherits the whole conversation).
The conversation can be long and mostly about other things; the agent must see
only the feature. So the coordinator writes a brief file and the agent reads
that file, nothing else from this chat.

Arguments: the plan or feature description, and the path of the file the
agent writes (a scratchpad path, outside the repo).

## 1. Write the brief

Write `<scratchpad>/grill-brief-<slug>.md` in English, from the conversation,
with only what concerns this feature:

- the feature in a few sentences and its goal;
- **decided** items, each verbatim as the user stated it, with the reason if
  given (the agent must not re-ask these);
- constraints that came up (scope, out of scope, deadlines, what must not
  change);
- paths of the files and docs to read first (code, specs, PLAN decisions);
- candidate open topics you already see, as hints, not as limits;
- if the owner's notes live in a memory or notes file, copy their content
  here (do not rely on the agent reading the memory folder).

Leave out everything else: earlier tasks, audits, other features, tool
output, chatter. If a sentence would mean nothing to someone who has not seen
this chat, rewrite it with the file path or the fact it needs.

## 2. Launch the agent

Before the call, say the model line (see `mayo-flow-delegate`):
`Models: grill prep -> opus (decision design for the feature)`.
Then call Agent with `subagent_type: general-purpose`, `model: opus`, and a
prompt that only says: read `<this skill's base directory>/worker.md` and the
brief at `<brief path>`, follow the worker instructions, and write the result
to `<prep path>`. The prompt carries no conversation text.

## 3. Read the result

Read the prep file. The agent's report names the number of decisions and the
three that carry the most risk. If the file contradicts a decided item or
re-asks one, drop that decision before the interview and say so in one line.
Do not commit.
