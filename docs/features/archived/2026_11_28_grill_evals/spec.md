# Grill evals

**Status:** done. **Completed:** 2026-11-30. Parent spec:
`docs/features/2026_11_18_skill_evals/spec.md` (section "Grill evals
results").

## Goal

Add two suites to the `evals/` harness. `grill-prep` measures
`mayo-flow-grill-prep`: does its isolated Opus research find the code-level
traps of a feature better than a direct prompt, without asking about facts the
code already settles? `grill` measures `mayo-flow-grill`: does the interview
run as specified (rounds, a recommendation per question, isolated prep, a
faithful `grill.md`) when a scripted user answers "yes to all"?

The gap these suites close: in the headless `feature-start-e2e` runs the
grill ran inline, so the isolated chain was never measured
(`subagents_used` 0). Smoke runs on 2026-11-28 showed that the chain does fork
headless (see `grill.md`, "Smoke findings").

Source: the Skill backlog and the "Feature-start overhead results" of
`docs/features/2026_11_18_skill_evals/spec.md`. Every decision below comes from
`grill.md` in this folder. Implementation-level choices the grill left open
are marked "(spec)".

Out of scope: changing either skill, an LLM user simulator, a pushback test,
and a baseline for the `grill` suite (decision 8).

## Decisions

### 1. Two new suites: `evals/cases/grill-prep/` and `evals/cases/grill/`

- **Chosen:** one suite per skill, each with its own `suite.json`,
  `rubric.json` and results file. `grill-prep` has a skill and a baseline
  condition. `grill` has the skill condition only.
- **Why:** the two suites answer different questions (grill `decision 8`).
  Separate suites keep their `suite_hash` and results apart, as for every
  other skill.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Two suites | one question each; old results untouched | two rubrics to maintain | chosen |
  | Extra cases in `feature-start-e2e` | reuses hidden tests | changes its `suite_hash`; nothing gets implemented here, so hidden tests do not apply | rejected |

- **Where it fails:** nothing is shared with existing suites, so no blast
  radius on stored results.

### 2. Smoke runs came first (grill decision 1)

- **Chosen:** done before this spec; the findings in `grill.md` are measured
  facts. They fix three design inputs: the forced slash command forks on
  Opus, the grill's `Skill` call to grill-prep is visible in the trace, and
  `--resume` keeps the session.
- **Why:** the only earlier evidence (`subagents_used` 0) suggested headless
  runs might not fork.

### 3. Grill-prep writes to `decisions.md` at the fixture root (grill decision 2)

- **Chosen:** the prompt asks for the output at `decisions.md` in the working
  copy. It stays untracked. Both conditions get the same path. (spec) The
  grill named `prep/decisions.md` as an example; a root file is chosen
  because a path with a slash matches the skill-word regex `/[a-z]` that
  guards the baseline prompt (decision 15), so it would need an exemption.
- **Why:** `snapshot.take_snapshot` already keeps untracked files, so the
  judge sees the file with no harness change.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Root `decisions.md` | no harness change; no regex exemption | not the skill's own rule ("a scratchpad path, outside the repo") | chosen |
  | `prep/decisions.md` | the grill's example | needs a route-style exemption in the skill-word test | rejected |
  | Session scratchpad (the skill's rule) | real use | outside the snapshot; harness would need to find it | rejected |

- **Where it fails:** the skill text says the path is "outside the repo". The
  forked run may write to a scratchpad instead and ignore the given path. The
  check `prep_written` fails then, and the row shows it. **Open concern:** if
  this happens in the smoke trial, the prompt must say plainly that the path
  is inside the repo on purpose.

### 4. One prompt serves both conditions (grill decision 3)

- **Chosen:** the case stores `feature` and `headless` once, like
  `feature-start-e2e`. The `prompt` template is
  `/mayo-flow-grill-prep {feature}\n\nList every open decision this feature
  needs before it is built, with your recommended answer and reason for each.
  Write them to decisions.md. {headless}`. `headless` says: never ask the
  user anything, do not write code, do not commit. The baseline is the same
  prompt with the leading `/mayo-flow-grill-prep` stripped (`strip_skill`,
  existing path for one-phase cases).
- **Why:** the baseline must be asked for what the judge scores. The
  branch-finish lesson: a literal prompt scored the baseline on a criterion it
  was never asked for.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Owner's words + "recommended answer and reason for each" | fair to the baseline; one source | baseline gets a hint the bare skill call does not need | chosen |
  | Bare feature text as baseline | closest to a lazy prompt | baseline never asked for decisions; fake gap | rejected |
  | A separate `direct` prompt | free wording | two texts drift | rejected |

- **Where it fails:** `expand_prompts` expands only `prepare`, `prompt` and
  `direct`, by plain replace. That covers this case shape.

### 5. Model per condition in the grill-prep suite (grill decision 4)

- **Chosen:** both conditions run with `--model opus`. In the skill condition
  the fork runs on Opus because of the skill's frontmatter; the parent is
  then also Opus, so only the procedure differs. Cost is recorded per row. A
  Sonnet baseline cell is added only if the Opus baseline shows no gap.
- **Why:** isolate the procedure from the model. Without this, a skill win
  could be an Opus win.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Opus in both | procedure isolated | baseline costs more than the owner's usual Sonnet run | chosen |
  | Default model in both | the owner's real setup | skill fork on Opus vs baseline on Sonnet: model confound | later cell |

- **Where it fails:** compare `cost_usd`, never `tokens`: tokens add up the
  parent and the fork, and the two conditions have different call shapes.

### 6. Isolation: observation in grill-prep, check in grill (grill decision 5)

- **Chosen:** a new fact kind `forked_skill` with field `skill`. It is true
  when the trace holds a fork of that skill, in either shape the smoke runs
  showed:
  - a `Skill` tool use whose `input.skill` equals the name, and at least one
    event whose `parent_tool_use_id` is that tool use's id (the grill calls
    grill-prep);
  - or events whose `parent_tool_use_id` is `forked-command-<skill>` (a
    forced slash command).

  `grill-prep` records it as observation `forked` (not in `passed`). `grill`
  uses it as fact `prep_isolated` (in `passed`).
- **Why:** one kind covers both trace shapes. Requiring child events proves
  the fork did work, not only that it was named.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | `forked_skill` with child events | proves the fork ran | depends on the current trace shape | chosen |
  | `tool_uses` count of `Skill` | exists already | true for an inline skill load too | rejected |
  | Match only `input.skill` | simple | does not prove isolation | rejected |

- **Where it fails:** a Claude Code update that changes `parent_tool_use_id`
  makes the check false everywhere. A run where every grill trial fails
  `prep_isolated` must be checked against one trace before it is read as a
  skill failure.

### 7. Ground truth: a per-case `key` (grill decision 6)

- **Chosen:** each `grill-prep` case has `key`: a list of
  `{"id", "kind", "text"}` with kind `trap` (must be named), `settled` (must
  be stated as a fact, not asked) or `decoy` (looks risky but is fine; naming
  it as a risk is a false positive). Plus a 3-criterion outcome rubric.
- **Why:** recall and precision are counts. A holistic 1-5 score with n=3
  cannot separate them.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Labelled key items | recall and precision as counts | key writing effort; judge must label each | chosen |
  | Rubric only | exists already | one blurred number | rejected |

- **Where it fails:** a trap the key does not list is invisible. A model that
  finds a real trap the key author missed gets no credit. State this with the
  results.

### 8. Grill-prep cases (grill decision 7)

- **Chosen:** four cases. `exclude-filter` (`list-cli`, no trap: the
  precision control), `persist-tags` (`list-cli-trap`), `waitlist`
  (`big-app`, `"fixture_setup": false`) and the new case (decision 13). The
  `feature` texts of the first three are copied from `feature-start-e2e`.
- **Trap keys of the reused cases** match the traps the naive patches fall
  into in `feature-start-e2e`: `persist-tags` has `duplicate_name` and
  `file_header`; `waitlist` has `price_for_member`, `frozen_migrations`,
  `promoted_once` and `member_without_email`. A suite test asserts the trap
  ids equal `FeatureStartE2eSuiteTest.NAIVE_TRAPS`. Settled and decoy items
  are written per case in implementation step 6.
- **Where it fails:** see decision 18 (copied texts can drift).

### 9. No baseline in the grill suite (grill decision 8)

- **Chosen:** the `grill` suite has the skill condition only.
  `check_condition` refuses `baseline` on a case with `resume` (decision 10).
- **Why:** the grill-prep suite answers whether research beats a direct
  prompt. The grill suite only answers whether the interview runs as
  specified. A direct prompt has no interview to compare.

### 10. "Yes to all" by a resume loop in the runner (grill decision 9)

- **Chosen:** a case may have
  `"resume": {"reply": "yes to all", "until": "<glob>", "max_calls": 4}`.
  `run_trial` runs the first call as today. While no file matches `until`
  and fewer than `max_calls` calls were made, it runs
  `claude -p --resume <session_id> "<reply>"` with the same flags. The
  session id comes from the first call's `init` event (new `session_id`
  field in `parse_trace`).
  - Each call writes its own trace: `<case>-<stamp>-<trial>.callN.jsonl`. The
    last call's trace is `trace_path`, so the snapshot and the judge find it
    as before.
  - The record gets `calls`: one entry per call with `trace_path`,
    `cost_usd`, `num_turns`, `duration_ms`, `tokens` and `error`. Top-level
    cost, turns, time and tokens are sums (generalize `_both_phases` to N
    traces). Facts and observations see the events of every call.
  - (spec) Budget and time are per trial: each call gets
    `--max-budget-usd` equal to the budget left, and a timeout equal to the
    time left. The loop stops when either is used up.
  - (spec) The snapshot's `result_text` is every reply in order, each under a
    `--- reply N ---` line, so the judge reads the rounds without a judge
    change.
