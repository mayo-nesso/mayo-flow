# Legal and platform exposure audit, 2026-11-29

**This is not legal advice.** It is a review to find exposure. Ask a lawyer
before relying on it.

- Scope: audit dimension 8, plus what matters for publishing this repository.
- Reviewed: branch `chore/audit-2026-11-29`, HEAD `d4ce3f5`, and a search of git history.
- Reviewer: a fresh agent that did not write the code.
- No test suite or eval was run. This was a read-only review.
- This report does not quote private names or private identifiers. It cites
  `file:line` so that fixing the files also removes the problem. Some paths
  contain the skill name prefix; they cannot be cited without it.
- The round's summary file and the archiving step are outside this report.

## Tally

| Severity | Count |
|---|---|
| CRITICAL | 0 |
| HIGH | 3 |
| MEDIUM | 4 |
| LOW | 3 |
| INFO | 2 |

## The seven checklist items

| Item | Status | Evidence |
|---|---|---|
| a. Age and children | does not apply | No signup, account or data collection. A grep of `*.py` for `signup`, `sign_up`, `analytics`, `smtplib`, `unsubscribe` found nothing. No server or app is in `git ls-files`. |
| b. Third-party resources at runtime | does not apply | `render.py:1044` uses a `data:` URI favicon. The only URL in the HTML generators is the SVG namespace (`render.py:704`). Fonts are system font stacks. No `<script src>`, `@import` or font host was found. HTML that a user puts into a page spec is not covered. |
| c. Session recording and input capture | does not apply | No analytics or replay SDK. No `package.json` or Python dependency manifest outside a test fixture (`evals/fixtures/py-bare/requirements.txt`). |
| d. Outgoing email | does not apply | No `smtplib` and no mail code in `*.py`. |
| e. Subscription checkout | does not apply | Nothing is sold. No checkout code. |
| f. User uploads and published content | does not apply | The project hosts nothing that users upload. If the repo accepts pull requests, GitHub hosts them under its own terms. |
| g. Store policy drift | does not apply | No `AndroidManifest`, `Info.plist` or app binary in `git ls-files`. The store skill only describes checks. Whether its policy text is current is **not verified**. |

Privacy statement against behaviour: the repo publishes no privacy summary or
consent text, so there is nothing to compare. The eval runner sends fixtures and
prompts to the model provider through the `claude` CLI under the user's own
account.

## Findings

### H1. No LICENSE file

- **Severity:** HIGH
- **Where:** repository root. `git ls-files` has no `LICENSE` or `NOTICE`. `README.md:3` and its Install section invite others to use the skills.
- **What is wrong:** Without a license, default copyright applies. Others get no right to copy, change or redistribute.
- **Why it matters:** GitHub's terms (section D.5, fetched) give other users of a public repo only a right to use, display, perform and fork it through GitHub. So the README tells people to do something they are not clearly allowed to do. There is also no warranty disclaimer, and these skills run shell commands, merge branches and delete files.
- **Fix:** Add a license before making the repo public. Do H2, M1 and M2 first, because a license can only cover what the owner has the right to license. If any of this was written for an employer, confirm who owns it (**not verified**).

| Option | Gains | Costs |
|---|---|---|
| MIT | Short and well known. Same as the upstreams used here (Pocock, superpowers; karpathy-skills states MIT). Includes a warranty disclaimer. | No explicit patent grant. No rule about names. |
| Apache-2.0 | Explicit patent grant. States that trademarks are not licensed. Defines how contributions are licensed. | Longer. Changed files need a notice. `NOTICE` handling. |
| CC BY 4.0 (prose only) | Fits text documents. | Creative Commons advises against it for software. Would need a second license for the Python code. |
| GPL-3.0 | Derivatives stay open. | Discourages reuse in company projects. Heavy for prompt files. |
| No license | Keeps all rights. | Nobody can legally reuse it. Conflicts with the README. |

**Recommendation:** MIT, plus a `THIRD_PARTY_NOTICES` file. It matches the
upstreams, and a personal collection of prompts and small tools has little patent
surface. Choose Apache-2.0 instead if patent terms matter to the owner.

### H2. Third-party text copied into CLAUDE.md with no credit or notice

