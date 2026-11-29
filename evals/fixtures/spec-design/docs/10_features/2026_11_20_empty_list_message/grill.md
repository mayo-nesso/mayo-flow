# Grill: a message for an empty list

All decisions below were confirmed.

## Feature

`taskcli list` prints nothing when there is no task to show. Print one short
line instead, so an empty result does not look like a broken command.

## Decisions

1. **When:** the line is printed whenever `list` has no task to show, with or
   without `--tag`. Reason: both cases look the same to the user today.
2. **One message:** the same line in both cases; it does not repeat the tag.
   Reason: one line is enough and there is nothing to escape.
3. **Stream and status:** the line goes to stdout and the command exits 0.
   Reason: an empty list is a normal answer, not an error.
4. **Non-empty lists:** no change to the line format or the order. Reason: no
   change for current users.
5. **`add`:** no change. Reason: it always prints the new task.
