---
name: github-pr-feedback
description: >
  Address review feedback on a GitHub pull request by number. Uses the GitHub
  CLI (`gh`) inside the current repo to look up the PR (cross-checked against
  the URL in .claude/roku-repo-profile.md), reads the whole conversation (reviews, inline
  review comments, issue comments, and suggested changes), evaluates each piece
  of feedback with a confidence score, and makes the necessary changes to the
  local working tree. Suggested changes are used as guidance, not copied
  blindly. Never commits, pushes, or replies on GitHub — a human reviews the
  diff first. Use whenever the user says anything like "address feedback on PR
  123", "fix the review comments on #123", "handle PR feedback for 123", or
  gives a PR number and asks to act on its review comments.
argument-hint: "[pr <number>] [123|#123]"
---

# Skill: github-pr-feedback

Reads the conversation on an existing pull request, decides which feedback
warrants a code change, and makes those changes in the working tree.

**Hard constraints:**
- **Do not commit, stage, amend, push, or create branches.** Leave every change
  as an uncommitted working-tree edit for a human to review.
- **Do not post to GitHub** (no `gh pr comment`, `gh pr review`, replies, or
  resolving threads) unless the user explicitly asks in this conversation. Use
  only read-only `gh` calls (`gh pr view`, `gh pr diff`, `gh api` GETs and the
  GraphQL read query). Never `gh pr checkout`. **One exception:** stale
  Copilot threads (Step 2b) may be replied to and resolved, but only after the
  user says yes to that specific prompt, and only for the threads they approve.
- Address feedback on the PR's changes. Don't refactor unrelated code.
- If the repo has a test suite, add/update tests for your changes and run the
  suite (Step 4b). Don't add test infrastructure to repos that have none.
- Never edit `profile → protected.*` paths (vendored code, generated output)
  unless the feedback is explicitly a vendor upgrade — flag it instead.

---

## Arguments

- A PR number (`123`, `#123`). A PR URL is also accepted (its owner/repo then
  override the profile's). If none is given, ask — do not guess or use the
  current branch's PR silently.

---

## Step 0 — Resolve the repo

1. Load the repo's `.claude/roku-repo-profile.md` (see
   `~/.claude/skills/roku-shared/repo-profile.md` → "Loading the profile").
   Mention which profile you loaded.
2. Find the GitHub URL in the profile (section 2 "Git & GitHub", e.g.
   `github.repo_url`; if no such key, search the file for a
   `github.com/<owner>/<repo>` URL). Parse `owner/repo` from it.
3. Confirm `gh` is usable: `gh auth status`. If `gh` isn't installed or not
   authenticated, **stop** and tell the user to install it / run
   `gh auth login`.
4. Confirm `gh` resolves to the same repo: `gh repo view --json nameWithOwner,url`
   (run from the repo root). If it differs from the profile URL, tell the user
   and use the profile's `owner/repo` via `-R <owner>/<repo>` on every `gh`
   call. If the profile has no URL, use what `gh repo view` reports and suggest
   adding it to the profile as `github.repo_url`. If a PR URL was given, its
   owner/repo win.

---

## Step 1 — Fetch the PR with `gh`

All calls are read-only. Add `-R <owner>/<repo>` if Step 0 found a mismatch.

Save each fetch to a file in the scratchpad directory, then read the files
with the Read tool (or a `jq` field selection). **Never truncate `gh` output
with `head`, `tail`, or `-c N`**: reviews can be long and the newest review is
last, so truncation hides the latest findings. To shrink output, select fields
with `--jq`/`jq`, don't cut bytes.

```bash
D="<scratchpad>/pr<N>"; mkdir -p "$D"

# Metadata, reviews, and the general conversation
gh pr view <N> --json number,title,body,author,baseRefName,headRefName,headRefOid,state,isDraft,url,reviewDecision,reviews,comments,files > "$D/view.json"

# Inline review comments (path, line, diff_hunk, in_reply_to_id, body incl. ```suggestion blocks)
gh api --paginate repos/{owner}/{repo}/pulls/<N>/comments > "$D/inline.json"

# Diff for context
gh pr diff <N> > "$D/diff.patch"

