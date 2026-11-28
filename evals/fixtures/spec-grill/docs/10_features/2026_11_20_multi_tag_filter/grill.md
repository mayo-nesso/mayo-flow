# Grill: several tags in `list --tag`

All decisions below were confirmed.

## Feature

`taskcli list` filters by one tag. Let `--tag` be given more than once.

## Decisions

1. **How tags combine:** a task is listed only when it has every tag given
   (AND), not just one of them. Reason: each extra tag should narrow the list.
2. **Unknown tag:** a tag that no task has prints nothing and exits 0.
   No warning and nothing on stderr. Reason: scripts read the output, and an
   empty result is a normal answer.
3. **Syntax:** repeat the flag (`--tag a --tag b`). No comma-separated value.
   Reason: a tag may itself contain a comma.
4. **Matching:** each tag is compared the same way a single `--tag` is
   compared today. Reason: no change for current users.
5. **Output:** same line format and same order as now.
