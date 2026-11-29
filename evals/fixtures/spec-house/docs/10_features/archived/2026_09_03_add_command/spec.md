# `add` command

**Owner:** CLI maintainer. **Status:** shipped.

## Problem

There is no way to record a task from the terminal. Users edit the JSON file
by hand and break it.

## Approach

`taskcli add TITLE` appends one task to the store. `--tag` can be repeated.
The new task is printed in the same line format that `list` uses.

The id is the number of stored tasks plus one. Nothing removes tasks, so ids
stay unique.

## Rollout

Ships in one release. A missing store file counts as empty, so users do
nothing to upgrade.

## Risks

- Two `add` calls at the same time can lose one task. Not handled.
- A broken store file raises a traceback.
