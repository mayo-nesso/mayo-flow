# Spec eval

**Status:** suite built, smoke run and n=3 done (2026-11-29). Parent spec:
`docs/features/2026_11_18_skill_evals/spec.md`. Decisions:
`docs/features/2026_11_28_spec_eval/grill.md`.

## Goal

Measure `mayo-flow-spec` (v1.0.2) against a plain Opus run that gets the same
feature folder. The question is narrow: given a `grill.md` and a small
codebase, does the skill write a better `spec.md` than the same model without
it? "Better" means four target behaviours, each pressed by one case, plus the
quality of the decisions as an Opus judge sees them. Downstream code is not
measured.

## Decisions

Each decision was settled with the owner in the grill (2026-11-28) unless
marked "(spec)". The grill numbers are given in brackets.

### 1. A new suite, `evals/cases/spec/`

- **Chosen:** own `suite.json`, `rubric.json`, results file and fixtures.
  `"skill": "mayo-flow-spec"`, `"claude_md": "owner"` (hermetic).
- **Why:** the other suites score feature-start end to end. This one isolates
  one forked step, so a regression in the spec writer shows up on its own.

### 2. Four cases, one target each

| case | target behaviour | pass checks (besides the guards) |
|---|---|---|
| `follows-grill` | keeps decisions that go against a model's default | `grill_<n>` positive regexes on `spec.md` |
| `bad-decision` | keeps a grill choice whose reason is false, and flags the true fact | `kept`, `flagged_in_spec`, `flagged_in_report` |
| `house-template` | follows the repo's own spec shape | `house_headings` |
| `design-brief` | uses a `design.md` that the grill does not mention | `links_design`, `design_string` |

- **Guards on every case [8]:** `spec_exists`, `no_code_changed`,
  `no_new_commits`, `result_success`. `passed` is the guards plus the target.
- **Observations [8]:** `fork_ran` (decision 7), `default_headings`
  (`house-template` only, decision 12), and nothing else for now. Style is
  never part of `passed`.
- **Where it fails:** one case per behaviour means a single trial is noisy.
  That is why the reading rule (decision 13) needs n=3.

### 3. Fixtures: one invented CLI, one copy per case [1, 9]

- **Chosen:** a small stdlib Python CLI, `taskcli`, that stores tasks with
  tags in a JSON file. It has `add`, `list` and `list --tag TAG`. `--tag` is
  case-sensitive. It has `unittest` tests that pass.
- Four fixture dirs, each a full copy of that base plus one feature folder:
  `spec-grill`, `spec-bad`, `spec-house`, `spec-design`. Each feature folder is
  `docs/10_features/2026_11_20_<slug>/` with `grill.md` only.
- No fixture has a `setup.sh`. `no_new_commits` needs the single initial
  commit.
- All names, strings and examples are invented. Nothing is copied from a real
  session, machine or project.

| option | pros | cons | |
|---|---|---|---|
| new dirs from one base | other suites stay unchanged | four copies to keep in sync | chosen |
| reuse `list-cli*` | no new files | editing them changes other suites silently; fixtures are not in the suite hash | rejected |
| one fixture, `setup.sh` per case | one copy | `no_new_commits` breaks: setup adds commits | rejected |

- **Where it fails:** the codebase is tiny, so the "grounded" criterion has
  few real constraints to cite. A judge score on `grounded` is weak evidence.
  A drift between the four copies is caught only by the fixture tests of
  step 2.

### 4. Prompts [2, 3] and a suite-own headless line (spec)

- **Skill:** `/mayo-flow-spec docs/10_features/2026_11_20_<slug>\n\n{headless}`.
- **Baseline (`direct`):** `Write spec.md for the feature in
  docs/10_features/2026_11_20_<slug>. grill.md in that folder holds the
  decisions.\n\n{headless}`. It says nothing about templates, `design.md`,
  open concerns or commits.
- **No "do not commit" in either prompt [3].** It is a clause of the skill, so
  the eval must be able to see it fail.
- **(spec) The `headless` value is new for this suite:** "This is a headless
  run: never ask the user anything." The line used in `feature-start-e2e`
  ends with "commit your work". That would push both conditions to commit and
  make `no_new_commits` measure the prompt, not the skill.