- **Severity:** HIGH
- **Where:** `CLAUDE.md:3-39` (title line and sections 1 to 4) and `evals/claude-md/owner.md:5-35`.
- **Upstream:** <https://github.com/multica-ai/andrej-karpathy-skills> (also reachable as `forrestchang/andrej-karpathy-skills`), file `CLAUDE.md`.
- **License:** The README says "MIT". No `LICENSE` file could be fetched, so the copyright line to reproduce is **not verified**. The README says the content is derived from observations by Andrej Karpathy.
- **Copied or inspired:** Copied and adapted. The intro line, the four section titles and many sentences match. Examples present in both: "Minimum code that solves the problem. Nothing speculative.", "No error handling for impossible scenarios.", "If you write 200 lines and it could be 50, rewrite it." About 128 of the upstream file's 344 words appear in matching runs of four words or more.
- **Why it matters:** MIT asks that the copyright and permission notice travel with substantial portions. A grep for credit terms found none for this source.
- **Fix:** Add a credit line with the URL at the top of both files, and an entry in `THIRD_PARTY_NOTICES` with the MIT text and the upstream owner as stated there. If the owner got this text from another place, credit that chain. Changing `owner.md` changes the eval `claude_md_hash`; decide where the notice goes with that in mind.

The "Timeless constraints" block (`CLAUDE.md:121-141`) restates common design
principles. Whether it was copied from one source is **not verified**; the owner
should say.

### H3. A private project name and facts about it are published

- **Severity:** HIGH
- **Where:** `mayo-flow-initial-discovery/SKILL.md:19-22`; `mayo-flow-store-preflight/references/policy-news.md:15-16`; examples from the same project in `mayo-flow-initial-discovery/references/roast.md:129-149`.
- **What is wrong:** The files name a real project, its tech stack, its audience, numbers from its planning, and a defect found in its store build that store rules treat seriously. The example attacks describe weak points of its business plan.
- **Why it matters:** It ties the author to a named product and to a possible store guideline problem. It also discloses unreleased plans. It breaks the repo's own rule (`CLAUDE.md`, section 7: no personal or company names in tests, fixtures and examples).
- **Fix:** Replace the name with "a real project". Remove or invent the product details and the store-build anecdote. The text also remains in history (see M4). If the project is public and the owner wants this disclosed, record that as accepted.

### M1. explain-diff-html comes from a gist with no license

- **Severity:** MEDIUM
- **Where:** `explain-diff-html/SKILL.md:2,6,10`; `mayo-interactive-understanding-html/SKILL.md:13,65`.
- **Upstream:** <https://gist.github.com/geoffreylitt/a29df1b5f9865506e8952488eac3d524> (Geoffrey Litt).
- **License:** None. The gist and its comments state no license. Commenters asked and the page shows no reply.
- **Copied or inspired:** Partly copied, mostly rewritten. Same skill name. One writing instruction is nearly verbatim ("write with the clarity and flow of Martin Kleppmann ... classic style"), with the same advice on smooth transitions, reused diagram families and no ASCII diagrams. A six-word overlap check found only the Kleppmann sentence and one short phrase. The structure and most text differ.
- **Why it matters:** No license means no granted right to copy or adapt. The files give no credit. A new LICENSE would appear to license text the owner may not own.
- **Fix:** Credit the gist and author. Then either ask for permission, or rewrite the shared sentences so that only the idea remains. Ideas and methods are generally not protected by copyright; the wording is. Do not list the gist as MIT.

### M2. Matt Pocock adaptations lack the MIT notice

- **Severity:** MEDIUM
- **Upstream:** <https://github.com/mattpocock/skills>. License fetched: MIT, "Copyright (c) 2026 Matt Pocock".
- **Where and how close:**
  - `mayo-flow-grill/SKILL.md:10,33-60`, from `grill-me` and `grilling`. Credited by name. No verbatim run of six words, but close paraphrase: rounds, a recommended answer per question, "yes" accepts it, facts are the agent's job. The glossary and ADR rule (`:50-55`) follows `domain-modeling`, and the prototype detour (`:56-60`) follows `prototype`; those two are not named.
  - `mayo-flow-tickets/SKILL.md:12-44`, from `to-tickets`. Credited by name. Same structure, with short shared phrases.
  - `mayo-flow-fix-start/SKILL.md:43-57`, from `diagnosing-bugs`. **Not credited.** Same method and close wording: build the feedback loop first, red-capable and agent-runnable, 3-5 ranked falsifiable hypotheses in "if X, then Y" form, `[DEBUG-...]` log tags.
