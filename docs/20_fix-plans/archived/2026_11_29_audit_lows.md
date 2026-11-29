# Low findings of the 2026-11-29 audit — 2026-11-29

**Completed:** 2026-11-29

**Reported as:** `docs/50_audits/2026_11_29_logic_audit.md` and
`..._security_audit.md`. Each item below keeps the audit's id; the evidence is
there.

## A. Eval harness (`evals/`, `tests/`) — fixed

- Logic L1: a git failure in `checks.py` must fail the check, not pass it.
- Logic L2: the judge must not see harness files in old hermetic snapshots.
- Logic L3: refuse a CLAUDE.md scenario for a fixture with its own `CLAUDE.md`.
- Logic L4: test the `snapshot failed` and `checks failed` paths, and
  `recheck` over a `decisions` line.
- Logic L5, L6: one list of delegate trace keys; one `passed` rule.
- Logic section 4: add tests for the surviving mutants listed as real gaps.
- Security 2: the allow-writes hook approves a command only when every segment
  is an `rm` of a named path.
- Security 3: mark a plain-condition row whose trace read a skill, so reports
  leave it out. The hook stays; blocking by substring cannot be complete.
- Security 4: the snapshot does not follow symlinks.
- Security 5: model code must not be able to forge hidden-test results by
  shadowing the standard library.
- Security 7: replace the word list in `tests/test_evals_mutant.py` with a
  structural assertion.
- Security 11: a file's text must not be able to close its `<file>` block in
  the judge prompt.

## B. Skills and docs — fixed

- Logic L7: `CLAUDE.md` names `docs/10_features/` as the default.
- Logic L8: one rule for branching off a parent feature: ask in
  feature-start; fix-start asks only when unclear. Say so in `CLAUDE.md`.
- Logic L9: fix-start description and `CLAUDE.md` say branch, then plan.
- Logic L10: feature-start commits `docs/GLOSSARY.md` and `docs/adr/` changes
  with the spec.
- Logic L11: tickets saves the parallel plan to a file; delegate reads it.
- Logic L12: the handoff description does not promise a clean repo.
- Logic L13: `prototype/` is a listed branch prefix exception.
- Logic INFO: the two stale `README.md` claims.
- Security 10: pin the downloaded tools or check them.
- Security, needs validation: handoff resume refuses a git-tracked handoff
  file; run-tests asks before running commands in a repo the user did not write.

## Not fixed here

- Security 1 (sandbox for eval runs), 6 (session ids in history), 8 (session
  links), 9 (personal default output folder): they need the owner's decision.
- Whether hooks load in hermetic runs: needs a paid run.