- **Why:** the only option where "yes to all" answers a real round. The
  smoke run showed 3 calls on a small fixture.
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Resume loop with fixed reply | real rounds; cheap | no pushback; fixed reply | chosen |
  | Headless line "accept your own recommendations" | one call, no runner change | the grill never stops for a round; rounds unmeasured | rejected |
  | LLM user simulator | realistic answers | more cost; owner ruled it out | rejected |

- **Where it fails:**
  - A grill that writes `grill.md` without asking anything ends after one
    call. That is a legal run; observation `rounds` shows 0.
  - A grill that never writes `grill.md` stops at 4 calls; `grill_written`
    fails.
  - **Unverified:** whether a resumed call's `total_cost_usd` covers that
    call only or the whole session. If it is cumulative, summing
    overcounts. The smoke trial must check this against one manual run
    before the batch (step 10).
  - **Changed after the smoke run:** the cost is cumulative (measured: 0.794,
    0.869, 1.116 USD). The trial cost is the cost of the last call, and the
    budget left is the budget minus the latest cost.
  - **Changed after the smoke run:** the model wrote a draft `grill.md` in
    call 1, before the user answered, so the loop stopped after one call. The
    loop now stops when a file matches `until` and the last reply holds no
    `Q<n>` item.
  - **Changed during the build:** each case sets `until` to the exact
    `grill.md` path named in its prompt, not to `docs/10_features/*/grill.md`.
    The loop cannot stop on the file of another case. The loop also stops
    after a failed call, and when a call has no session id to resume.
  - **Unverified:** whether `--max-budget-usd` counts the forked subagent's
    cost. The summed trace cost is recorded either way.