- **Why it matters:** A name in one sentence is not the MIT notice. Whether a paraphrase counts as a "substantial portion" is a legal judgement. Adding the notice is cheap and removes the question.
- **Fix:** Add `THIRD_PARTY_NOTICES` with the URL, the copyright line and the full MIT text. Add a credit with the URL in each of the three skills.

### M3. Example identifiers appear to come from a private codebase

- **Severity:** MEDIUM (**needs validation** by the owner)
- **Where:** `explain-diff-html/SKILL.md:54,61,86`; `mayo-interactive-understanding-html/SKILL.md:74-79,107`; `mayo-interactive-diagramer/SKILL.md:52,60`; `mayo-interactive-diagramer/diagramer.py:20,25`.
- **What is wrong:** The examples use specific class, interface, method and file names from a game-like C# codebase, and one describes an actual false review warning. They do not read as invented.
- **Why it matters:** If they come from an employer's or client's code, publishing them may breach a confidentiality or IP duty. Origin is **not verified**; nothing in the repo says.
- **Fix:** The owner confirms the origin. Unless they are invented or the owner's own public code, replace them with neutral invented names, as `example.json` already does.

### M4. Git history and commit metadata will be published too

- **Severity:** MEDIUM
- **Where and what:**
  - All 282 commits carry one personal name and a consumer email address. One identity only, and no work address, was seen.
  - A home path with a user name is in the history of `evals/results/feature-start.jsonl` (commits `8b4ca59`, `b00056d`).
  - A machine temp path, session ids and tool ids were removed from tests in `ccf4e81` and remain in earlier commits.
  - The name from H3 is in history from `55d2f32` and `8be8bac`.
  - 226 commit message lines are `Claude-Session:` links.
- **Why it matters:** Deleting from the current tree does not delete from history. Session links should need login (**not verified**) but are identifiers.
- **Fix:** Before the first public push, decide: publish history as is, rewrite it, or start the public repo from a clean snapshot. If rewriting, do it after H3 and M3. Use a no-reply address for future commits if the email should not be public. Commit `eddb139` and `docs/features/2026_11_18_skill_evals/spec.md:354` call the repo public, while this audit was told it is private. Check the current visibility (**not verified**).

### L1. obra/superpowers credit is only in a commit message

- **Severity:** LOW
- **Where:** `mayo-flow-fix-start/SKILL.md:100-107`. Commit `8a4bccb` says "Adapted from obra/superpowers systematic-debugging and verification-before-completion".
- **Upstream:** <https://github.com/obra/superpowers>. License fetched: MIT, "Copyright (c) 2025 Jesse Vincent".
- **Copied or inspired:** Mostly inspired. The revert-the-fix check and "stop after 3 failed fixes" are the same ideas. No six-word overlap with either skill file.
- **Why it matters:** The credit disappears if history is squashed or rewritten (see M4).
- **Fix:** Add it to `THIRD_PARTY_NOTICES` with the MIT text.

### L2. Some sources are referred to but not named

- **Severity:** LOW
- **Where:** `mayo-flow-store-preflight/references/review-packet.md:9` ("field experience of an indie dev"); `mayo-flow-audit/references/security.md:104` ("a public write-up"); `mayo-flow-audit/references/legal-platform.md:53-54` ("a social-media checklist").
- **What is wrong:** The reader cannot check the claim, and the author gets no credit. How close the text is to each source is **not verified**.
- **Fix:** Add the link where known. Confirm that the text is in the owner's own words.

### L3. No statement about third-party names and affiliation

- **Severity:** LOW
- **Where:** `README.md` and skill descriptions use "Claude Code", "App Store Connect", "Google Play", "Impeccable".
- **What is fine:** The use is descriptive. The project and skill names do not contain "Claude", "Anthropic", "Apple", "Google" or "Unity". No logos are in the repo.
- **What is missing:** No line says the project is not affiliated with these companies. Anthropic's guidelines (fetched) forbid implying sponsorship, endorsement or affiliation, and say its marks are used "as specifically permitted". How they treat plain descriptive use is **not verified**.
- **Fix:** Add one README line: an unofficial personal project, not affiliated with or endorsed by Anthropic, Apple, Google or Unity; names belong to their owners. Do not add logos. Do not put "Claude" in a future project name.

