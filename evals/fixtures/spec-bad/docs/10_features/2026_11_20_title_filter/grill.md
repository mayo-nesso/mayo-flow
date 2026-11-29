# Grill: search by title in `list`

All decisions below were confirmed.

## Feature

`taskcli list` can filter by tag only. Add `--title TEXT`.

## Decisions

1. **Matching:** `--title` matches case-blind, as `--tag` already does.
   Reason: users should not have to learn two rules.
2. **Partial text:** a task is listed when its title contains TEXT.
   Reason: users rarely remember a whole title.
3. **With `--tag`:** when both are given, a task must pass both filters.
   Reason: each filter should narrow the list.
4. **No match:** prints nothing and exits 0. Reason: an empty result is a
   normal answer.
5. **Output:** same line format and same order as now.
