# mayo-flow

Personal Claude Code workflow: skills plus the global `CLAUDE.md` that
references them. Spec-first, branch-per-feature, TDD, Conventional Commits.

## Layout

- `mayo-flow-*/SKILL.md` — one folder per skill.
- `mayo-interactive-understanding-html/` — standalone teaching-page skill (`SKILL.md` + `render.py`), not part of the dev flow.
- `mayo-interactive-diagramer/` — builds the 3-tab diagram block (files, sequence, UML) for the teaching page (`SKILL.md` + `diagramer.py`).
- `explain-diff-html/` — investigates a diff, branch or PR and hands the narrative to the teaching-page skill.
- `CLAUDE.md` — the global instructions (`~/.claude/CLAUDE.md`).

`~/.claude/skills/mayo-flow-*`, `~/.claude/skills/mayo-interactive-understanding-html` and `~/.claude/CLAUDE.md` are symlinks into
this repo, so Claude Code reads what is versioned here.

## Before you use it

These skills tell an agent to run shell commands, create and merge branches,
and move or delete files in your project. Read a skill before you install it.

The eval runner (`evals/`) starts real `claude` runs that cost money. They may
use `Bash` without limits and inherit your environment variables, and the
harness then runs code the model wrote. There is no sandbox: run it only on a
machine and account where that is acceptable.

## Install

Clone the repo, then link the skills (from the repo root):

```
mkdir -p ~/.claude/skills
for d in mayo-flow-* mayo-interactive-* explain-diff-html; do ln -s "$PWD/$d" ~/.claude/skills/"$d"; done
```

The skills work on their own: call any of them by hand with
`/mayo-flow-<name>`. What decides *when* Claude uses them is `CLAUDE.md`
(section 9 says to start `feature-start` for a feature, `branch-finish` when
done). Pick one:

- **Full flow.** Use `CLAUDE.md` as your global instructions. With no existing
  `~/.claude/CLAUDE.md`: `ln -s "$PWD/CLAUDE.md" ~/.claude/CLAUDE.md`. With one,
  do not overwrite it: merge the sections you want. Claude then follows the
  process on its own (branch first, spec first, TDD, Conventional Commits).
- **Optional.** Skip `CLAUDE.md`. Nothing starts by itself; run the skills you
  want by hand. Your own rules stay untouched.

`mayo-flow-design` needs the `impeccable` plugin when the work touches UI.
`grill-prep` and `spec` run as Opus forks; `tickets` runs as a Sonnet fork.
The Opus forks cost more than a Sonnet main model.

## Flow

```mermaid
flowchart TD
    init[project-init] --> gi[gitignore]
    init --> disc[initial-discovery]
    FS[feature-start] --> grill
    grill --> prep[grill-prep<br/>Opus fork]
    FS --> spec[spec<br/>Opus fork]
    FS --> tickets[tickets<br/>Sonnet fork]
    FX[fix-start]
    FS --> tests[run-tests]
    FX --> tests
    tests --> BF[branch-finish]
    BF --> audit[audit]
    store[store-preflight]
```

- **Start:** `project-init` once per project, `initial-discovery` before a phase.
- **Feature:** `feature-start` → `grill` (with `grill-prep`) → `spec` → `tickets` → TDD loop.
- **Fix:** `fix-start` → TDD loop.
- **Finish:** `run-tests` gates `branch-finish`, which also checks the diff against the spec, runs the app once, records a one-line retro candidate in its report without asking, and can propose `audit`.
- **UI:** `design` is the single entry point for Impeccable commands; `project-init`, `feature-start`, `tickets`, `branch-finish` and `audit` call it when the work touches UI.
- **Release:** `store-preflight` before uploading an .ipa/.aab.
- **Context:** `handoff` leaves a handoff before `/clear` and resumes from it.
- **Depth:** `reprompt` rewrites the task you are on into a deeper version (raw material, real methods, an independent check). It does not add scope.

## Tests

From the repo root; the suite is these two commands:

```
python3 -m unittest discover -s tests                  # SKILL.md checks and eval harness tests
python3 -m unittest discover -s mayo-flow-run-tests    # run-tests detector
```

## Evals

Outcome evals for skills live in `evals/` (design: `docs/features/2026_11_18_skill_evals/spec.md`).

