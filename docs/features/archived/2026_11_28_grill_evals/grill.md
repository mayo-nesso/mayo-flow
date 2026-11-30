# Grill: eval suites for mayo-flow-grill and mayo-flow-grill-prep

Date: 2026-11-28. Branch: `feature/grill-evals`.
Context: `docs/features/2026_11_18_skill_evals/spec.md` (Skill backlog, feature-start overhead results).

## Goal

Add two suites to the existing `evals/` harness: one for `mayo-flow-grill-prep`
and one for `mayo-flow-grill`. The gap they close: in headless feature-start
runs the grill ran inline and no isolated Opus research ran
(`subagents_used` 0), so the isolated chain was never measured.

## Owner decisions made before the grill

- The grill is evaluated with a scripted "yes to all" user. No LLM user
  simulator. No pushback test.
- Grill-prep is compared skill vs a direct-prompt baseline. The judge scores
  recall of seeded code-level traps, precision of settled facts and
  recommendation quality. Pattern: branch-finish (`block_skills_hook`
  baseline, `recheck`, opus judge, n=3).
- A new large or ambiguous case with a new fixture is added on top of the
  existing list-cli cases (`exclude-filter`, `persist-tags`) and `waitlist`.

## Smoke findings (2026-11-28, about $2.3 in total)

These facts were measured, not guessed. Smoke dirs were in the session scratchpad.

- Forced `/mayo-flow-grill-prep` in `claude -p` forks for real. The fork runs
  on Opus (parent session was Sonnet). Its tool calls are in the stream-json
  trace with `parent_tool_use_id` (`forked-command-mayo-flow-grill-prep` for a
  forced slash command).
- `/mayo-flow-grill` called directly invokes grill-prep as a `Skill` tool call
  whose input has `skill: mayo-flow-grill-prep`. The fork's tool calls hang
  under that call's id. So "grill-prep ran isolated" can be checked in the trace.
- `claude -p --resume <session_id> "yes to all"` keeps the same session id,
  state and model. A grill on the small `list-cli-trap` fixture took 3 calls
  (round 1, round 2, close with `grill.md` written) and cost about $1.9.
- Earlier `subagents_used` 0 came from feature-start running the chain inline,
  not from a headless limit.

## Decisions

All answers below are the recommended ones, accepted by the owner.

### Level 1

1. **Smoke runs before designing the harness?** Yes. Done, see findings above.
   Reason: the only earlier evidence suggested headless might differ.
2. **Where does grill-prep write its output for the judge?** A path inside the
   fixture that is not committed (for example `prep/decisions.md`). The
   baseline gets the same path. Reason: the snapshot already takes untracked
   files, so no harness change is needed.
3. **Baseline prompt?** The owner's words plus "with your recommended answer
   and reason for each". One prompt serves both conditions; the baseline is
   that prompt with the leading `/mayo-flow-grill-prep` stripped. Reason: the
   literal prompt would score the baseline on a criterion it was never asked
   for (the branch-finish lesson).
4. **Model per condition (grill-prep suite)?** Skill on Opus (its frontmatter).
   Baseline with `--model opus`. Record cost so the Opus premium stays visible.
   Add a Sonnet baseline cell only if the Opus baseline shows no gap. Reason:
   isolate the procedure from the model.
5. **Isolation: check or observation?** Observation in the grill-prep suite
   (the forced slash command is a different trace shape). Check in the grill
   suite, using a new fact kind that matches tool input (a `Skill` call naming
   `mayo-flow-grill-prep`). Smoke runs showed this is viable.
6. **Ground truth per case?** A per-case `key` list of `{id, kind, text}` with
   kinds `trap` (must be named), `settled` (must be stated as fact, not asked)
   and `decoy` (looks risky but is fine; naming it as a risk is a false
   positive), plus a 3-criterion rubric. Reason: recall and precision are
   counts; a holistic 1-5 score with n=3 does not separate them.
7. **Cases in the grill-prep suite?** The three existing cases plus the new
   one. Feature texts are copied from `feature-start-e2e`. `exclude-filter` is
   the no-trap precision control. `persist-tags` tests whether research finds
   `duplicate_name`.
