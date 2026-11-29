# `mayo-flow-spec` does not link `design.md` — 2026-11-29

**Completed:** 2026-11-29

**Reported as:** spec eval, `design-brief` case, n=3. One skill trial used the
exact string of `design.md` and named the file in its reply, but `spec.md` had
no mention of it. See
`docs/features/archived/2026_11_28_spec_eval/spec.md`.

## 1. The skill never asks for the design brief — fixed in the skill text, eval not rerun

**Files:** `mayo-flow-spec/SKILL.md` (section 1, "Read")

**Problem:** the inputs listed are `grill.md`, the code and a spec template.
`design.md` is not named, so reading and linking it is left to chance.
`mayo-flow-feature-start` and `mayo-flow-design` both say the spec links it.

**Effect:** a UI feature can get a spec with no pointer to its design brief.
Later steps that read only the spec then miss it.

**Fix:** add `design.md` to the "Read" list and say to link it from
`spec.md`, also when an established template is used. Bump to 1.0.3. One
bullet, rather than a new section in the default template, because a
template section would not reach projects with their own template.

**Test:** a text test on `SKILL.md` (`tests/test_skill_spec.py`). It guards
the instruction, not the model's behaviour. Behaviour needs a paid eval run of
`design-brief`, which waits for the owner's OK.

## Not investigated / out of scope

- Other files a feature folder may hold.
- The eval's fragile regexes.