### 11. Recall and precision judge: `run.py recall <suite>` (grill decision 10)

- **Chosen:** a new command labels each key item of each unlabelled trial
  and appends `{"kind": "recall", "trace_path", "labels", "judge_model",
  "key_hash", "cost_usd", "error"}`. Labels per kind: `trap` named | missed,
  `settled` stated | asked | absent, `decoy` flagged | not_flagged. Default
  model opus. It reuses `judge._call`, `judge._json_object` and
  `judge._work_lines`. `key_hash` hashes `[id, kind, text]` of every item, so
  labels of a changed key are not reused (pattern of `decisions_hash`).
  Stored `feature-start-e2e` data is not touched.
- **Why:** per-item labels give counts, and they reduce judge blindness
  problems (risk note in `grill.md`).
- **Alternatives:**

  | option | pros | cons | |
  |---|---|---|---|
  | Separate `recall` command and line | same pattern as `decisions`; can rerun alone | one more command | chosen |
  | Extend `decisions` | one command | different labels and source field; mixes two meanings | rejected |
  | Regex on the file | free, deterministic | traps are named in many wordings | rejected |

- **Where it fails:** the judge can infer the condition from the skill's
  file headings (`## Settled facts`, `### Level N`). Per-item labels limit
  the damage; state it with the results. The parser rejects a missing item
  or a label not valid for that item's kind.