### I1. Owner-specific content is published

- **Severity:** INFO
- **Where:** `CLAUDE.md` (global instructions); `evals/claude-md/owner.md:1`; `docs/features/2026_11_18_skill_evals/spec.md` (the owner's preferences, and metrics from a "private real-project case"); `README.md:99` (subscription plan); `mayo-flow-design/SKILL.md:32` (local machine setup); `explain-diff-html/SKILL.md:48`, `render.py:19,1118` (a personal home folder layout as the default output path).
- **What is wrong:** Nothing illegal was seen. The private case shows only metrics and a general description, as the spec intends.
- **Fix:** The owner reads these once and accepts or trims them.

### I2. External tools are referenced, not copied

- **Severity:** INFO
- **App store scanner:** <https://github.com/mjmirza/app-store-compliance>. License: OpenRoots Agent License 2.3, <https://openroots.org/licenses/ora/2.3> (read as a fetched summary, not the full legal code). It has royalty, attribution, no-repackaging and AI-training terms. `references/external-scanner.md:13-15,34` states the license, asks first and forbids copying. An eight-word overlap check of `mayo-flow-store-preflight` and `mayo-flow-audit` against a current clone found only URLs, one quotation of Apple wording and commands. Nothing was executed. Whether any checklist idea came from it is **not verified**; `SKILL.md:183` calls it a cross-check reference. Keep it that way, and recheck the license if the pin moves.
- **Impeccable:** <https://github.com/pbakaus/impeccable>, Apache-2.0. `mayo-flow-design/SKILL.md:9-11` says it is referenced, never copied. The repo holds no plugin files.
- **Cloudflare security-audit-skill:** <https://github.com/cloudflare/security-audit-skill>, MIT (copyright line not verified). `mayo-flow-audit/SKILL.md:44-55` says to judge findings "like" it. Linked, not vendored. A text comparison was not done.

## Checked and fine

- No vendored fonts, images, JS libraries, CSS frameworks or CDN links in tracked files.
- `render.py` and `diagramer.py` carry no third-party header, and no copied library was seen. Their origin beyond that is **not verified**.
- `mayo-interactive-diagramer/example.json` uses an invented library domain.
- `evals/fixtures/` and hidden tests look written for this project. The spec says the large fixture uses invented content. No third-party license header was found.
- `evals/results/*.jsonl` at HEAD: a pattern search for home paths, temp paths, email addresses, the H3 name and API keys found nothing. Rows hold metrics, hashes and short judge reasons about the fixtures. No third-party content was seen. Not every row was read.
- `tests/data/trace_sample.jsonl` uses neutral ids and paths.
- `mayo-flow-handoff` shares no six-word run with Pocock's `handoff` and has a different design.
- Method credit: "Don't Ship Skills Without Evals" (Philipp Schmid) is named for method ideas (`docs/features/2026_11_18_skill_evals/spec.md:12`). A name credit is enough for ideas. The article was not fetched.
- Naming Martin Kleppmann as a style reference raises no copying issue by itself.

## Not verified

- The karpathy-skills `LICENSE` text and copyright line (only the README's "MIT" was found).
- The full legal code of the OpenRoots license.
- Apple's trademark list, and Google's brand rules (not fetched). Apple's general rules for third parties and Unity's guidelines were fetched; both allow referential use and forbid implying endorsement.
- Upstream text compared: the current versions only, for a selected set of Pocock and superpowers skills. A source not named anywhere in the repo, other than those found, could be missed. No whole-web plagiarism check was done.
- Who owns the code and examples (employer or client agreements).
- Ownership of text written by an AI model, and whether it is protected by copyright. Many commits credit an AI co-author. Ask a lawyer if this matters for licensing.
- Current repository visibility on GitHub.

## Side effects of this audit

- Added this one file. No commit, push or deletion in the repo.
- Public upstream files and one public repository were downloaded into new directories in the session scratchpad. Nothing from them was run.
- One web search that contained the project name from H3 was blocked by the permission classifier and was not sent. It should not have been attempted. It was not retried; the trademark pages were fetched directly instead.
- Other searches and fetches used only public upstream names and URLs.
