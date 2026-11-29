# Default output folder is a personal one — 2026-11-29

**Completed:** 2026-11-29

**Reported as:** security audit, finding 9. The teaching-page skills save to
`~/sDeveloper/Docs` and create it for users who do not have it.

## 1. No fallback — fixed

**Files:** `mayo-interactive-understanding-html/render.py`, its `SKILL.md`,
`mayo-interactive-diagramer/SKILL.md`, `explain-diff-html/SKILL.md`

**Fix:** use `~/sDeveloper/Docs` only when it already exists, else
`~/Documents`, else the current folder. The owner chose this order.

## Not investigated / out of scope

- The machine-specific plugin note in `mayo-flow-design` (same finding).