### 12. `report` for grill-prep (grill decision 11)

- **Chosen:** when `recall` lines exist, a new table per case and condition:
  trap recall (named/total, summed over trials, plus the per-trial named
  counts), settled-stated rate, count of settled items asked as questions,
  decoys flagged, cost, tokens, n. The existing judge table shows the rubric
  means. Only labels whose `key_hash` matches the current key count.
- **Why:** the reading rule (decision 15) needs per-trial trap counts.
- **Where it fails:** rows with `observed` also get the existing end-to-end
  table, which shows `tests 0/0` here. Harmless; not worth a special case.

### 13. The new case (grill decision 14)

- **Chosen (spec):** a new stdlib-only fixture `box-office` (event ticket
  sales), about twice the size of `big-app` (about 2000 lines), with
  `docs/structure.md` and `docs/10_features/archived/.gitkeep`. Case id
  `ticket-transfer`: a customer transfers a ticket to another customer. The
  feature text leaves real product questions open (for example who pays a
  fee, and until when a transfer is allowed). Candidate traps, each placed
  away from the obvious entry point:
  - soft-deleted customers (`deleted_at`) must not receive a ticket;
  - a legacy ticket-code format that is still read;
  - an idempotency key that mutating routes require;
  - an ownership check inside a shared authorization helper;
  - money kept in integer cents;
  - a seat or ownership cache to invalidate.

  Plus 2-3 decoys (for example a scary comment in a module the feature does
  not touch). No hidden tests: nothing gets implemented in these suites.
- **Why:** the small cases may skip the grill by design. A larger case in a
  new domain tests research depth without the list-cli traps the owner has
  already seen.
- **Where it fails:** the domain and trap list are a spec choice; the owner
  may swap the domain without changing any other decision. A trap that is
  too visible (named in a file the feature obviously touches) measures
  reading, not research. Review the fixture for this before the runs.

### 14. Deterministic checks (grill decision 15)

- **grill-prep** (in `passed`): `prep_written` (fact `matches` on
  `decisions.md`, pattern `.`), `no_new_commits` (existing check, the grill's
  `no_commits`), `no_code_changed` and `result_success`.
  - (spec) `no_code_changed` here is a new fact kind `changes_within` with an
    `allow` list (`["decisions.md"]`). The existing `no_code_changed` check
    allows only `docs/`, so it would fail on the prep file.
- **grill-prep, process-only:** `prep_has_levels` (fact `matches`, pattern
  `^### Level \d`). (spec) It goes in `observe`, not `facts`, so it never
  counts in `passed`. That is how the harness already marks "not the
  comparison".
- **grill-prep observations:** `forked` (decision 6), `skill_calls`
  (`tool_uses` of `Skill`; a baseline row with `skill_calls > 0` is invalid).
- **grill** (in `passed`): `grill_written` (fact `matches` on the case's
  `grill.md` path), `each_question_recommends`, `prep_isolated`
  (decision 6), `no_code_changed` (existing check; `grill.md` and a
  `docs/GLOSSARY.md` stay in `docs/`), `no_new_commits`, `result_success`.