# Every review body in full, oldest first (bot reviews hold findings that have no inline comment)
jq -r '.reviews[] | "== \(.author.login) \(.submittedAt) \(.state)\n\(.body)\n"' "$D/view.json"
```

**Review bodies carry findings that are not inline comments.** Bot reviewers
(e.g. Copilot) put sections such as "N open issues" and "N previously missed
issues" in the review body, sometimes with no inline comment or thread at all.
Read every review body in full and extract each listed item as a feedback item.
Cross-check the counts: if a review says "3 open issues" or "1 previously
missed issue", account for that many items (addressed, declined, or already
fixed in the current code). The review body can also link to a comment that the
inline-comments endpoint does not return.

Thread resolved/outdated state isn't in the REST output; fetch it with GraphQL
so you can skip threads that are already resolved:

```bash
gh api graphql -f query='
query($owner:String!,$repo:String!,$n:Int!){
  repository(owner:$owner,name:$repo){
    pullRequest(number:$n){
      reviewThreads(first:100){
        nodes{ id isResolved isOutdated path line
          comments(first:50){ nodes{ databaseId author{login} body } } } } } } }'   -F owner=<owner> -F repo=<repo> -F n=<N>
```

(If a PR has more than 100 threads, paginate with `pageInfo`/`after`.)

**Check the local branch.** Compare `git branch --show-current` with
`headRefName`. If they differ, **stop and tell the user** — do not run
`gh pr checkout`, switch branches, or stash over their work. Offer to proceed
read-only (a plan of changes, no edits). Also compare `git rev-parse HEAD` with
`headRefOid`; if local is behind, warn that reviewer line numbers/suggestions
may not apply and ask before proceeding.

Collect, for the PR:
- Metadata: title, body, author, base/head, state (open/draft/merged/closed).
- Every review body, inline comment, and general comment, in chronological
  order and grouped into threads.
- Any ```suggestion blocks, with the file/line they target.

If the PR is merged or closed, say so and ask whether to continue.

---

## Step 2 — Build the feedback list

Go through the conversation and extract discrete **feedback items**. For each:

- **ID** `F-1`, `F-2`, … in conversation order.
- **Source**: reviewer, comment type, and file:line if inline.
- **Request**: what is being asked, in your words.
- **Suggested change**: the reviewer's `suggestion` block or code snippet, if any.

Rules:
- Read whole threads. A later reply may withdraw, refine, or answer the
  original ask ("never mind", "fixed in abc123", author explaining why).
- Skip: resolved/outdated threads whose fix is already in the current code,
  praise, bot noise (CI, coverage), and pure questions with no implied change
  (list these as "Question — needs a human reply" instead).
- Merge duplicates raised by several reviewers into one item.
- Where reviewers conflict, don't pick silently — note the conflict and apply
  the option that best fits the code, or defer it if it's a judgment call.

---

## Step 3 — Evaluate each item

