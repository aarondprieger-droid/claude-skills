---
name: sdlc-07-github-pr-stager
description: >
  Phase 7 of the Roku ticket-to-PR SDLC. Takes the validated, human-approved
  branch from sdlc-06-roku-test-validator and stages a GitHub pull request — writing
  the final PR description (in the repo's own PR template when it has one),
  pushing the branch, opening the PR as a draft against the repo's PR base
  branch from its .claude/roku-repo-profile.md (e.g. main in cbs-roku,
  staging in video-roku), applying labels, assigning reviewers from
  CODEOWNERS when the repo has one, and commenting on the originating Jira
  ticket with the PR link (no status transition). Use this skill whenever the
  user approves a Phase 6 validation report and says anything like "stage
  the PR", "open the PR", "start Phase 7", "proceed to PR", or approves Checkpoint 6 (validation report) with "LGTM" / "approved". A bare
  approval routes here only when the most recent checkpoint presented in
  the conversation was Checkpoint 6; otherwise see the routing table in
  sdlc-08-checkpoint-gate. Always runs after sdlc-06-roku-test-validator. This
  is the final phase — the pipeline ends here with a human-ready draft PR.
---

# Skill: sdlc-07-github-pr-stager

Phase 7 of the Roku Ticket-to-PR SDLC. The final phase. Takes a clean,
validated feature branch and produces a staged GitHub draft PR with a complete
description, CODEOWNERS reviewers (where the repo has CODEOWNERS), labels, and
a comment on the Jira ticket linking the PR. The ticket's status is not changed.

**Pipeline position:** Phase 7 of 7 → receives approved validation report → produces draft PR

**Defaults:**
- PR state: **draft** (team removes draft when satisfied)
- PR target: **`profile → git.pr_base`** (cbs-roku `main`, video-roku
  `staging`). It may differ from the GitHub default branch (video-roku's is
  still `develop`), so never rely on GitHub's default.
- PR body: **the repo's template** (`profile → github.pr_template`) if it
  has one, otherwise `references/pr-description-template.md`
- Reviewers: **CODEOWNERS only**, if the repo has one (`github.codeowners`).
  No automatic assignment from ticket content.
- Jira: **post comment with PR link** only — no status transition

**Repo profile:** load it before Step 0 (`~/.claude/skills/roku-shared/repo-profile.md`
→ "Loading the profile"). Sections 2 (Git & GitHub) and 8 (Protected paths)
drive this phase.

---

## Step 0 — Load all artifacts

This phase synthesises everything produced in Phases 1–6. Resolve
`{EFFORT-DIR}` per `sdlc-08-checkpoint-gate` → "Shared pipeline conventions",
then load all of these before doing anything:

```
{EFFORT-DIR}/spec.md              ← requirements, metadata, AC
{EFFORT-DIR}/plan.md              ← file plan, PR description skeleton, branch name
{EFFORT-DIR}/review-report.md     ← deferred review findings, runtime-only ACs
{EFFORT-DIR}/validation-report.md  ← test results, manual QA items
{EFFORT-DIR}/manual-test-cases.md  ← Phase 5 on-device cases, priority order, sign-off list
{EFFORT-DIR}/deviations.md   ← any plan deviations (may not exist)
```

From the spec, extract: ticket ID, ticket URL, ticket type, priority, summary,
linked tickets, assignee, reporter.

From the plan, extract: branch name and base branch (the **Branch** section),
PR description skeleton, files changed list, test plan section, assumptions &
deviations section. If the plan has no Branch section, use
`git branch --show-current` and confirm it with the human before pushing —
pushing the wrong branch is visible to the whole team.

From the review report, extract: overall status (must be 🟢 or 🟡 — never
proceed if 🔴), deferred findings (with reasons), runtime-only ACs.

From the validation report, extract: overall status (must be 🟢 or 🟡 — never
proceed if 🔴), test pass count, manual QA items.

From deviations (if exists): every deviation entry, to surface in the PR.

If the validation report status is 🔴 BLOCKED, stop immediately:
"The validation report shows a blocked status. Phase 6 must be re-run and
approved before staging the PR."

If the review report is missing or 🔴 BLOCKED, stop the same way and direct
the human back to Phase 4.

---

## Step 1 — Confirm the branch is pushed

Before opening a PR, the branch must exist on the remote.

```bash
git branch --show-current                 # must equal the plan's branch
git status                                # confirm clean working tree
git log --oneline origin/[base]..HEAD     # list commits ahead of the base
git push -u origin [branch-name]          # push if not already pushed
```

Verify the push succeeded. If it fails (authentication error, remote rejected),
report the error to the human and wait for resolution. Do not attempt to work
around push failures.

Confirm:
- Branch exists on `origin`
- All commits from Phases 3–6 are included (code + review fixes + test files —
  the effort-folder reports are not committed)
- Working tree is clean (no uncommitted changes)

If there are uncommitted changes, stop and list them. Ask the human whether to
commit them before proceeding.

---

## Step 2 — Write the final PR description

The plan contains a PR description skeleton with placeholder sections. Fill
every placeholder now using the full artifact context.

**Which format:**
- **Repo has a PR template** (`profile → github.pr_template`, e.g. cbs-roku's
  `.github/pull_request_template.md`): use its headings, in its order, and
  put the content below into them. Teammates review against the template
  they know. Map content by meaning: "What changed" + "Why" go under the
  template's description heading, the Jira link under its tickets heading,
  the test plan under its "How to Test" heading (keeping any per-login-state
  structure it has). Leave screenshot sections as the template's placeholder
  text and tell the human they need adding. Assumptions and deviations go at
  the end under an extra `## Assumptions & deviations` heading, since
  reviewers need them even if the template has no slot.
- **No repo template:** use `references/pr-description-template.md`.

### Filling each section:

**Title:** in `profile → git.commit_style`, because with squash merges
(cbs-roku) the PR title becomes the commit on the base branch:
```
<type>(<TICKET-ID>): <summary in imperative mood>
```
`<type>` follows the ticket (`feat` / `fix` / `chore`). Keep it under 72
characters where possible.

**What changed:**
Write a tight, concrete bullet list — one bullet per file or logical change
group. Not a prose paragraph. Each bullet should complete the sentence
"This PR...":
```
- Adds `components/views/widgets/grids/tiles/pregameTile.xml` + `.brs` — new
  carousel tile showing the pre-game label and countdown
- Edits `components/views/screens/browseScreen.brs` — observes the tile's
  selection and routes to the pre-game flow
- Edits `components/tasks/content/loadCarouselPageTask.brs` — maps the new
  `pregameStart` API field onto the carousel model
```
(cbs-roku paths shown; use the real paths from the change set.)

**Why:**
Pull the motivation directly from the Jira ticket description. Summarise in
2–3 sentences — do not reproduce the full ticket. Focus on the user/business
reason, not the technical implementation.

**Test plan — Automated:**
Take this from the validation report. What it says depends on the repo's mode:
- **Test + build** (e.g. video-roku): list each unit test with its AC
  coverage, plus the build result.
  ```
  - TEST-1 (covers AC-1): HeliosSignIn parses the activation code from the response
  - TEST-2 (covers AC-2): polling stops after the success status
  - Build: `sideload.sh` (qa / sports) ✅
  ```
- **Build only** (e.g. cbs-roku): say so plainly. Don't imply test coverage
  that doesn't exist.
  ```
  - No automated test framework in this repo; channel build verified (`make build` ✅).
    All ACs are covered by the manual cases below.
  ```

**Test plan — Manual QA:**
Copy every manual QA item from the validation report verbatim, and link
`manual-test-cases.md` (Phase 5) with its priority-order list and unchecked
sign-off items. These are on-device verification steps the reviewer should
run after merging:
```
- Sideload build, navigate to home screen, confirm ContentCell renders
  thumbnail at correct 320×180 aspect ratio without letterboxing
- Confirm focus ring appears on first ContentCell on channel launch
```

**Assumptions & deviations:**
Three sub-sections:
1. Resolved open questions from the spec (what was assumed and why)
2. Entries from `deviations.md` (what differed from the plan and why)
3. Deferred code-review findings from the review report (finding, reason,
   follow-up ticket) — reviewers should know what was knowingly left open

If none exist, write "None."

**Linked ticket:**
```
Resolves [TICKET-ID]: [full Jira ticket URL]
```

Use "Resolves" only if the ticket will close automatically on merge. Use
"Relates to" if it's a sub-task or partial implementation.

---

## Step 3 — Determine reviewers

Reviewers are assigned from CODEOWNERS only. Ticket content (assignee,
mentions) is not used for reviewer assignment.

### 3a. Read CODEOWNERS
If `profile → github.codeowners` is `none` (true of both known repos today),
skip to the "not configured" case below. Otherwise look for the file at the
profile's path, or at one of these standard locations:
```
CODEOWNERS
.github/CODEOWNERS
docs/CODEOWNERS
```

Match each changed file path against the CODEOWNERS patterns. Collect all
matched owners — these are the reviewers. If multiple patterns match the same
file, all matched owners are included (GitHub's standard behaviour).

If CODEOWNERS does not exist, note "CODEOWNERS not configured" in the staging
summary and assign no reviewers automatically. Flag that manual reviewer
assignment is needed before the PR can go live.

### 3b. Resolve GitHub usernames
CODEOWNERS entries are already GitHub usernames (`@username`). Strip the `@`
prefix before passing to the GitHub MCP `reviewers` array.

If any CODEOWNERS entry is a team handle (`@org/team-name`) rather than an
individual username, include it as-is — the GitHub API accepts team slugs in
the reviewers field for repos where team review is configured.

---

## Step 4 — Determine labels

Apply labels based on ticket type (from the spec) and content of the PR:

| Condition | Label to apply |
|-----------|---------------|
| Ticket type = `feature` | `feature` |
| Ticket type = `bug` | `bug` |
| Ticket type = `refactor` | `refactor` |
| Ticket type = `chore` | `chore` |
| Ticket type = `spike` | `spike` |
| Validation report has lint warnings | `needs-lint-review` |
| Validation report has manual QA items | `needs-device-qa` |
| Review report has deferred findings | `needs-review-followup` |
| PR touches any `profile → protected.high_risk` path (e.g. `source/main.brs`, the scene, base classes, config sources) | `high-risk` |
| PR touches `manifest` or `manifest_template` | `manifest-change` |

Apply all labels that match. Do not invent labels not in this table — if a
needed label doesn't exist in the repo, note it in the staging summary and
suggest the human create it.

---

## Step 5 — Open the draft PR via GitHub MCP

Use the GitHub MCP connector to create the pull request:

```
title:     [constructed in Step 2]
body:      [full PR description from Step 2]
head:      [branch-name]
base:      [profile → git.pr_base]
draft:     true
reviewers: [GitHub usernames from Step 3]
labels:    [labels from Step 4]
```

Confirm the PR was created successfully and capture:
- PR number (e.g. #47)
- PR URL (e.g. https://github.com/org/repo/pull/47)

If the MCP call fails, report the exact error. Do not retry silently.
Common failure modes and their fixes are in `references/github-mcp-notes.md`.

---

## Step 6 — Update Jira

With the PR URL confirmed, post one comment on the Jira ticket via the
Atlassian MCP. No status transition is made — the ticket status is managed
manually by the team.

```
POST /rest/api/3/issue/[TICKET-ID]/comment

🔀 Pull request staged for review:

PR #[N]: [PR title]
[PR URL]

Branch: [branch-name] → [base]
Status: Draft — awaiting team review

Validation: [N unit tests passing | no test framework in this repo] | Build ✅
Manual QA: [N] items to verify on device after merge (see PR description)
```

If the Atlassian MCP call fails, note the failure in the staging summary
but do not block — the GitHub PR is already live. Ask the human to post
the comment manually if needed.

---

## Step 7 — Final self-review of the PR

Before presenting Checkpoint 7, do a final review of the staged PR:

**Description completeness:** Every section is filled. No placeholder text
remains. "What changed" has one bullet per logical file group.

**Reviewer coverage:** At least one reviewer assigned. If CODEOWNERS is not
configured (so none were assigned), flag this explicitly — a PR with no
reviewers should not leave draft until the human adds them.

**Label accuracy:** Labels match the ticket type and PR content. No missing
high-risk or manifest-change labels.

**Draft status confirmed:** PR is draft. It will not be merged until a human
promotes it.

**Jira comment posted:** Comment with PR link is on the ticket.

---

## Step 8 — Present Checkpoint 7 (final)

```
## Checkpoint 7 — PR staged ✅

The draft PR is live for [TICKET-ID].

**PR:**       #[N] — [PR title]
             [PR URL]

**Branch:**   [branch-name] → [base]
**State:**    Draft
**Reviewers:** [GitHub usernames from CODEOWNERS | "none — CODEOWNERS not configured; add reviewers manually"]
**Labels:**   [labels]

**Jira:**
  Comment: posted with PR link (no status transition — managed manually)

**What's next:**
  1. Review the PR description and diff: [PR URL]
  2. Verify the manual QA items on a Roku device after merging
  3. Remove draft status when you're happy with the review
  4. Team reviews and approves → merge into [base] (`profile → git.merge_style`)

The SDLC pipeline for [TICKET-ID] is complete. 🎉

To start a new ticket, share the next Jira ticket ID or paste the ticket content.
```

This is the end of the pipeline. No further approval is needed — the
checkpoint is informational. The human's next action is to review the PR
on GitHub and promote it from draft when ready.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Validation report is 🔴 BLOCKED | Refuse to proceed. Direct human back to Phase 6. |
| Review report is missing or 🔴 BLOCKED | Refuse to proceed. Direct human back to Phase 4. |
| `git push` fails | Report error. Wait for human to resolve. Do not retry. |
| GitHub MCP unavailable | Report error. Provide the PR creation details (title, body, branch) so the human can open it manually. |
| CODEOWNERS file missing | Note it. Assign no reviewers automatically. Flag in staging summary that manual reviewer assignment is needed. |
| Reviewer name cannot be resolved to GitHub username | List the unresolved names. Ask human to supply GitHub usernames before proceeding. |
| Jira comment fails to post | Note the failure in the staging summary and give the human the comment text to post manually. Don't block — the GitHub PR already exists. |
| Label doesn't exist in repo | Note the missing label in staging summary. Do not create labels autonomously. |
| PR already exists for this branch | Report the existing PR URL. Ask human whether to update the existing PR description or close and re-open. |

---

## Reference files

- `references/pr-description-template.md` — Canonical PR description format (read during Step 2)
- `references/github-mcp-notes.md` — GitHub MCP usage notes and common failure modes (read during Step 5)