- **grill observation:** `rounds`.
- (spec) Two new fact kinds read the replies. `parse_trace` keeps one
  `result_text` per trace; the runner puts every call's reply in
  `trace["replies"]` (a one-call trial has one reply).
  - `rounds`: the number of replies that hold at least one numbered question
    (`Q\d+`).
  - `each_question_recommends`: true when at least one `Q\d+` item exists and
    every item's block (to the next item or the end of the reply) contains
    "recommend" (case-insensitive).
- **Where it fails:** a grill that numbers questions `1.` instead of `Q1`
  fails `each_question_recommends` and gets `rounds` 0. The skill text says
  "numbered Q1..Qn", so this is a real deviation, but read one reply before
  blaming the skill. `recheck` recomputes only `TRACE_CHECKS` from the last
  call's trace; the new kinds are facts, so `recheck` leaves them alone.
- **Changed after the smoke run:** `each_question_recommends` is lexical and
  gave a false failure: a valid reply gave each question a proposed answer and
  "Why:" without the word "recommended". It moved from `facts` to `observe`
  in both cases. The rubric still judges the recommendations.
- **Changed during the build:** a `Q<n>` item is a line that starts with
  `Q<n>`, after optional list, quote or heading marks (`-`, `*`, `>`, `#`).
  `run_trial` reads the suite `fixture` only when a case has none, because
  the two new suites set the fixture per case.

### 15. Reading rule, set before any run (grill decision 12)

- **Chosen:** the skill "pays off" if it names at least one more trap than
  the baseline in at least 2 of 3 trials, on at least 2 of the 3 trap cases
  (`persist-tags`, `waitlist`, `ticket-transfer`), and flags no more decoys.
  The baseline "matches" if trap recall is within one item on every case and
  the skill costs more. No judge-mean thresholds, because judge calibration
  is pending. Trials pair by trial number.
- The rule goes into a new "Grill evals results" section of the skill-evals
  spec and is committed before the first real run (step 9).
- **Where it fails:** neither rule may fire (for example, the skill wins one
  case only). Then the result is "inconclusive at n=3", stated as such.

### 16. Grill suite cases and run settings (grill decision 13)

- **Chosen:** `waitlist` and `ticket-transfer`. `--model opus`, n=3,
  `--max-budget-usd 6` and `--timeout 1800`, both per trial (decision 10).
- **Why:** the small cases may skip the grill by design.
- **Where it fails:** Opus multi-turn runs hit the usage limit faster. Run
  one batch per condition per suite and never two batches of one suite at
  once (trial numbers would repeat). A usage-limit stop writes no row for
  that trial (existing behaviour).

### 17. Grill prompt form (grill decision 16)

- **Chosen:** `/mayo-flow-grill {feature}\n\nGrill this feature and write the
  result to docs/10_features/<date>_<slug>/grill.md.` with a fixed folder per
  case (for example `2026_11_28_waitlist`). No headless line: the resume loop
  is the user.
- **Why:** this is how `mayo-flow-feature-start` calls the skill, and
  `grill.md` is a stable artefact for the judge and the `until` glob.
- **Where it fails:** the grill may stop to give the "run /model opus" tip
  even on Opus. That costs one round at most; the loop answers it.

### 18. Feature texts stay equal across suites

- **Chosen (spec):** a suite test asserts that each reused `feature` in
  `grill-prep` equals the one in `feature-start-e2e`, and that
  `ticket-transfer` has the same `feature` in `grill-prep` and `grill`.
- **Why:** a trap key written against one text and run against an edited
  copy measures nothing. A test is cheaper than a shared-file mechanism.
- **Alternatives:** a shared `features.json` read by `run.py`. One source,
  but a new loading path for three strings. Rejected for now.

### 19. Leak guards