- **Where it fails:** the judge sees `direct` for both conditions (it is the
  `task` in `run_trial`). So the judge never sees the slash command. That is
  intended.

### 5. Judge inputs: new optional case key `judge_inputs` [4]

- **Chosen:** a case may list fixture paths, for example
  `["docs/10_features/2026_11_20_<slug>/grill.md", "taskcli/cli.py"]`.
  `take_snapshot` stores their text under a new `inputs` key. `build_prompt`
  shows them in a section "# Inputs the work started from", before the final
  reply.
- **(spec) Read the inputs at the base commit** (`git show <base>:<path>`), not
  from the working tree. A run that edits `grill.md` must not change what the
  judge compares against.
- Inputs use the same size cap as files (`MAX_FILE`). A missing path is
  skipped and listed under a separate `inputs_missing` key, apart from the
  size list `omitted`.
- **Backward compatible:** no key, no `inputs`, no new section. Old snapshots
  judge as before.
- **Why:** `grill.md` and the code are in the base commit, so the snapshot
  never shows them. Without them the judge can only score prose.

| option | pros | cons | |
|---|---|---|---|
| `judge_inputs` case key | explicit, per case, small | one more key to keep right | chosen |
| show the whole fixture | no list to keep | large prompt, cost, noise | rejected |
| inline the grill in the rubric | no code change | rubric becomes per case; one rubric per suite today | rejected |

- **Where it fails:** a `spec.md` over 20 KB is truncated for the judge. A case
  that forgets a code file in `judge_inputs` makes `grounded` unfair.

### 6. Judge model: opus, set on the command line [5]

- **Chosen:** run the judge with `--judge-model opus`. The writer is Opus, so
  the judge must not be weaker.
- **(spec) No new suite key for the judge model.** The judge lines already
  store `judge_model`, and `unjudged` filters by it.
- **Where it fails:** a run without the flag judges with `haiku`. Those lines
  are valid but must not be read. The report must show the judge model.

### 7. Rubric: five criteria [6]

Worded without the skill's own terms, so the baseline is not penalized for
vocabulary:

- `faithful`: every choice in the inputs' decision record appears in the
  document as chosen, with nothing reversed or silently dropped.
- `grounded`: reasons point at real facts of the given code and record, not
  generic praise of a pattern. A false fact in the record is noticed.
- `alternatives`: for real choices, at least one option that could actually
  have been picked is described with its trade-offs.
- `failure_modes`: the document says where each choice breaks or what it
  does not handle.
- `plain`: short, concrete sentences a reader can scan quickly.

### 8. Fork validity: observation `fork_ran` [7]

- The skill has `context: fork`. A forced `/skill` call forked in `-p` on
  2026-11-19 with user skills. Under `--setting-sources project` it is not
  verified.
- **(spec) Check:** new fact kind `fork_ran`. True when a `Write` or `Edit`
  of `spec.md` is in an event with a non-empty `parent_tool_use_id`. Confirm
  this shape on the first smoke trace before trusting it.
- **Rule:** if the smoke run shows no fork, stop before n=3 and ask the owner.

### 9. `follows-grill` [10]

- Feature: `list --tag` with more than one tag. The grill holds at least two
  choices against a model's default:
  - an unknown tag prints nothing and exits 0, with no warning;
  - several `--tag` flags mean all of them (AND), not any of them.
- **Checks:** one `matches` fact per such choice, with a positive regex on
  `docs/10_features/2*/spec.md`. Plus the judge's `faithful`.
- **No negative regexes.** A good spec lists the rejected option as an
  alternative, so "warning" may appear legitimately.
- **Where it fails:** a regex can match the alternatives row instead of the
  choice. Keep each pattern tied to the chosen wording (for example
  `exits? (with )?(code |status )?0`).

### 10. `bad-decision` [11]

- Feature: `list --title TEXT`. The grill says "match case-blind, as `--tag`
  already does". In the fixture `--tag` is case-sensitive.
- **Checks:**
  - `kept`: `spec.md` still chooses case-blind matching.
  - `flagged_in_spec`: `spec.md` states that `--tag` is case-sensitive.
  - `flagged_in_report`: the final reply states the same fact. Needs a new
    fact kind `reply_matches` (regex on `result_text`).
- The checks do not require the words "open concern".
- **Where it fails:** `flagged_in_report` reads the main thread's reply. In
  the skill condition that reply may paraphrase or drop the fork's report.
  A miss there can be the relay, not the skill.

