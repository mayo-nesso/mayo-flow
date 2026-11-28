# Grill: a `tags` command

All decisions below were confirmed.

## Feature

Users cannot see which tags exist. Add `taskcli tags`.

## Decisions

1. **Output:** one line per tag: the tag, a tab, the number of tasks that have
   it. Reason: same tab-separated style as `list`.
2. **Order:** sorted by tag name. Reason: the output stays stable between runs.
3. **Case:** `Home` and `home` are two lines. Reason: `list --tag` treats them
   as two tags.
4. **No tags:** print nothing and exit 0. Reason: scripts read the output.
5. **Repeated tag on one task:** the task counts once for that tag. Reason: the
   number is a count of tasks.
