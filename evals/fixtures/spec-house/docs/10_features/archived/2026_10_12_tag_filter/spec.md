# `list --tag`

**Owner:** CLI maintainer. **Status:** shipped.

## Problem

`list` prints every task. With many tasks, users cannot find the ones for one
topic.

## Approach

`taskcli list --tag TAG` prints only the tasks that have that tag. The match
is exact. The filter lives in `filter_tasks`, so `cli.py` only passes the
value through.

## Rollout

Ships in one release. `list` without the flag does not change.

## Risks

- A typo in the tag gives an empty list, which looks like "no tasks".
- Tags that differ only in case are different tags.