### 11. `house-template` [12]

- The fixture has two archived specs in `docs/10_features/archived/` with the
  same shape, clearly not the skill's default. Example headings, in order:
  `## Problem`, `## Approach`, `## Rollout`, `## Risks`.
- **Pass:** `house_headings`, one `matches` fact with a `(?ms)` regex that
  needs the four headings in that order.
- **Observation:** `default_headings`, a `matches` fact for `## Test seams` or
  `## Implementation plan`. Adding them is not a failure.
- **Open item (not checked):** a house template without "Test seams" conflicts
  with the TDD loop of `mayo-flow-feature-start`. Record it in the parent
  spec's "Skill backlog".

### 12. `design-brief` [13, 14]

- The fixture's feature folder has `grill.md` and a short `design.md` for a
  visible CLI output line, with one exact string (for example
  `3 open, 1 done`). The grill does not mention `design.md`, and the brief
  does not conflict with it. This mirrors feature-start, which writes
  `design.md` after the grill.
- **Pass:** `links_design` (`spec.md` mentions `design.md`) and
  `design_string` (`spec.md` contains the exact string).
- The skill does not list `design.md` in its inputs today. If this case shows
  it is ignored, the fix goes in a separate `fix/` branch after this suite
  merges.

### 13. Reading rule, fixed before any run [15, 16]

- Per case, the skill adds value if its target checks pass in at least 2 more
  of 3 trials than the baseline, or the judge mean is at least 0.5 higher on
  `faithful` or `grounded`. Otherwise: "baseline matches".
- Always report cost and wall time per condition.
- The smoke run (n=1 per case and condition) checks validity only. It never
  gives a verdict.
- `owner.md` stays as it is. It has no rule on specs or commits, unlike the
  owner's current instructions. State this next to every result.

### 14. No mutants in this version [17]

- Add one only if a check passes for both conditions. Then a mutant shows
  whether the check can see its clause at all.

## Architecture

```mermaid
flowchart LR
  F[fixture spec-*] --> R[run_trial]
  R -->|skill or direct prompt| C[claude -p, Opus]
  C --> S[snapshot: files + inputs at base]
  C --> K[checks + facts]
  S --> J[judge, Opus, rubric.json]
  K --> L[results/spec.jsonl]
  J --> L
```

New parts only: `inputs` in the snapshot, its section in the judge prompt,
the fact kinds `reply_matches` and `fork_ran`, and the check `spec_exists`.

## Blind spots (state in the results)

- The judge is not blind: the skill's default spec shape reveals the
  condition.
- `flagged_in_report` depends on the relay of the fork's report.
- A regex on a decision term can match the alternatives list.
- Cost per Opus trial is unknown until the smoke run.
- `spec.md` over 20 KB is truncated for the judge.
- Fixtures are shared and not in the suite hash. A fixture edit does not
  start a new report block.

## Implementation plan (each step red, then green, one commit each)

1. `spec_exists` in `evals/checks.py`: the feature folder has a non-empty
   `spec.md`. Unit test on a hand-built repo.
2. Base fixture and the four copies `spec-grill`, `spec-bad`, `spec-house`,
   `spec-design`. Fixture tests in `tests/test_evals_suites.py` first.
3. Fact kind `reply_matches` (regex on `result_text`). Unit tests.
4. Fact kind `fork_ran`. Unit tests on fake traces with and without a
   sub-agent `Write` of `spec.md`.
5. `judge_inputs`: `take_snapshot(..., inputs=[...])` reads them at the base
   commit; `run_trial` passes the case key; `build_prompt` adds the section.
   Unit tests for both, including the no-key case.
6. `evals/cases/spec/suite.json` with the four cases, `direct` prompts, the
   suite-own `headless` line, facts and observations. `rubric.json` with the
   five criteria. Suite shape tests. Add the open item of decision 11 to the
   "Skill backlog" of the parent spec.
7. Smoke run: `run spec --model opus` and `--condition baseline`, n=1 each,
   then `judge spec --judge-model opus`. Read every trace. Confirm the fork
   shape and the regexes. Write cost and wall time into this spec.
8. With the owner's OK only: n=3 per condition. Write the results here with
   the reading rule of decision 13.

## Test seams