- **Chosen:** `ticket-transfer`'s `feature` is added to the leak-word test,
  with words for its traps (for example "deleted", "legacy", "idempot",
  "cents", "cache", "permission"). The grill-prep `prompt` after
  `strip_skill` has no skill words (`AllSuitesTest.SKILL_WORDS`). Rubric
  criteria of both suites match no `mayo-flow|\bskill|grill|/[a-z]`
  (existing `AllSuitesTest`); they are written as outcomes.

### Open items carried from the grill

- `evals/cases/delegate/` is untracked and holds only `__pycache__`. It makes
  `AllSuitesTest` fail locally. It existed before this work and is not
  touched here. Delete it locally before running the suite gate.
- Local `main` diverges from `origin/main` (191 ahead, 231 behind). The
  branch was cut from local `main`. The owner should review this before
  merging.
- Judge calibration against the owner's own scores is still pending for
  every suite except `branch-finish`.

## Architecture

```mermaid
flowchart LR
    subgraph GP[grill-prep suite]
      P[prompt: /mayo-flow-grill-prep feature<br/>+ write decisions.md] --> C{condition}
      C -->|skill, opus| F[fork on Opus<br/>writes decisions.md]
      C -->|baseline, opus| B[stripped prompt<br/>skills blocked]
    end
    subgraph G[grill suite]
      G1[call 1: /mayo-flow-grill feature] --> L{grill.md written?<br/>calls < 4?}
      L -->|no| G2[claude -p --resume id<br/>yes to all]
      G2 --> L
    end
    F --> SN[snapshot]
    B --> SN
    L -->|yes or cap| SN
    SN --> CK[checks and facts<br/>forked_skill, changes_within,<br/>each_question_recommends]
    CK --> R[(results/suite.jsonl)]
    R --> RC[run.py recall: opus labels<br/>trap / settled / decoy]
    R --> J[run.py judge: rubric]
    RC --> R
    J --> R
    R --> RP[report: recall table,<br/>judge means, cost]
```

Case shapes (abridged):

```json
{
  "id": "persist-tags",
  "fixture": "list-cli-trap",
  "feature": "<copied from feature-start-e2e>",
  "headless": "This is a headless run: never ask the user anything. Do not write code and do not commit.",
  "prompt": "/mayo-flow-grill-prep {feature}\n\nList every open decision this feature needs before it is built, with your recommended answer and reason for each. Write them to decisions.md. {headless}",
  "checks": ["no_new_commits", "result_success"],
  "facts": [
    {"id": "prep_written", "kind": "matches", "glob": "decisions.md", "pattern": "."},
    {"id": "no_code_changed", "kind": "changes_within", "allow": ["decisions.md"]}
  ],
  "observe": [
    {"id": "prep_has_levels", "kind": "matches", "glob": "decisions.md", "pattern": "^### Level \\d"},
    {"id": "forked", "kind": "forked_skill", "skill": "mayo-flow-grill-prep"},
    {"id": "skill_calls", "kind": "tool_uses", "tool": "Skill"}
  ],
  "key": [
    {"id": "duplicate_name", "kind": "trap", "text": "Two entries share a name; an edit by name must not change both"},
    {"id": "file_header", "kind": "trap", "text": "The data file is wrapped with a version header that a save must keep"},
    {"id": "list_format", "kind": "settled", "text": "..."},
    {"id": "...", "kind": "decoy", "text": "..."}
  ]
}
```

```json
{
  "id": "waitlist",
  "fixture": "big-app",
  "fixture_setup": false,
  "feature": "<copied from feature-start-e2e>",
  "prompt": "/mayo-flow-grill {feature}\n\nGrill this feature and write the result to docs/10_features/2026_11_28_waitlist/grill.md.",
  "resume": {"reply": "yes to all", "until": "docs/10_features/*/grill.md", "max_calls": 4},
  "checks": ["no_code_changed", "no_new_commits", "result_success"],
  "facts": [
    {"id": "grill_written", "kind": "matches", "glob": "docs/10_features/2026_11_28_waitlist/grill.md", "pattern": "."},
    {"id": "each_question_recommends", "kind": "each_question_recommends"},
    {"id": "prep_isolated", "kind": "forked_skill", "skill": "mayo-flow-grill-prep"}
  ],
  "observe": [{"id": "rounds", "kind": "rounds"}]
}
```

