---
name: mayo-flow-reprompt
description: "Make the current task deeper, not bigger: name what a top professional would do, the rawest source material, the methods and tools, and the independent check, then rewrite the prompt to ask for exactly that. Use when the user says \"reprompt\", \"hazlo más deep\", \"más profundo\" or runs /mayo-flow-reprompt, with or without a task text. Not for scoping a new feature (use mayo-flow-grill)."
version: 1.0.0
---

# Reprompt: a deeper version of the task

Adapted from Felix Rieseberg, "How to be more ambitious: a tutorial for humans
with models" (<https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/>).
The goal is a deeper task, not a bigger one. Do not add scope. Raise the
quality bar of the same task.

Argument: the task or prompt to deepen. If none was given, take the task the
user is working on now from the conversation (the last request and the work
done on it). Say in one line which task you took. If you cannot tell, ask for
a one-line statement of it.

## 1. Answer four questions

Answer these about the task, in this order. Do not skip one. Be specific to
this task and this repo. Look at the code, the docs and the conversation
first (a subagent if the search is big). Do not guess what a file says.

1. **Top professional.** What would a top professional in this field do here
   that the user is not asking for? Name the moves, not the traits.
2. **Rawest material.** What raw material would they start from, instead of
   what has already been digested for the user (summaries, our own earlier
   notes, a prior answer of the model)? Examples: the source code and the
   logs, the primary spec or RFC, the real data, the production trace.
3. **Methods and tools.** What specific methods and tools would they use?
   Name real ones (a profiler, a property test, a bisect, a query, a
   standard). No generic words like "best practices".
4. **Independent check.** What, other than the model or the user, would show
   the result is right? Name something outside both: a test that can fail, a
   reference implementation, real data, a tool exit code, a measurable
   number.

Keep each answer to a few lines.

## 2. Rewrite the prompt

Write one new prompt that asks for exactly what the four answers say. Rules:

- Same task, same scope. Deeper means: start from the raw material, use the
  named methods, and finish with the independent check. It does not mean more
  features.
- Put the independent check in the prompt as a done-criterion. Work is done
  when that check passes, not when the model says so.
- Write it so the user can run it as is. Write it in the language the user
  uses in the chat.
- If an answer needs something the user must supply (a log, access, data),
  list it after the prompt as "you need to give me", one line each.

## 3. Hand it back

Output, in this order: the four answers, the rewritten prompt in one quote
block, and the "you need to give me" list if any. Then stop. Do not run the
new prompt. Run it only after the user says yes or edits it.

If the user says yes, treat the rewritten prompt as the new request. If it
changes the plan of work in progress, say so in one line first.
