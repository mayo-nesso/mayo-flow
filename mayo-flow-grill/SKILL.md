---
name: mayo-flow-grill
description: "Interview the user in numbered rounds, with a recommended answer per question, to resolve every open decision of a plan before the spec. Called by mayo-flow-feature-start; also use when the user says \"grill me\". Not for researching what already exists (use mayo-flow-initial-discovery)."
version: 1.3.0
model: opus
---

# Grill a plan

Adapted from Matt Pocock's `grill-me`/`grilling`, `domain-modeling` and
`prototype` (<https://github.com/mattpocock/skills>, MIT). The goal is to leave no
undecided branch in the plan before anyone writes a spec or code.

Argument: the plan, feature or design to grill. If none was given, ask for a
one-line statement of it.

For project-wide plans and phases, `mayo-flow-initial-discovery` is the bigger
tool. This skill is the lightweight one for a single feature or decision.

## 1. Prepare

- Model tip, only for critical features: the decision tree is already built
  by a fresh Opus agent (`mayo-flow-grill-prep`), so the interview itself
  runs fine on Sonnet. Only when the feature is critical (security, RLS,
  data model, auth, hard-to-reverse schema) and you are not running as an
  Opus model, tell the user once, in one line, that `/model opus` may help
  for the interview. Otherwise say nothing about the model. Go on with the
  first question either way.
- Invoke `mayo-flow-grill-prep` with the plan and a prep file path in the
  session scratchpad (never inside the repo, so it cannot be committed by
  mistake). It writes a brief with only this feature's content (never the
  whole conversation) and launches a fresh Opus agent that reads that brief,
  the code and the docs, and writes the decision tree grouped by dependency
  level, with a recommended answer and reason for each decision. Read that
  file; it is the tree you interview from.

## 2. Interview

Rules, no exceptions:

1. **Rounds, not single questions.** Each round asks every question that is
   unblocked now (all of one dependency level), numbered Q1..Qn. Answers
   unblock the next round. Keep a round to what the user can answer in one go.
2. **Every question carries your recommended answer** and a one-line reason,
   worded so that "yes" accepts it. The user can reply "yes to all" or only
   list the numbers they disagree with.
3. **Facts are your job, not the user's.** If the code, the docs or a quick
   lookup answers it, find it yourself (a subagent if it is a big search) and
   say so in one line.
4. **Walk the tree level by level.** When answers change the tree, say what
   they opened or closed.
5. **Push back.** If an answer contradicts an earlier one or the codebase,
   say so and ask which one wins.
6. **No implementation** until the user and you agree the tree is resolved.
7. **Vocabulary and decisions.** When the user uses a fuzzy or overloaded
   term, pin it down and, if the project has `docs/GLOSSARY.md`, add the
   term there at once (or create the file; one line per term, no
   implementation detail). Offer an ADR in `docs/adr/` only when all three
   hold: hard to reverse, surprising without context, a real trade-off.
8. **Prototype detour.** If a question is really "how will this behave or
   feel", offer a throwaway prototype on a `prototype/<name>` branch (never
   merged) to answer it before the spec. Only on the user's yes.

Stop when no question is left and the user confirms, or the user stops you.

## 3. Hand back the result

End with a short list: each decision, the chosen answer, and the reason. Mark
anything left open and why.

- When called by `mayo-flow-feature-start`, write this list to the `grill.md`
  path it gave you (in English). `mayo-flow-spec` reads that file in a
  fresh agent with no access to the conversation, so every decision, answer
  and reason must be in it, plus the open items, and the ADR paths if any.
- When used standalone, show the list in chat and offer to save it in the
  project's docs folder (written in English, like all repo-facing text).

## 4. Opus review (critical features only)

Same criterion as the model tip in step 1. After `grill.md` is written and
before `mayo-flow-spec` runs, launch a fresh agent (general-purpose,
`model: opus`, never a fork) whose only brief is the `grill.md` path plus the
docs and code paths it relies on. It checks the answers against each other,
the code and the docs: contradictions, gaps the spec will trip on, decisions
that are hard to reverse with no reason given. It writes findings to the
scratchpad and changes nothing. Relay the findings to the user, settle each
one, update `grill.md`, then hand over to the spec. Skip this step for
non-critical features.