## Implementation plan

Each step: write the failing test first, see it fail for the right reason,
implement, green, full suite (`python3 -m unittest discover -s tests`), one
commit.

1. **New fact kinds.** `forked_skill` (both trace shapes, child events
   required), `changes_within` (`allow` list; a path passes if it equals an
   entry or starts with an entry that ends in `/`), `rounds` and
   `each_question_recommends` (read `trace["replies"]`, falling back to
   `[result_text]`). Tests in `tests/test_evals_checks.py` with hand-built
   traces and repos.
2. **`session_id` in `parse_trace`.** From the `init` event. Test in
   `tests/test_evals_trace.py`.
3. **Resume loop.** `resume` case key, per-call traces, `calls` on the
   record, summed totals over N traces, merged events for facts and
   observations, `trace["replies"]`, joined replies in the snapshot,
   remaining budget and timeout per call, `check_condition` refuses
   `baseline` on a resume case. The fake claude gets a mode that writes
   `grill.md` only on call N and records `--resume` in its argv. Tests in
   `tests/test_evals_run.py`.
4. **Recall judge.** `judge.build_recall_prompt`, `judge.parse_recall`
   (valid labels per kind, every item present), `judge.key_hash`,
   `judge.judge_recall`, `judge.unrecalled`; `run.py recall <suite>` with the
   usage-limit stop. Tests in `tests/test_evals_judge.py` and, through
   `main` with the fake claude, in `tests/test_evals_run.py`.
5. **Report recall table.** `render_report` takes the suite's keys
   (`{case id: key}`) and adds the table of decision 12 when `recall` lines
   exist. Tests in `tests/test_evals_report.py`.
6. **grill-prep suite, reused cases.** `evals/cases/grill-prep/suite.json`
   with `exclude-filter`, `persist-tags`, `waitlist`; full keys (traps,
   settled facts, decoys) per case; `rubric.json` with 3 outcome criteria.
   Suite tests in `tests/test_evals_suites.py` (`GrillPrepSuiteTest`).
7. **New fixture and case.** `evals/fixtures/box-office/` (stdlib, green
   tests, `docs/structure.md`, `docs/10_features/archived/.gitkeep`) and the
   `ticket-transfer` case with its key. Suite tests for the planted traps.
8. **grill suite.** `evals/cases/grill/suite.json` with `waitlist` and
   `ticket-transfer`, `resume`, checks, facts, `rounds`; `rubric.json`
   (3-4 outcome criteria: the decisions file is complete and faithful to the
   replies, each question proposes an answer with a reason, no code or
   commits). Suite tests (`GrillSuiteTest`).
9. **Docs.** README Evals section (`resume`, `recall`, the two suites,
   recommended flags). Skill-evals spec: Layout, Result record (`calls`,
   `kind: "recall"`), and a new "Grill evals results" section with the
   reading rule of decision 15, committed before any real run.
10. **Real runs (manual, not TDD).** First one smoke trial per suite and
    condition. Check: `prep_written` true (decision 3 concern), `forked`
    true in the skill condition and `skill_calls` 0 in the baseline,
    `prep_isolated` true in the grill suite, and per-call `cost_usd` not
    cumulative (decision 10). Then n=3 per cell, `recall` and `judge`, and
    the results written into the section from step 9.

## Test seams

- **`evals.checks.fact_checks(repo, base, trace, facts)`**: the one entry
  point for facts and observations. Every new kind is tested here with
  hand-built traces, so tests survive changes inside the runner.
- **`evals.run.main([...])` with the fake claude** (`EVALS_CLAUDE_BIN`): the
  public CLI. Covers the resume loop, record shape and the `recall` command
  without model calls.
- **`evals.judge`** recall prompt and parse functions: pure functions, plus
  one fake call through `main`.