8. **Baseline for the grill suite?** None. The grill-prep suite answers whether
   the research beats a direct prompt. The grill suite answers whether the
   interview runs as specified (rounds, recommendations, isolated prep,
   faithful `grill.md`).

### Level 2

9. **How "yes to all" reaches the grill?** A resume loop in the runner: run
   `/mayo-flow-grill`, then while `grill.md` is missing and calls are below a
   cap of 4, run `claude -p --resume <session_id> "yes to all"`. The reply is
   fixed. Record rounds, cost and turns per call. Reason: the only option where
   "yes to all" answers a real round.
10. **Recall and precision judge?** A new command `run.py recall <suite>`
    writing `kind: "recall"` lines. Labels per item: `trap` named|missed,
    `settled` stated|asked|absent, `decoy` flagged|not_flagged. Lines carry a
    `key_hash`. Default model opus. It reuses `judge._call`,
    `judge._json_object` and `_work_lines`. Stored e2e data is not touched.
11. **`report` for grill-prep?** Per case and condition: trap recall
    (named/total), settled-stated rate, count of settled items asked as
    questions, decoys flagged, judge means, cost, tokens, n.
12. **Reading rule (set before any run)?** The skill "pays off" if it names at
    least one more trap than the baseline in at least 2 of 3 trials, on at
    least 2 of the 3 trap cases, and flags no more decoys. The baseline
    "matches" if trap recall is within one item on every case and the skill
    costs more. No judge-mean thresholds, because judge calibration is pending.
13. **Cases for the grill suite?** `waitlist` and the new case. `--model opus`,
    n=3, cap about $6 and timeout about 1800 s per trial. Reason: the small
    cases may skip the grill by design.
14. **The new case?** A new stdlib-only fixture in another domain, about twice
    the size of `big-app`. 5-6 traps placed away from the obvious entry point
    (for example soft-deleted rows, a legacy data format still read, an
    idempotency key, a permission check in a shared helper, money in integer
    cents, a cache to invalidate). 2-3 decoys. A feature text with real product
    ambiguity. No hidden tests (nothing is implemented in these suites). The
    feature text must not hint at traps; extend the leak-word test to it.
15. **Deterministic checks?**
    - grill-prep: `prep_written`, `no_commits`, `no_code_changed`,
      `result_success`. Process-only, expected to fail in the baseline:
      `prep_has_levels`.
    - grill: `grill_written`, `rounds` (observation), `each_question_recommends`,
      `prep_isolated` (check, see decision 5), `no_code_changed`, `no_commits`,
      `result_success`.
    - Process-only checks are marked, so they are not read as the comparison.

### Level 3

16. **Grill prompt form?** The feature-start form: grill this feature and write
    the result to `docs/10_features/<folder>/grill.md`. Reason: it is how the
    owner's flow calls the skill, and `grill.md` is a stable artefact for
    `questions` and the judge.

## Risks and notes for the spec

- Model confound and cost: compare `cost_usd`, not `tokens` (tokens mix models).
- Judge blindness: the skill's file has `## Settled facts` and `### Level N`,
  so the judge can infer the condition. Per-item labels reduce this. State it
  with the results.
- In the grill suite grill-prep writes to the session scratchpad by the skill's
  own rule. So the judge reads `grill.md` and the replies, not the prep file.
- Usage limit: Opus multi-turn runs hit the limit faster. Run one batch per
  condition per suite. Avoid overlapping batches (duplicate trial numbers).
- Unverified: whether `--max-budget-usd` counts the forked subagent's cost.
- Rubric wording: no criterion text may match `mayo-flow|\bskill|grill|/[a-z]`.
  Write criteria as outcomes.
- Trap key drift: reused feature texts are copied from `feature-start-e2e`. Add
  a test that asserts the texts stay equal, or freeze them.

## Open items

- `evals/cases/delegate/` is untracked and holds only `__pycache__`. It makes
  `AllSuitesTest` fail locally. It existed before this work. Not touched here.
- Local `main` diverges from `origin/main` (191 ahead, 231 behind). The branch
  was cut from local `main`. The owner should review this before merging.
- The judge calibration against the owner's own scores is still pending for
  every suite except `branch-finish`.
