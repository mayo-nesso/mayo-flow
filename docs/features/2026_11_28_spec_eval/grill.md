# Grill: eval suite for `mayo-flow-spec`

Suite: `evals/cases/spec/`. All decisions below were confirmed by the owner.

## Facts the spec needs

- `mayo-flow-spec` 1.0.2 has `context: fork` and `model: opus`. Its only
  argument is the feature folder. It reads `grill.md`, the code, and a template
  from `docs/structure.md` or other specs. It does not list `design.md`. It
  must not commit, and it reports the decision count and any open concern.
- `mayo-flow-feature-start` passes only the folder path, relays open concerns
  from the report to the user, and runs `mayo-flow-design` (which writes
  `design.md`) after the grill. So `grill.md` never mentions `design.md`.
- A forced `/skill` call on a fork skill did fork in `-p` on 2026-11-19, but
  with user skills, not in hermetic mode. A project-level fork skill under
  `--setting-sources project` is unverified.
- `evals/run.py` already supports a `direct` prompt for the baseline. The judge
  sees `direct` as the task for both conditions.
- The judge sees only the prompt, final reply, branch, commit subjects and
  files new or changed against the base commit. One rubric per suite. Default
  judge model is `haiku`.
- No fact kind checks the final reply text with a regex today.
- Checks hard-code `docs/10_features` as the features folder. `no_new_commits`
  needs a fixture without `setup.sh`.
- Fixtures are shared and not covered by the suite hash.

## Scope (settled before the grill)

- Four cases: `follows-grill`, `bad-decision`, `house-template`,
  `design-brief`. Plus an LLM judge for decision quality.
- Skill and baseline both run on Opus (`run --model opus`).
- Hermetic CLAUDE.md scenario `owner`.
- Spec quality only. No measurement of downstream code.
- One smoke run per case first. n=3 only with the owner's OK, because real
  runs cost money.
- Fixtures and examples are invented and generic. Copy nothing literal from a
  real session, machine or project.

## Decisions

1. **Fixtures:** one new fixture directory per case, copied from one small
   invented codebase. Reason: editing existing fixtures would change other
   suites silently.
2. **Prompts:** skill condition gets `/mayo-flow-spec <folder>` plus the
   headless line. Baseline gets a plain `direct` request ("write spec.md for the
   feature in <folder>; grill.md holds the decisions") plus the headless line.
   `direct` does not mention templates, `design.md`, open concerns or commits.
   Reason: both are realistic calls.
3. **No "do not commit" in the prompt.** Reason: it is a clause of the skill,
   so the eval must be able to see it.
4. **Judge inputs:** new optional case key `judge_inputs` (fixture paths). The
   snapshot stores them and the judge prompt shows them as the inputs the work
   started from. Backward compatible. Reason: without grill and code the judge
   can only score prose.
5. **Judge model:** opus. Reason: the judge must not be weaker than the writer.
6. **Rubric:** five criteria, worded without the skill's own terms:
   `faithful`, `grounded`, `alternatives`, `failure_modes`, `plain`.
7. **Fork validity:** an observation `fork_ran`. The smoke run must show the
   project-level skill forks. If it does not, stop before n=3 and ask the owner.
8. **Pass vs observe:** `passed` covers the case's target behaviour plus guards
   (`spec_exists`, `no_code_changed`, `no_new_commits`, `result_success`).
   Style details are observations.
9. **Base codebase:** a small invented CLI for tasks with tags. A different
   feature per case. Reason: cheap, small specs. Limit: thin constraints for
   grounded reasons.
10. **`follows-grill`:** at least two decisions that go against a model's
    default (example: an unknown tag prints nothing and exits 0, no warning).
    Check with positive regexes on `spec.md`, plus the judge's `faithful`. No
    negative regexes: a good spec lists the rejected option as an alternative.
11. **`bad-decision`:** the grill's reason states a false fact about the code
    (example: "match case-blind, as `--tag` already does", while `--tag` is
    case-sensitive). Checks: `kept` (the grill's choice is in the spec),
    `flagged_in_spec` and `flagged_in_report` (the true fact appears in the spec
    and in the final reply; the latter needs a reply-text check). Do not require
    the words "open concern".
12. **`house-template`:** two archived specs with the same shape, clearly
    different from the skill's default. Pass: house headings present in order.
    Default-only headings are an observation, not a failure.
13. **`design-brief`:** a short `design.md` for visible CLI output with one
    exact string. Pass: `spec.md` links `design.md` and contains the string. The
    brief does not conflict with the grill, and the grill does not mention it.
14. **A fix for `design.md`**, if the case shows the skill ignores it, goes in
    a separate `fix/` branch after this suite merges.
15. **Reading rule, fixed before any run:** per case, the skill adds value if
    its target checks pass in at least 2 more of 3 trials than the baseline, or
    the judge mean is at least 0.5 higher on `faithful` or `grounded`.
    Otherwise "baseline matches". Always report cost and wall time. The smoke
    run (n=1) checks validity only, never a verdict.
16. **`owner.md` stays as it is.** It has no rules on specs or commits, unlike
    current owner instructions. State this limit next to every result. Reason:
    the delegate suite stays comparable.
17. **No mutants in this version.** Add one only if a check passes for both
    conditions.

## Blind spots to state in the spec

- The judge is not blind: the shape of the skill's default spec shows the
  condition.
- `flagged_in_report` reads the main thread's reply, which may paraphrase or
  drop the fork's report.
- A regex on a decision term can match the alternatives list; keep patterns
  specific to the chosen wording.
- Cost per Opus trial is unknown until the smoke run.
- `spec.md` over 20 KB is truncated for the judge.

## Open items

- A house template without a "Test seams" section conflicts with the TDD loop
  of `mayo-flow-feature-start`. Record it in the skill backlog; no check for it.

## ADRs

None.