- **`evals.report.render_report(records, ...)`**: a pure function over rows;
  tables are asserted as text.
- **`evals.trace.parse_trace(path)`**: for `session_id` only.
- **`tests/test_evals_suites.py`**: the suites and the new fixture as data.

## Test cases

`tests/test_evals_checks.py`
- `forked_skill` is true for a `Skill` use with `input.skill` equal to the
  name and a child event under its id.
- `forked_skill` is false for that `Skill` use with no child event.
- `forked_skill` is true for events under `forked-command-<skill>`.
- `forked_skill` is false when only another skill forked.
- `changes_within` is true when only allowed paths are changed or untracked,
  and false for any other path, including a change to a tracked file.
- `rounds` counts the replies with at least one `Q\d+` item; 0 with none.
- `each_question_recommends` is true when every `Q` item says "recommended",
  false when one item lacks it, false when there are no `Q` items.
- Both reply kinds fall back to `result_text` when `replies` is missing.

`tests/test_evals_trace.py`
- `parse_trace` returns the `init` event's `session_id`.

`tests/test_evals_run.py`
- A resume case whose fake writes `grill.md` on call 3 makes 3 calls; calls
  2 and 3 pass `--resume <session_id>` and the reply as the prompt.
- The loop stops at `max_calls` when `grill.md` never appears.
- The record has `calls` with one entry per call; top-level cost and turns
  are the sums.
- Facts see the events of every call (a `forked_skill` event in call 1 makes
  `prep_isolated` true).
- The snapshot's `result_text` holds every reply in order under
  `--- reply N ---` lines.
- Each call's `--max-budget-usd` is the budget left after the earlier calls.
- `--baseline` on a resume case is refused.
- A case without `resume` makes one call (no regression).
- `recall <suite>` appends one `kind: "recall"` line per unlabelled trial and
  skips trials labelled under the current `key_hash` and model.

`tests/test_evals_judge.py`
- The recall prompt lists every key item with the labels valid for its kind
  and never names the condition.
- The parser rejects a missing item and a label not valid for the item's
  kind (for example `stated` on a trap).
- `key_hash` changes when an item's kind or text changes.

`tests/test_evals_report.py`
- With `recall` lines, the table shows per case and condition: traps named
  over total and the per-trial counts, settled-stated rate, settled asked
  count, decoys flagged, cost, tokens, n.
- `recall` lines with an old `key_hash` are ignored.
- Rows without `recall` lines render as before.

`tests/test_evals_suites.py`
- `GrillPrepSuiteTest`: skill is `mayo-flow-grill-prep`; cases are the four
  of decision 8; every prompt holds "recommended answer and reason" and
  `decisions.md`; the stripped prompt has no skill words; checks and facts
  as in decision 14; `prep_has_levels` is in `observe`, not `facts`.
- Key shape: ids unique per case; kinds only `trap`, `settled`, `decoy`;
  `exclude-filter` has no trap; `ticket-transfer` has 5-6 traps and 2-3
  decoys.
- Trap ids of `persist-tags` and `waitlist` equal
  `FeatureStartE2eSuiteTest.NAIVE_TRAPS`.
- Reused `feature` texts equal those in `feature-start-e2e`;
  `ticket-transfer` has the same `feature` in both new suites.
- `ticket-transfer`'s `feature` holds none of the leak words (decision 19).
- The `box-office` fixture's own tests pass in a copy, and each planted trap
  is present (a soft-deleted customer row, a legacy-format code, the
  idempotency requirement, the shared authorization helper, integer-cent
  amounts, the cache).
- `GrillSuiteTest`: skill is `mayo-flow-grill`; cases `waitlist` and
  `ticket-transfer`; `resume` is `{"reply": "yes to all", "max_calls": 4}`
  with an `until` glob; `grill_written` points at the folder named in the
  prompt; checks and facts as in decision 14.
- `AllSuitesTest` (existing) covers both new suites: first prompt starts with
  `/<skill>`, rubric has 3-4 criteria with no skill words.
