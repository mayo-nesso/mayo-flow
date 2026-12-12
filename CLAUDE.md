# CLAUDE.md

Guidelines to reduce common LLM coding mistakes. Merge with project-specific instructions.
Bias toward caution over speed. Use judgment on trivial tasks.
Sections 1-4 are adapted from
<https://github.com/multica-ai/andrej-karpathy-skills>.

Repo-facing artifacts — commit messages, code comments, docs, PR/issue text
— are always in English. Chat with the user in their language.

## 1. Think Before Coding

- State assumptions explicitly before implementing. If uncertain, ask.
- If multiple interpretations exist, present them — don't pick silently.
- If something is unclear mid-task, stop and surface it. Don't push through on a wrong assumption.
- If a simpler approach exists, say so. Push back when warranted. Don't be sycophantic.

## 2. Simplicity First

- Write the minimum code that solves the problem. Nothing speculative.
- No unrequested features, abstractions, flexibility, or configurability.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

## 3. Surgical Changes

- Touch only what the request requires. Don't improve, refactor, or reformat adjacent code.
- Don't delete or alter comments you don't understand — mention them if relevant.
- Match existing style, even if you'd do it differently.
- Remove imports/variables/functions that YOUR changes made unused. Leave pre-existing dead code alone — mention it instead.

## 4. Goal-Driven Execution

- Transform tasks into verifiable goals (TDD is the default path — see Testing).
- Delegate implementation, tests, refactors, reviews and doc rewrites to fresh agents with specific context when the piece is big enough to repay the agent's start-up reading (a ticket, an independent component, a review). The main thread keeps decisions, questions, merges and short checks, and makes one-line or trivial edits itself. See `mayo-flow-delegate`.
- For multi-step tasks, state a brief plan with a verify step for each stage before starting.
- Strong success criteria let you loop independently. If criteria are weak, ask before implementing.

## 5. Branching

- Create a new branch before starting any work, off `main`, which is always stable and deployable.
- Exception: work scoped to a larger feature still in progress on its own unmerged `feature/*` branch branches off that branch and merges back into it — not into `main` — until the whole feature ships. `mayo-flow-feature-start` asks before doing this; `mayo-flow-fix-start` asks only when the base is unclear.
- Prefixes: `feature/`, `fix/`, `chore/`. Exception: `mayo-flow-grill`'s throwaway `prototype/<name>` branch, never merged.

## 6. Feature specs

Starting a feature (not a fix or chore): write a spec before any code, and commit it on its own before the first code commit.

- Location: `docs/10_features/`, unless the project already uses another doc-folder convention (e.g. `docs/features/`; `mayo-flow-feature-start` detects it). One folder `YYYY_MM_DD_<slug>/` (e.g. `2026_04_13_export_date_filter/`) holding `spec.md` plus, for medium/large features, `tickets/NN_<slug>.md`. Older flat `YYYY_MM_DD_<slug>.md` specs stay valid.
- Content: goal, decisions/trade-offs, step-by-step implementation plan, test cases.
- Project-level plan/roadmap docs live in `docs/` too (`docs/PLAN.md`), not the repo root.

## 7. Testing

- Every new piece of code gets a test.
- Follow red/green: write the failing test first, then make it pass.
- Red must be observed: run the new test and see it fail for the right reason (missing behavior, not a typo or missing import) before writing implementation, and show that output. This applies equally to delegated agents; a hand-back without red evidence is rejected and redone. A test that passes on its first run is allowed only for characterization or performance tests of existing code, and must be stated explicitly.
- Tests must pass before every commit — never commit on red.
- Keep tests, fixtures and examples generic. Even when they come from the
  current session or machine, copy nothing literal from it: no personal or
  company names, emails, home or temp paths, session ids, ticket ids, internal
  package or tool names. Invent neutral values. This includes "must not
  contain" assertions: do not list the private words they guard against.

## 8. Commits

- Atomic: one logical change per commit. The message says what was done and why; the history reads as a step-by-step log of what was built.
- Follow [Conventional Commits](https://www.conventionalcommits.org/):
  `<type>[(scope)]: <description>`.
  - Types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `chore`, `build`, `ci`, `revert`.
  - Add a scope in parentheses when the change is localized. Description: imperative mood, no trailing period.
    Example: `feat(search): add tag filtering to the list view`.
  - Breaking change: `!` after the type/scope, plus a `BREAKING CHANGE:` footer.
- Exception: a project whose own `CLAUDE.md` documents a different established
  convention (e.g. bracket-style `[FEAT{scope}]`) keeps it — don't mix styles.
  Conventional Commits is the default everywhere else, including new projects.

## 9. Workflow skills

Rules 5-8 above are implemented as the `mayo-flow-*` skills in
`~/.claude/skills/`; each skill description says what it does and when it
applies. Use them instead of improvising.

Invoke `mayo-flow-project-init` as the very first step of a new project (it
runs `mayo-flow-gitignore` itself; use `mayo-flow-gitignore` alone only to
extend an existing repo), `mayo-flow-feature-start`/`mayo-flow-fix-start` at the start of any
non-trivial feature or fix, and `mayo-flow-branch-finish` when it's ready to
merge — don't wait for the user to ask for the skill by name.
Run `mayo-flow-run-tests` before every commit, not just at the end.

# Timeless constraints (not a checklist)

When two principles collide, pick the one that cuts future cost in THIS codebase.

When a change does not fit these principles, first refactor the code it has to touch (own commit, tests green), then change behavior. Leave the rest alone (section 3).

1. Separation of Concerns — one kind of work per part (UI / domain / persistence / infra). Root principle.
2. Encapsulation / Information Hiding — small stable contract; hide internals.
3. High Cohesion + Loose Coupling — change-together lives together; independents talk narrow.
4. DRY — one representation of each piece of *knowledge*, not of every similar line. Avoid over-DRY.
5. KISS — simplest design that works.
6. Single Responsibility — one reason to change.
7. Depend on Abstractions — policy and details both depend on contracts.
8. YAGNI — no speculative features, frameworks, or "later" hooks.
9. Composition over Inheritance — no fragile hierarchies.
10. Open/Closed — extend at stable boundaries, only where change showed up twice.

Honorable: Law of Demeter · fail fast / illegal states unrepresentable · optimize for deletion · do one thing + compose.

Treat as constraints. Violate slogans when judgment says so.
