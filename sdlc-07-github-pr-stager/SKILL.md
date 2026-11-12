---
name: sdlc-07-github-pr-stager
description: >
  Phase 7 of the Roku ticket-to-PR SDLC. Takes the validated, human-approved
  branch from sdlc-06-roku-test-validator and stages a GitHub pull request — writing
  the final PR description, pushing the branch, opening the PR as a draft
  against develop, applying labels, assigning reviewers from CODEOWNERS
  (with ticket overrides), and updating the originating Jira ticket to
  "In Review" with a comment linking the PR. Use this skill whenever the
  user approves a Phase 6 validation report and says anything like "stage
  the PR", "open the PR", "start Phase 7", "proceed to PR", or "LGTM"
  after a validation review. Always runs after sdlc-06-roku-test-validator. This
  is the final phase — the pipeline ends here with a human-ready draft PR.
---

# Skill: sdlc-07-github-pr-stager

Phase 7 of the Roku Ticket-to-PR SDLC. The final phase. Takes a clean,
validated feature branch and produces a staged GitHub draft PR with a complete
description, correct reviewers, labels, and a linked, status-updated Jira ticket.

**Pipeline position:** Phase 7 of 7 → receives approved validation report → produces draft PR

**Defaults:**
- PR state: **draft** (team removes draft when satisfied)
- PR target: **develop** (Gitflow — never targets main directly)
- Reviewers: **CODEOWNERS only** — no automatic assignment from ticket content
- Jira: **post comment with PR link** only — no status transition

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

From deviations (if exists): all AGENT NOTE entries to surface in the PR.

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

Use the canonical PR description format in `references/pr-description-template.md`.

### Filling each section:

**Title:**
```
[{TICKET-ID}] [Ticket summary — copied verbatim from spec]
```
Keep it under 72 characters where possible.

**What changed:**
Write a tight, concrete bullet list — one bullet per file or logical change
group. Not a prose paragraph. Each bullet should complete the sentence
"This PR...":
```
- Adds `components/cells/ContentCell.xml` — new grid cell component with
  title, thumbnail, and duration fields
- Adds `source/ContentCellLogic.brs` — observer handlers for content and
  focus state fields
- Edits `components/screens/HomeScreen.xml` — wires ContentCell into the
  existing MarkupGrid
- Edits `source/HomeScreenLogic.brs` — adds FetchContentTask creation and
  result observer
- Adds `components/FetchContentTask.xml` + `source/FetchContentTask.brs` —
  async content API fetch Task node
```

**Why:**
Pull the motivation directly from the Jira ticket description. Summarise in
2–3 sentences — do not reproduce the full ticket. Focus on the user/business
reason, not the technical implementation.

**Test plan — Automated:**
List each roca test case from the validation report with its AC coverage:
```
- TEST-1 (covers AC-1): onContentChange sets title and thumbnail from content AA
- TEST-2 (covers AC-1): onContentChange guard returns early for invalid content
- TEST-3 (covers AC-2): FetchContentTask populates result field on success
- TEST-4 (covers AC-2): FetchContentTask sets error field on parse failure
- TEST-5 (covers AC-3): onContentChange guard handles empty content AA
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
2. AGENT NOTEs from deviations file (what differed from the plan and why)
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
Look for the CODEOWNERS file at one of these standard locations:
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
| PR touches `source/main.brs` | `high-risk` |
| PR touches `manifest` | `manifest-change` |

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
base:      develop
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

Branch: [branch-name] → develop
Status: Draft — awaiting team review

Validation: [N] roca tests passing | [N] lint warnings | Package build ✅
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
configured and no ticket override exists, flag this explicitly — a PR with no
reviewers should not go live.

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

**Branch:**   [branch-name] → develop
**State:**    Draft
**Reviewers:** [GitHub usernames]
**Labels:**   [labels]

**Jira:**
  Comment: posted with PR link (no status transition — managed manually)

**Reviewers assigned from CODEOWNERS:**

**What's next:**
  1. Review the PR description and diff: [PR URL]
  2. Verify the manual QA items on a Roku device after merging
  3. Remove draft status when you're happy with the review
  4. Team reviews and approves → squash merge into develop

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
| Jira MCP transition fails | Note the failure. Continue with PR staging — a Jira state issue should not block the GitHub PR from being created. |
| Label doesn't exist in repo | Note the missing label in staging summary. Do not create labels autonomously. |
| PR already exists for this branch | Report the existing PR URL. Ask human whether to update the existing PR description or close and re-open. |

---

## Reference files

- `references/pr-description-template.md` — Canonical PR description format (read during Step 2)
- `references/github-mcp-notes.md` — GitHub MCP usage notes and common failure modes (read during Step 5)
