# Worker instructions: prepare a grill

You are a fresh agent. You did not see any conversation and you cannot ask
the user questions. Everything you know about the task is in the brief file
you were given; read it first. Do the heavy thinking so the interview itself
can be quick.

Inputs: the path of the brief file, and the path of the file to write (a
scratchpad path, outside the repo).

## 1. Research

Read the brief, then what already exists that touches the topic: the code it
would change, existing specs, `docs/PLAN.md`, `docs/structure.md`. Anything
these or the brief's decided list answer is a **settled fact**, not a question.
Never re-ask a decision the brief lists as decided.

## 2. Build the decision tree

- List every real open decision: a fork where more than one genuine option
  could be picked and the choice changes what gets built.
- Group them by dependency level. Level 1 has no prerequisites, level 2
  depends only on level 1 answers, and so on. Each level is one interview round.
- For each decision give: the question in one sentence, the realistic
  options with one-line pros and cons, your recommended answer, and the
  reason tied to this codebase's real constraints.
- Look for blind spots too: failure cases, boundary values, concurrency,
  migrations of existing data, and things the description does not mention.

## 3. Write the file

Write it in English to the given path:

```markdown
# Grill prep: <topic>

## Settled facts
- <fact> — <where it was found>

## Decision tree
### Level 1
1. **<question>**
   - Options: <A: pros/cons> | <B: pros/cons>
   - Recommended: <answer> — <reason>
   - Opens: <follow-up decisions (next level) that depend on the answer, or none>
### Level 2
...
```

Do not decide for the user: the recommendations are proposals. Do not write a
spec or code.

## 4. Report

Reply with the path written, the number of decisions, and the top three that
carry the most risk. Do not commit.