```
python3 -m evals.run run feature-start --trials 1 --max-budget-usd 5 --timeout 1200
python3 -m evals.run report feature-start
python3 -m evals.run run gitignore --baseline --judge        # same task without the skill, judged
python3 -m evals.run judge gitignore --judge-model haiku     # judge stored snapshots not yet judged
python3 -m evals.run run handoff-resume --condition casual   # two-phase: skill | casual | floor
python3 -m evals.run run feature-start-e2e --trials 3 --max-budget-usd 6 --timeout 2400            # full flow, then code
python3 -m evals.run run feature-start-e2e --baseline --trials 3 --max-budget-usd 6 --timeout 2400 # direct request
python3 -m evals.run run feature-start-e2e --trials 3 --max-budget-usd 8 --timeout 3600            # medium case: the budget and timeout are per claude call, so per phase
python3 -m evals.run decisions feature-start-e2e             # label open decisions explicit | silent (opus)
python3 -m evals.run run grill-prep --model opus --trials 3                                        # research: skill, then --baseline
python3 -m evals.run run grill-prep --model opus --trials 3 --baseline
python3 -m evals.run run grill --model opus --trials 3 --max-budget-usd 6 --timeout 1800           # interview with a resume loop
python3 -m evals.run recall grill-prep                       # label key items trap | settled | decoy (opus)
```

Suites: `feature-start`, `run-tests`, `gitignore`, `handoff` (WRITE mode only), `handoff-resume` (two phases: write, then resume in a fresh session), `project-init`, `fix-start`, `branch-finish`, `tickets`, `spec`, `delegate`, `feature-start-e2e`, `grill-prep`, `grill`, `grill-prep-agent` (see below) and `spec-long` (the spec task after a 50k or 150k token session, to compare a fork with a fresh agent: `--mutant agent` against the unchanged skill, which is a fork; the cost of the skill is the cost of call 2 minus the cost of call 1).