For each item, read the **current local code** around the target (the
reviewer's line numbers may be stale; locate by `diff_hunk` and content), then
decide:

| Decision | Meaning |
|----------|---------|
| ✅ **Address** | Feedback is valid and a change is warranted |
| 🟡 **Address differently** | The problem is real but the suggested fix is wrong, incomplete, or a better approach exists |
| ⬜ **Defer** | Needs a human decision (design trade-off, conflicting reviewers, ticket-scope question) |
| ❌ **Decline** | Feedback is incorrect, already handled, or out of scope — explain why |
| ❓ **Question** | No code change implied; needs a reply |

Assign a **confidence score (0–100%)** that your decision is right:

- **90–100%** — Unambiguous (clear bug, typo, explicit convention violation,
  verified against the code).
- **70–89%** — Likely right; minor ambiguity about intent or style.
- **50–69%** — Plausible but judgment-based. Apply only if the change is small
  and easily reverted; otherwise Defer.
- **< 50%** — Don't change code. Defer or Decline and say what you'd need to know.

Evaluation guidance:
- Treat suggested changes as **evidence of the problem and a starting point**,
  not a patch to paste. Understand the underlying issue, then fix it the way
  that fits the surrounding code (nearest-neighbour rule in
  `roku-shared/repo-profile.md`) and the repo's conventions in the profile
  (`conv.*`, `layout.*`). If your fix differs from the suggestion, say why.
- Check whether the suggestion would break something: other callers, observers,
  `invalid` guards, render-thread safety, SceneGraph interface fields. Grep for
  other uses before changing a signature or field.
- The same underlying issue may exist elsewhere in the PR's changes. Fix those
  occurrences too if they're in the PR's diff; mention (don't fix) ones outside it.
- Prefer the smallest change that fully resolves the concern.

---

## Step 3b — Stale Copilot threads (prompt the user)

Copilot normally auto-resolves its own review threads once the flagged code
changes. Some linger anyway. After evaluating (Step 3) and making changes
(Step 4), look for **stale Copilot threads**: threads from the GraphQL result
that are all of:

- `isResolved: false`, and
- the first comment's author is Copilot (login contains `copilot`, e.g.
  `copilot-pull-request-reviewer`, `Copilot`), and
- the concern is no longer live: `isOutdated: true`, **or** you verified the
  current code (including your Step 4 edits) already fixes it, **or** a later
  reply in the thread says it was fixed/withdrawn.

Don't count threads you ✅/🟡 addressed only in the working tree as stale until
the fix is pushed — Copilot can't re-evaluate uncommitted code. Only include
those if the fix is already in the PR head (`headRefOid`). Review-body-only
findings have no thread and can't be resolved; skip them.

If there are none, say nothing and move on. If there are any, **ask the user**
with `AskUserQuestion` (don't post anything beforehand). List each thread
(`path:line`, one-line gist, why it's stale) and offer:

- **Comment and resolve all** — reply on each stale thread, then resolve it
- **Let me pick** — follow up with a multi-select of the threads
- **Skip** — leave them alone (default if the user doesn't answer)

For each approved thread:

1. Reply with a short note saying why it's stale, e.g. "Addressed in
   `<short sha>` — <what changed>. Resolving as stale." or "Outdated — the
   flagged code no longer exists. Resolving as stale." Keep it factual, one or
   two sentences, no mention of this skill.
   ```bash
   gh api -X POST repos/{owner}/{repo}/pulls/<N>/comments/<first_comment_databaseId>/replies -f body='<note>'
   ```
2. Resolve the thread using its GraphQL `id`:
   ```bash
   gh api graphql -f query='mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{isResolved}}}' -F id=<threadId>
   ```
3. Confirm `isResolved: true` came back. If a call fails (permissions, rate
   limit), report it and continue with the rest.

Report what was commented/resolved, skipped, or failed in the Step 5 summary.

---

## Step 4 — Make the changes

For every ✅ and 🟡 item with confidence ≥ 70% (or 50–69% if small and easy to
revert):

1. Edit the files in the working tree.
2. Keep each change traceable to its feedback ID. Don't add `AGENT NOTE` or
   feedback-ID comments in code.

Then continue to Step 4b. Don't run `git add` or commit at any point.

---

## Step 4b — Tests (only if the repo has a test suite)

Decide from the profile → `test.framework` (section 6 "Tests & lint"); if the
profile is silent, check the repo for an obvious suite (test folder, test
config, a test script).

- **`none` / no suite found** → skip this step. Do **not** install a framework,
  scaffold test infrastructure, or write tests nothing can run. Say in the
  report that the repo has no test suite.
- **Suite present** → follow its conventions exactly, as
  `sdlc-06-roku-test-validator` does (Step 2 there; see also its
  `references/test-frameworks.md`):
  - Location, naming, and syntax come from `test.location`,
    `test.file_pattern`, and `test.helper_skill` (read that repo-local skill if
    one is named) plus 1–2 existing spec files nearest to the code you changed.
  - Do any `test.registration` step (e.g. adding a new source file to the
    framework's source globs) or the new tests won't run.

**Create or modify tests for the changes you made:**
1. If a test file already covers the changed code, **modify** it: update
   assertions the feedback changed, and add cases for the new/fixed behaviour.
2. Otherwise **create** a new spec for the changed unit.
3. Where a feedback item fixed a bug, add a regression test that fails
   without the fix. Cover the reviewer's concern, edge cases (e.g. `invalid`
   inputs), not just the happy path.
4. Only unit-test logic that can be tested without a device (pure functions,
   parsing, state transitions). Rendering, focus, and playback behaviour is
   not unit-testable — list it under "Manual checks" in the report instead.
5. Don't weaken or delete an existing test to make it pass. If a test breaks
   because the feedback intentionally changed behaviour, update it and say so
   in the report; if you're unsure the behaviour change is intended, treat it
   as a failure.

**Run the suite** with `test.command` (run the whole suite, not just the new
tests, to catch regressions):
- All green → record the pass count.
- Failure caused by your change → fix the code or test and re-run. Retry up
  to 3 times.
- Still failing, or the failure predates your change (confirm by checking
  whether it touches code you didn't edit) → don't paper over it. Revert that
  feedback item's change if it's the cause, mark the item ⬜ Deferred, and
  report the failing output.
- The suite can't run (missing tooling, environment) → say exactly why and
  that the changes are unvalidated. Never claim tests passed when they
  didn't run.

Also run lint / build if the profile configures them (`build.*`, lint rows)
and they have no side effects listed in `build.side_effects`. Otherwise skip
and say so. Never leave build-rewritten files (config, manifest) modified.

Finally run `git status` / `git diff --stat` to confirm only the intended
files changed (source and test files). **Do not `git add` or commit.**

---

## Step 5 — Report

Print a concise summary to chat (no file is written unless the user asks):

```
## PR #<N> feedback — <title>
Repo: <owner>/<repo> · Branch: <head> · Profile: <repo>

Addressed: N · Addressed differently: N · Deferred: N · Declined: N · Questions: N

| ID | Reviewer | Location | Decision | Confidence | Change |
|----|----------|----------|----------|------------|--------|
| F-1 | @name | path:line | ✅ Address | 95% | <what changed, 1 line> |
| F-2 | @name | path:line | 🟡 Differently | 80% | <what + why it differs from the suggestion> |
| F-3 | @name | path:line | ❌ Decline | 85% | <reason> |

### Needs a human
- F-4 (⬜ Defer, 55%): <the decision to be made and the options>
- F-5 (❓ Question): <suggested reply to the reviewer>

### Stale Copilot threads
<none | commented + resolved: path:line, … | skipped by user | failed: path:line — why>

### Files modified (uncommitted)
- path — F-1, F-2

### Tests
Suite: <framework | none in this repo>
Created/modified: <test files, and which feedback IDs they cover>
Result: <command run — N passed, N failed | could not run: why>
Manual checks (not unit-testable): <list | none>

Other verification (lint/build): <what was run and result | not run, and why>

### Suggested commit message
<fewer than 10 words, describing the changes actually made>

Nothing has been committed or pushed. Review with `git diff`.
```

**Commit message rules:**
- **Fewer than 10 words** (9 or fewer), one line, imperative mood
  (e.g. `Guard invalid response and add regression test`).
- It describes the changes **actually made** in the working tree (code and
  tests), not the reviewer's feedback, the PR title, or items you deferred or
  declined. Follow the repo's `git.commit_style` from the profile if it sets a
  prefix format, but the whole message, prefix included, stays under 10 words.
- It is only a suggestion for the human to use. **Never run `git commit`.**
- If no changes were made, write `No changes made` instead.

Order the table by file, then line, or by ID — whichever reads clearest. Be
honest about anything you couldn't verify or only partially addressed.

---

## Error handling

| Situation | Action |
|-----------|--------|
| No PR number | Ask for one. |
| `gh` not installed or not authenticated | Stop; tell the user to install it / run `gh auth login`. |
| `gh repo view` disagrees with the profile URL | Tell the user; use the profile's repo via `-R`. |
| No GitHub URL in profile and `gh repo view` fails | Ask the user for the repo. |
| `gh api` rate-limited or 403 on a private repo | Report it; ask the user to check `gh auth status` scopes (`repo`). |
| Local branch ≠ PR head branch | Stop; ask the user to check it out. Never switch branches. |
| Local branch is behind the PR head | Warn; reviewer line numbers/suggestions may not apply. Ask before proceeding. |
| PR not found | Confirm the number and repo with the user. |
| No actionable feedback | Report that, listing any open questions. Make no changes. |
| Feedback targets a protected/vendored path | Don't edit; list under "Needs a human". |
| Test suite fails after your change | Fix and re-run (max 3 tries); if unresolved, revert that item's change, mark it Deferred, and report the output. |
| A change fails lint/build | Fix if the cause is yours; otherwise revert that item's change and report it as Deferred. |
