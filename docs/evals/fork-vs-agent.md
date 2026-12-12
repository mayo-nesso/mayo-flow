# Fork or fresh agent: eval results

Date: 2026-12-12. Model: Opus 5.5 for every run, unless a row says Haiku.

## Question

A skill can run apart from the main thread in two ways. It can be a skill
with `context: fork`, or the skill can call the Agent tool. Which one costs
less, and does quality change?

## Method

Each trial runs headless `claude -p` in a throwaway copy of a fixture. Cost is
the `total_cost_usd` of the trial. Quality is the LLM judge (1 to 5, Opus) and
the suite checks.

The `spec-long` suite adds a long session before the skill runs. Call 1 reads
padding notes, so the session grows to about 50k or 150k tokens. Call 2
resumes the same session and runs `/mayo-flow-spec`. The cost of the skill is
the cost after call 2 minus the cost after call 1.

The 2026-12-12 rows were run when the live skill was the fresh agent. The
row label `fork` is the fork skill (a mutant then). The row label `control` is
the fresh-agent skill. Today the live skill is the fork, so the suite has an
`agent` mutant instead (the fresh-agent skill and its `worker.md`).

## Results

### spec with a long session (`spec-long`, 2 trials per cell)

Marginal cost of the skill in USD, per trial.

| Session size | Fork | Fresh agent |
|---|---|---|
| about 0 (suite `spec`, 3 trials) | 0.13 to 0.18 | 0.43 to 0.50 |
| 50k tokens | 0.21, 0.20 | 0.42, 0.43 |
| 150k tokens | 0.25, 0.19 | 0.52, 0.52 |

All 8 long-session trials passed their checks. The padding call itself cost
0.69 USD at 50k and 2.17 USD at 150k. That cost is the same for both variants.

The fork subagent starts with about 22k tokens at both sizes. The fresh
agent subagent starts with the same 22k. So neither sees the conversation.
The difference is in the main thread. The agent variant takes extra turns, and
each turn reads the whole conversation again (cache reads grew from 430k to
900k tokens between 50k and 150k). The fork variant takes almost none.

### spec without a long session (suite `spec`, 3 trials per case)

Judge mean, fork against fresh agent: bad-decision 4.73 and 4.60,
design-brief 4.67 and 4.67, follows-grill 4.67 and 4.67, house-template 4.13
and 4.13. Quality is equal. Cost per trial is about 0.15 USD for the fork and
about 0.46 USD for the agent.

### grill-prep (3 trials)

| Variant | persist-tags | exclude-filter |
|---|---|---|
| Old fork | 0.31 | 0.26 |
| Fresh agent | 0.71 | 0.62 |
| Inline brief to the agent | 0.66 | 0.64 |
| Fork restored | 0.27 | 0.24 |

Big cases with the restored fork: waitlist 0.36 USD, judge 4.33, 7 of 12
traps named. ticket-transfer 0.35 USD, judge 4.22, 15 of 18 traps named. The
traps found were the same in all variants.

Haiku as the model of the fork (3 trials each, absolute output path): about
0.01 USD (persist-tags) and 0.02 USD (waitlist). Judge 4.00 and 3.89. Traps
named: 6 of 6 and 7 of 12, equal to Opus. Not adopted.

### tickets (3 trials, fresh agent)

Cost 0.59 USD per trial. Judge 4.50, 4.50 and 4.75. One trial passed all
checks. Two wrote one ticket and the README, and the check asks for at least
two. There is no fork result: the harness cannot run an older version of a
skill (`--skill-ref` accepts only the working tree).

### Sonnet fork against Opus fork (2026-12-12, 3 trials per cell)

The fork skill with `model: sonnet` (the `sonnet` mutant; after `tickets` moved to Sonnet, its mutant is `opus` instead). The main thread is
Opus in every run. Judge by Opus. Cost is USD per trial.

| Case | Opus fork cost | Sonnet fork cost | Opus fork judge | Sonnet fork judge |
|---|---|---|---|---|
| spec bad-decision | 0.15 | 0.08 | 4.73 | 4.67 |
| spec design-brief | 0.16 | 0.08 | 4.67 | 4.13 |
| spec follows-grill | 0.18 | 0.09 | 4.67 | 4.47 |
| spec house-template | 0.13 | 0.08 | 4.13 | 4.00 |
| tickets exclude-filter | 0.23 | 0.09 | 4.17 | 4.42 |

Checks passed: spec Sonnet 10 of 12, spec Opus fork 14 of 16, tickets 3 of 3
for both. The Opus fork rows for `spec` are the stored v1.0.2 rows (same text
as v3.0.0, except for the missing `grill.md` line). The Opus fork rows for
`tickets` are the `control` run of the same day.

Sonnet costs about half for `spec` and about 40 percent for `tickets`. The
judge is lower for `spec` by 0.0 to 0.5 points and higher for `tickets`. The
difference is inside the noise of 3 trials. The failed Sonnet checks were
`flagged_in_spec` (bad-decision) and `house_headings` (house-template). The
Opus fork failed `flagged_in_report` and `links_design` in the stored rows.
Nothing was changed in the skills: both still use `model: opus`.

## Decision

`mayo-flow-grill-prep`, `mayo-flow-spec` and `mayo-flow-tickets` are forks.
`tickets` runs on Sonnet (2026-12-12): half the cost or less, and the same
checks and judge in 3 trials. `grill-prep` and `spec` stay on Opus: Sonnet
saves about 0.07 USD per spec and scored lower on 3 of 4 cases.
The rules for a fresh agent are in `mayo-flow-delegate`, section "Fork or
fresh agent": the default is a fork, and a fresh agent needs 3 of 5 rules.

## Limits

- One task for the long-session runs (`spec`, case follows-grill), 2 trials
  per cell. The 400k case is an extrapolation, not a measure.
- The isolation of the fork was read from the `spec` traces. `tickets` and
  `grill-prep` use the same mechanism but were not traced the same way.
- The judge did not run on the long-session trials. Only the checks did.
- The five rules are a judgment. No eval measured them.

## Raw data

- Rows: `evals/results/spec-long.jsonl`, `spec.jsonl`, `tickets.jsonl`,
  `grill-prep.jsonl`. Traces are in `evals/traces/` (not tracked by git).
- Run again: `python3 -m evals.run run spec-long --model opus --trials 2
  --case long-150k --mutant control` (the fork) and `--mutant agent`. The
  `agent` mutant was not run end to end after the change. Its tests pass.
- Report: `python3 -m evals.run report spec-long`.