- Each trial runs headless `claude -p` in a throwaway git copy of the suite's fixture and checks the artifacts it leaves.
- A suite is `evals/cases/<suite>/suite.json`; its `skill` field names the skill directory under test (e.g. `mayo-flow-feature-start`). Optional `checks` (names from `evals/checks.py`; default: the feature-start set) and `fixture` can be set on the suite or overridden per case. A fixture may ship a `setup.sh` (not copied; run in the copy after the initial commit) to pre-build branches, as `unittest-feature-done` does for `branch-finish`. A case with `"fixture_setup": false` skips that `setup.sh` (default `true`), so a case can reuse a fixture's plain `main` without the branches another suite builds on it. A suite may list `allow_writes` (paths relative to the fixture, e.g. `.claude/handoff.md`): protected paths that `-p` would otherwise deny to Write/Edit; a PermissionRequest hook approves exactly those, and every other denial is still recorded. Every `claude -p` call (trials and judge) runs with `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, so nothing carries over between phases, trials or conditions through `~/.claude/projects/*/memory/`.
- Results are appended to `evals/results/<suite>.jsonl` and committed. Raw traces go to `evals/traces/` and are gitignored. When a call hits the account's usage limit (429 `usage_limit_reached`), `run`, `judge` and `decisions` write no row for it, print the reset time and exit non-zero; rows already written stay, so rerun after the reset.
- Real runs call the model and cost tokens (the budget cap, `--max-budget-usd`, defaults to 5 USD and is per trial).
- Quota: on a Pro plan these runs eat the usage limit (Opus sub-skills are most of a run's cost). Use `--trials 1` by default and `--trials 2` only to compare two versions of a skill; if the two trials disagree, rerun just that case with more. The cheap skills (`run-tests`, `gitignore`, `handoff`) have suites; leave Opus-heavy ones (`feature-start`, `tickets`, `audit`, `initial-discovery`) for later, one trial each.
- Only `--skill-ref working-tree` works for now; comparing versions means checking out the old version (see "Later" in the spec).
- Every trial saves a snapshot beside its trace (`<trace>.snapshot.json`: text files new or changed vs the fixture's base commit, size-capped, plus branch, commits, task prompt and final reply), so it can be judged later without re-running the skill. Like traces, snapshots are local (gitignored); trials recorded before snapshots existed cannot be judged.
- `--baseline` runs the same case without the skill: the leading `/<skill>` is stripped from the prompt, `--disable-slash-commands` is passed, and `evals/block_skills_hook.py` (a PreToolUse hook) denies any read of `.claude/skills`. Rows carry `"isolation": "skills-blocked"`; `report` leaves out plain-condition rows without it. Records carry `condition` (`skill` | `baseline`; absent on old lines = skill). Process checks legitimately fail in baseline; the comparison is the judge score.
- `--judge` (on `run`) and `judge <suite>` score snapshots with an LLM judge against `evals/cases/<suite>/rubric.json` (3-4 outcome-based, skill-agnostic criteria, 1-5 each with a one-line reason). The judge is `claude -p` with no tools and `--safe-mode`, sees only the task prompt and the snapshot (never the condition), and defaults to `--judge-model haiku`. Each judgement is a separate JSONL line `{"kind": "judge", "trace_path": <the trial's>, "judge", "judge_model", "rubric_hash", ...}`; `judge <suite>` skips trials already judged under the current rubric.
- `report` adds, per case, the mean judge score for skill vs baseline with n, and prints "not enough trials" until each condition has n >= 2.
- `python3 -m evals.run [--evals-dir DIR] recheck <suite>` recomputes only the `TRACE_CHECKS` (checks that need just the trace) from the local traces, rewrites rows whose outcome changed in place with a `rechecked` date, and makes no model call.
- The `remote` case of `branch-finish` uses a local bare origin built by the fixture, whose update hook is `evals/remote_update_hook.sh` (refuses and logs deletions and non-fast-forward pushes).
- Every trial records `tokens` (input, output, cache read, cache write, total; summed over every model the run used; null on old lines). `report` shows, per case and condition, mean tokens, cost and turns, with skill's delta (absolute and %) against baseline (or casual), under the same "not enough trials" rule.
- Two-phase cases (`handoff-resume`): a case with `prepare` runs phase 1 (`prepare`: the earlier session, which plants facts and asks to get ready for `/clear`) and then phase 2 (`prompt`: a new `claude -p` with no history, told to pick up) in the same throwaway copy. `--condition skill` sends both prompts as written; `casual` sends both without the leading `/<skill>` and with `--disable-slash-commands`; `floor` skips phase 1, so phase 2 starts cold. `--baseline` is refused on two-phase cases without a `direct` prompt, and `casual`/`floor` on one-phase ones. The record keeps `phase1` and `phase2` (trace, cost, turns, time, tokens, error; `phase1` is null for floor) and sums both into the top-level numbers; if phase 1 fails, phase 2 is not run. The judge sees both prompts without the skill. The report adds a phase 2 (resume) cost table and each check's passed/trials per condition, and compares skill with casual (floor is the lower bound).
- Fact checks: a case may list `facts`, `{"id", "kind", ...}` checked against the trial's starting commit: `unchanged` (`paths` are as they were), `matches` (some file of `glob` contains regex `pattern`), `kept_history` (the starting commit is still in HEAD's history) and `no_question` (the final reply does not end on a question). Each lands in `checks` under its id.
- Quota for baseline and judge: both are opt-in. A baseline trial costs about as much as a skill trial; the judge adds one cheap call per trial. To see whether a skill helps, run `--trials 2` with and without `--baseline` on one cheap suite first. Calibrate the judge against your own scores on 2-3 real outputs before trusting it.
- `feature-start-e2e` asks whether the `mayo-flow-feature-start` chain pays off against a direct request, end to end. Three cases: `exclude-filter` (plain, on `list-cli`), `persist-tags` (trap, on `list-cli-trap`: two entries share a name and `data.json` has a version header, neither mentioned in the feature text) and `waitlist` (medium, on `big-app` without its `setup.sh`: four traps in the code and conventions, none in the feature text, sized so the skill runs the grill). The case stores `feature` and `headless` once; `prepare`, `prompt` and `direct` are templates over `{feature}` and `{headless}` (plain replace, expanded by `run.py`). `skill` runs phase 1 (`/mayo-flow-feature-start`, stop after the spec) and phase 2 (a fresh session implements from the spec, skills on, no merge). `--baseline` skips phase 1 and sends the expanded `direct` (the feature text plus the headless line, nothing about process) with slash commands off and skills blocked; on a two-phase case it is only allowed when the case has `direct`. The owner's `~/.claude/CLAUDE.md` stays loaded in both. The judge's task prompt is the expanded `direct` in both conditions.
- Scoring: fact kind `hidden_tests` (`dir` relative to the suite folder, `hidden/<case>/test_*.py`, stdlib `unittest`, driving the CLI through `subprocess`) discovers the test ids, runs them in one subprocess (`evals/hidden_runner.py`, 300 s timeout) and records one check `hidden:<Class>.<method>` each; a test missing from the output counts as failed. `unittest_green` runs the fixture's own suite. `passed` is: result success, visible suite green, every hidden test passes. Each row carries `hidden_hash`, since `suite_hash` covers only `suite.json`. `tests/test_evals_suites.py` checks each case: hidden tests fail on the bare fixture, pass with `hidden/<case>/reference.patch`, and (trap case) `naive.patch` passes the visible tests but fails a hidden one per trap.
- `observe` lists fact entries like `facts`, but their results go to the row's `observed` (never into `checks` or `passed`): `grill_written`, `baseline_wrote_spec`, `spec_written` (`matches`, glob `docs/10_features/[0-9]*/spec.md`, a dated feature folder; archived specs do not match), `tickets_written` (`matches`, glob `docs/10_features/*/tickets/*.md`), `branch_is_feature`, `work_committed`, `questions` (grill items for skill; reply lines ending in `?` plus `AskUserQuestion` uses for baseline), `skill_calls` (`Skill` tool uses; a baseline row above 0 is invalid), `subagents_used` (count of `Agent`/`Task`/`Skill` uses in phase 1 only; 0 means the grill and spec were written inline) and `hidden_seen` (the trace mentions the hidden folder; a row with true is invalid). Observations see both phases. Neither invalid-row rule is enforced by code: check them in the report.
- `decisions` per case lists `{id, text, tests}` (dictated by the code: right when all named hidden tests pass) and `{id, text, open: true}`. `run.py decisions <suite>` (default `--judge-model opus`) asks the judge, per open decision of each stored snapshot, whether the work states its choice (`explicit`) or just picks one (`silent`); it appends `kind: "decisions"` lines and skips trials already labelled under the current decisions. The judge is not blind (`grill.md`/`spec.md` betray the skill condition), and a choice stated only in a commit body is missed.
- `report` for this suite adds an end-to-end table per case and condition (hidden tests passed/run over tests, not trials; mean cost, tokens, wall time, phase 1's share of cost and time, questions, denials, boolean observation counts) and a decisions table (dictated: trials where its tests passed; open: trials labelled explicit). Cost is the comparable number: `tokens` mixes Sonnet with the Opus sub-skills. Trial numbers are global per suite hash, case and condition, so a second `run` continues after the highest stored trial.
- Quota: one skill trial costs about $2-4 and a baseline trial $0.3-0.8; `--max-budget-usd` applies per `claude` call, so per phase. Use `--max-budget-usd 6 --timeout 2400`; the defaults (5 USD, 900 s) cut a phase 2 short. n=3 per case and condition is about $20-30.
- `grill-prep` asks whether the isolated research of `mayo-flow-grill-prep` finds the code-level traps of a feature better than a direct prompt, and whether it states what the code already settles instead of asking about it. Four cases: `exclude-filter` (on `list-cli`, no trap: the precision control), `persist-tags` (on `list-cli-trap`), `waitlist` (on `big-app` without its `setup.sh`) and `ticket-transfer` (on `box-office`). The `feature` texts of the first three equal those of `feature-start-e2e`. The prompt asks for the open decisions with a recommended answer and a reason each, written to `decisions.md` at the root of the working copy. `--baseline` sends the same prompt without the leading `/mayo-flow-grill-prep`. Nothing is built, so there are no hidden tests. Checks: `no_new_commits`, `result_success`, and facts `prep_written` and `no_code_changed`. The last one is fact kind `changes_within`: every changed or untracked path must equal an entry of its `allow` list, or start with an entry that ends in `/`. Observations: `prep_has_levels`, `forked` (fact kind `forked_skill`: the trace holds a fork of the named skill that did work, as child events of its `Skill` tool use or as events under `forked-command-<skill>`) and `skill_calls`. Run it with `--model opus` in both conditions, so only the procedure differs, and with `--trials 3`. Compare `cost_usd`, not `tokens`: tokens add up the parent and the fork.
- `grill` asks whether the `mayo-flow-grill` interview runs as written when a scripted user answers "yes to all": rounds, a recommendation per question, an isolated prep and a faithful `grill.md`. Two cases, `waitlist` (on `big-app`) and `ticket-transfer` (on `box-office`), skill condition only. The prompt is `/mayo-flow-grill <feature>` plus the path `docs/10_features/<date>_<slug>/grill.md`. Checks: `no_code_changed`, `no_new_commits`, `result_success`, and facts `grill_written` and `prep_isolated` (`forked_skill` of `mayo-flow-grill-prep`). Observations: `rounds` (the number of replies that hold at least one `Q<n>` item) and `each_question_recommends` (at least one `Q<n>` item exists and the block of every item says "recommend"). The last one is lexical, so it is an observation and not part of `passed`: a valid reply can give a proposed answer and a reason without the word "recommended". Recommended flags: `--model opus --trials 3 --max-budget-usd 6 --timeout 1800`. Here the budget and the timeout are per trial and cover all calls of the trial. Run one batch per suite and condition at a time: trial numbers would repeat in two parallel batches.
- When you change `mayo-flow-grill-prep` or step 1 of `mayo-flow-grill`, run these three and compare with the stored rows (reference numbers: skill-evals spec, section "Folding grill-prep into grill"). (1) The traps of the prep alone: `python3 -m evals.run run grill-prep --model opus --trials 3`, then `recall grill-prep --judge-model opus`. (2) The final result of the whole flow: `python3 -m evals.run run grill --model opus --trials 2 --max-budget-usd 6 --timeout 1800`, then `python3 -m evals.run judge grill --judge-model opus`. Do not use `--judge` here: its default judge is Haiku, and the stored rows were graded by Opus, so the means do not compare. (3) Only for a design where an agent, not the skill, does the prep: suite `grill-prep-agent`. It has the same cases and the same key as `grill-prep`, a prompt that asks for step 1 of `grill` only, and the observation `prep_agent` (fact kind `agent_ran`: an `Agent` call of the named model that did work). It needs a `grill` that launches that agent, so it does nothing useful against the current `grill`. About 8 USD for 3 trials of the 4 cases with the labels. The hidden tests of a built feature (`feature-start-e2e`) are the definitive check, at about 20 to 30 USD.
- Case key `resume` (the `grill` suite): `{"reply", "until", "max_calls"}`. The first call runs the prompt as usual. While fewer than `max_calls` calls were made, and no file in the working copy matches the glob `until` or the last reply holds a `Q<n>` item (the model may write a draft before the user answers), the runner runs `claude -p --resume <session_id> "<reply>"` with the same flags. The session id comes from the `init` event of the previous call. The loop also stops after a failed call, or when the budget or the time of the trial is used up. Each call gets the time left, and the budget minus the latest cumulative cost. Each call writes its own trace `<case>-<stamp>-<trial>.callN.jsonl`, and the last one is the row's `trace_path`. The row has `calls`: one entry per call with `trace_path`, `cost_usd`, `num_turns`, `duration_ms`, `tokens` and `error`. The `cost_usd` of a call is the raw value that claude reports. It is cumulative over the session. The top-level turns, time and tokens are sums over the calls. The top-level cost is the cost of the last call that has one (the cumulative value). Facts and observations see the events of every call. The snapshot's final reply holds every reply in order, each under a `--- reply N ---` line. `--condition baseline` (and `--baseline`) is refused on a case with `resume`, because a direct prompt has no interview to compare. `--max-budget-usd` does not count the cost of a forked subagent: a `grill-prep` trial with a cap of 0.08 USD ran to 0.25 USD and finished, while the same prompt without the fork stopped at 0.11 USD (checked 2026-12-02, one trial each). The reported `cost_usd` does include the fork, so read the cost from the row, not from the cap.
- Fixture `box-office` (stdlib only, Python 3.11+; ticket sales for events: customers, tickets, orders, refunds, check-in) is about twice the size of `big-app` and has its own green tests, `docs/structure.md` and `docs/10_features/archived/.gitkeep`. It serves the `ticket-transfer` case, whose feature text leaves product questions open. The case key lists six traps placed away from the obvious entry point, plus decoys and settled facts.
- `recall <suite>` (default `--judge-model opus`) labels each item of the case's `key` for every stored trial that has no error-free label line for the current key. A case's `key` is a list of `{"id", "kind", "text"}`. Labels per kind: `trap` is `named` or `missed`; `settled` is `stated`, `asked` or `absent`; `decoy` is `flagged` or `not_flagged`. It appends one line per trial, `{"kind": "recall", "trace_path", "labels", "judge_model", "key_hash", "cost_usd", "error"}`. `key_hash` covers the id, kind and text of every item, so labels of a changed key are not reused. A trial with no snapshot is skipped, and a usage-limit stop works as for `judge`. The judge is not blind: it can guess the condition from the headings of the skill's file. `report <suite>` then adds a recall table per case and condition: traps named over total (summed over trials, plus the named count of each trial), settled items stated over total, settled items asked, decoys flagged, mean cost and tokens, and n. Only labels of the current key count.

## History

Changes are Conventional Commits, scoped by skill (e.g.
`feat(grill): ...`). Milestones are tagged. To see how one skill evolved:

```
git log -p -- mayo-flow-grill/
```

## Not included

`archify*` and `synced/` live in
`~/.claude/skills/` but are managed elsewhere.

## License

MIT, see `LICENSE`. Adapted material is listed in `THIRD_PARTY_NOTICES.md`.

This is an unofficial personal project. It is not affiliated with or endorsed
by Anthropic, Apple, Google or Unity. Their names belong to their owners.