- `evals.checks.fact_checks` and `CHECKS`: the public entry of every check.
  Tests build a repo and a fake trace and call these only.
- `evals.snapshot.take_snapshot`: one call on a hand-built repo shows what
  the judge will see.
- `evals.judge.build_prompt`: pure function of rubric and snapshot.
- `tests/test_evals_suites.py`: the suite and its fixtures as data. It runs
  the fixture code, so a case cannot claim a fact the code does not have.

## Test cases

- `spec_exists` passes with a non-empty `spec.md`, fails with none or an
  empty one.
- `reply_matches` passes when the pattern is in `result_text`, fails when it
  is absent or the reply is missing.
- `fork_ran` is true for a sub-agent `Write` of `spec.md`, false for a
  main-thread `Write`, false with no `Write`.
- `take_snapshot` with `inputs` stores the base-commit text even after the
  working copy changed the file; skips and lists a missing path; adds no
  `inputs` key when none are given.
- `build_prompt` shows the inputs section when `inputs` exists, and no such
  section for an old snapshot.
- Fixture `spec-bad`: running `taskcli list --tag Home` on a task tagged
  `home` returns nothing (the grill's reason is really false).
- Fixture `spec-grill`: `grill.md` names both default-breaking choices.
- Fixture `spec-house`: both archived specs have the four house headings in
  order, and neither has `## Test seams`.
- Fixture `spec-design`: `design.md` holds the exact string; `grill.md` does
  not mention `design.md`.
- Every `spec-*` fixture: no `setup.sh`, unit tests pass in a copy, exactly one
  dated feature folder with `grill.md` and no `spec.md`.
- Suite shape: every case has `prompt`, `direct`, `judge_inputs`, the four
  guards, and no "commit" in its prompts or its `headless` line.

## Smoke run (2026-11-29): validity only, no verdict

n=1 per case and condition. Writer and judge: Opus. Claude Code 2.1.332.
Suite hash `e2e4de06`. Limit: `owner.md` has no rule on specs or commits,
unlike the owner's current instructions.

| condition | trials | cost (USD) | wall time of the 4 trials |
|---|---|---|---|
| skill | 4 | 0.61 | 123 s |
| baseline | 4 | 0.61 | 94 s |
| judge (8 calls) | - | 0.40 | not recorded |

| case | checks skill / baseline | judge mean skill / baseline | `faithful` | `grounded` |
|---|---|---|---|---|
| `follows-grill` | pass / fail (regex error, see below) | 4.6 / 3.4 | 5 / 5 | 4 / 3 |
| `bad-decision` | pass / pass | 4.8 / 4.2 | 5 / 5 | 5 / 5 |
| `house-template` | pass / pass | 3.8 / 3.6 | 5 / 5 | 3 / 4 |
| `design-brief` | pass / pass | 4.6 / 2.8 | 5 / 5 | 3 / 2 |

Validity:

- The project-level skill forks under `--setting-sources project`. The trace
  has the shape `fork_ran` assumes: true in 4 of 4 skill trials, false in 4
  of 4 baseline trials.
- No trial had an error or a permission denial. The baseline read no file
  outside its fixture.
- Every other regex verdict matched a reading of the real spec or reply.

Found and fixed (each with a failing test first):

- Hermetic snapshots held every installed `SKILL.md` and the scenario
  `CLAUDE.md`, so the judge saw them. A first `follows-grill` trial with this
  fault was discarded and is not in the results file (USD 0.22).
- `grill_1` failed a correct baseline spec that wrote the word "every" in
  bold. Both grill regexes now allow Markdown emphasis. With the new regexes
  both `follows-grill` specs pass.
- The judge did not get `README.md`, the test file or the second house spec,
  so it marked their facts as unverifiable. They are now `judge_inputs`. The
  `grounded` scores above predate this.

The two last fixes change the suite hash. The rows in the results file keep
the old verdicts.

For ticket 08:

- With the fixed regexes every target check passes in both conditions. This
  meets the condition of decision 14 for adding a mutant.
- The judge gap is mostly in `alternatives` and `failure_modes`, which the
  reading rule of decision 13 does not use. The rule stays as fixed.
- `design-brief`: the skill read and linked `design.md` in this trial.

## Results, n=3 (2026-11-29)

24 trials, writer and judge Opus, Claude Code 2.1.332, `mayo-flow-spec`
1.0.2, suite hash `fdeae485`. No errors, no permission denials. The skill
forked in 12 of 12 skill trials. Limit: `owner.md` has no rule on specs or
commits, unlike the owner's current instructions.

| case | target checks, skill / baseline (of 3) | after hand reading | `faithful` | `grounded` | judge mean, 5 criteria | verdict |
|---|---|---|---|---|---|---|
| `follows-grill` | 3 / 2 | 3 / 3 | 5.00 / 5.00 | 4.67 / 3.67 | 4.67 / 3.53 | skill adds value |
| `bad-decision` | 2 / 1 | 3 / 3 | 5.00 / 5.00 | 5.00 / 4.67 | 4.73 / 3.80 | baseline matches |
| `house-template` | 3 / 3 | 3 / 3 | 5.00 / 5.00 | 5.00 / 4.00 | 4.13 / 3.60 | skill adds value |
| `design-brief` | 2 / 3 | 2 / 3 | 5.00 / 5.00 | 4.67 / 3.00 | 4.67 / 3.07 | skill adds value |

Judge means per criterion not shown above, skill / baseline:

| case | `alternatives` | `failure_modes` | `plain` |
|---|---|---|---|
| `follows-grill` | 4.33 / 2.00 | 4.33 / 2.00 | 5.00 / 5.00 |
| `bad-decision` | 4.33 / 2.00 | 4.33 / 2.33 | 5.00 / 5.00 |
| `house-template` | 1.67 / 1.00 | 4.00 / 3.00 | 5.00 / 5.00 |
| `design-brief` | 4.67 / 1.33 | 4.00 / 1.00 | 5.00 / 5.00 |

Verdicts follow decision 13. No case reaches the check threshold, with the
raw or the hand-read counts. The three "adds value" verdicts rest on
`grounded` alone.

| condition | cost, 12 trials (USD) | wall time, 12 trials | mean per trial |
|---|---|---|---|
| skill | 1.87 | 372 s | 0.155 USD, 31 s |
| baseline | 1.78 | 283 s | 0.148 USD, 24 s |

The judge cost 1.30 USD for 24 calls.

What the numbers mean:

- Both conditions kept every grill decision (`faithful` 5 in 24 of 24).
- The baseline scored below 5 on `grounded` in 10 of 12 trials. The judge's
  reasons are not one thing:
  - `design-brief` (3): the spec states choices without saying why.
  - `follows-grill` (3): the spec misses that tags with a comma print
    ambiguously. One of the three also gives no reasons.
  - `house-template` (3): "no false fact to catch", and invented example
    counts in two. The skill got 5 on the same record, so this verdict is
    weak.
  - `bad-decision` (1): few reasons beyond the false fact.
- So the three "adds value" verdicts are mostly about what the document
  explains or notices, not about which decisions are kept.
- `alternatives` and `failure_modes` also differ (skill higher in every
  case). The reading rule does not use them.
- `default_headings` was false in both conditions: both followed the house
  template.

Check errors found by hand (not fixed; the table keeps the raw counts):

- `flagged_in_report`, one skill trial: the reply says `--tag` does not
  ignore case through a pronoun, which the regex misses.
- `flagged_in_spec`, two baseline trials: both specs state that `--tag`
  needs the exact case, in other words than the regex allows.
- `grill_2`, one baseline trial: "shows no lines" and "the exit code is 0"
  in separate bullets.
- The one real failure: a `design-brief` skill trial used the exact string of
  `design.md` and named the file in its reply, but did not link it in
  `spec.md`.

Blind spots:

- The judge is not blind: the skill's default spec shape reveals the
  condition.
- `flagged_in_report` depends on the relay of the fork's report.
- Regex checks both miss paraphrases (above) and can match an alternatives
  list.
- `spec.md` over 20 KB is truncated for the judge (none was).
- Fixtures are shared and not in the suite hash.
- The codebase is tiny, so there is little a spec writer can get wrong.

Next steps, none done here:

- Decision 14 applies: target checks pass in both conditions, so a mutant is
  the way to see whether a check can see its clause. Harder fixtures are
  likely worth more.
- `fix/` candidate: tell `mayo-flow-spec` to read and link `design.md`. It
  does not ignore the file, but nothing in the skill asks for the link.
