---
name: github-pr-review
description: >
  Review a GitHub pull request by number. Fetches the PR (metadata, diff, and full file contents at the PR head) with `gh`, reads the ticket key from the PR's "Tickets & Epics" section and title scope, pulls the ticket, comments, and linked Confluence docs via the Jira/Atlassian MCP, locates local ticket artifacts (spec.md / plan.md / deviations.md) if they exist, traces the change against the ticket's acceptance criteria, and runs the same five-axis quality review (correctness, readability, architecture, security, performance) tuned for BrightScript + SceneGraph that sdlc-04-roku-code-reviewer uses. Produces a review report with severity-ranked findings. Use whenever the user says anything like "review PR #123", "review pull request 123", "code review PR 123", or gives a PR number/URL and asks for a review. Read-only by default: never edits code, pushes, or posts to GitHub without explicit approval.
---

# Skill: github-pr-review

Reviews an existing GitHub pull request — typically a teammate's — using the same methodology as `sdlc-04-roku-code-reviewer` (SDLC Phase 4), but sourced from a PR number instead of the local working tree.

**Review methodology:** `../sdlc-04-roku-code-reviewer/04-code-review-and-quality.md` (vendored five-axis review). The Roku-specific application rules come from `../sdlc-04-roku-code-reviewer/SKILL.md` → "How to apply the five-axis review to Roku" and "Severity rules". This file defines how they are applied to a PR; where they differ, this file wins.

**Finding severities:**
- 🔴 **Critical** → must be fixed before merge
- 🟠 **Required** → should be fixed before merge unless the author justifies it
- 🟡 **Optional / Consider** → suggestion
- ⚪ **Nit / FYI** → informational

**Hard constraints:**
- **Read-only with respect to code and GitHub.** The only file this skill writes is the review report (Step 5), plus read-only git refs from `git fetch`. Do not check out the PR over the user's working tree, edit source files, commit, push, approve, request changes, or comment on GitHub unless the user explicitly asks in this conversation. The user's local branch may have uncommitted work — leave it alone.
- **Nothing is posted to GitHub without explicit approval of the exact payload** (Step 6). Review comments are public and effectively permanent.
- Review the PR's changes only. Pre-existing issues in untouched lines are out of scope (at most an FYI under "Recommended follow-up").
- Every finding cites `path:line` **at the PR head**, so it maps directly to a line in the GitHub "Files changed" view.

---

## Arguments

- A PR number (`123`, `#123`) or PR URL. If none is given, ask the user for one — do not guess, and do not fall back to the current branch's PR silently.

---

## Step 0 — Fetch the PR

First verify the GitHub CLI is usable. Do not draft a review before this passes:

```bash
gh --version        # not found → stop; point the user to https://cli.github.com/
                    #   (macOS: brew install gh · Windows: winget install GitHub.cli)
gh auth status      # not authenticated → stop; tell the user to run `gh auth login`
```

Then fetch the PR:

```bash
gh pr view <N> --json number,title,body,author,baseRefName,headRefName,headRefOid,state,isDraft,additions,deletions,changedFiles,files,commits,labels,url,reviewDecision
gh pr diff <N>
```

Then fetch the PR head into a local ref **without touching the working tree**:

```bash
git fetch origin pull/<N>/head:refs/remotes/origin/pr/<N>
git fetch origin <baseRefName>
```

Use these to read full files and compute the change set:

```bash
git diff --stat origin/<baseRefName>...origin/pr/<N>
git show origin/pr/<N>:<path>          # full file at PR head
git show origin/<baseRefName>:<path>   # full file at base (for context / dead-code checks)
```

Notes:
- If the PR is from a fork and `pull/<N>/head` can't be fetched, fall back to `gh pr diff <N>` plus `gh api repos/{owner}/{repo}/contents/<path>?ref=<headRefOid>` for full files.
- If the PR is closed/merged, review it anyway but state that in the report.
- If the PR is a draft, note it — the author may know it's incomplete.
- If `gh` is not authenticated, stop and tell the user to run `gh auth login`.

---

## Step 1 — Load context

### 1-pre. Repo profile

Load the repo's `.claude/roku-repo-profile.md` (see `~/.claude/skills/roku-shared/repo-profile.md` → "Loading the profile"). It gives this repo's house style (`layout.*`, `conv.*`), protected paths, effort root, and test framework. Readability findings are judged against these and the surrounding code, never against a generic Roku layout. If there's no profile, don't block the review: use the surrounding code as the style reference, and suggest creating a profile at the end.

### 1a. Identify the ticket and pull it from Jira

#### Ticket conventions to expect

- **PR description:** always has a `## Tickets & Epics:` heading listing the ticket, e.g. `CBSENTAPPS-1274|` (the trailing `|` is a template artifact; also accept a Markdown/Jira link or several keys, and treat epics listed there as epics). This is the **primary source of the ticket key**.
- **PR title:** carries the ticket number in parentheses after the conventional-commit type, usually *without* the project prefix, e.g. `chore(1274): Implement Helios sign-in status…`. Resolve a bare number to a full key using the project prefix from the description's key (or `profile`, else the repo's usual project, e.g. `CBSENTAPPS`).

Extraction order: `Tickets & Epics` section → PR title → branch name (`chore/1274/...`) → commit messages. Collect all candidates, then run the **PR metadata check** below.

#### PR metadata check (report findings, don't block)

| Condition | Severity |
|-----------|----------|
| No `Tickets & Epics` heading, or it contains no ticket key | Required |
| Title has no `(ticket)` scope | Optional |
| Title ticket number ≠ the key in `Tickets & Epics` | Required (ask which is right) |
| Key in the PR doesn't exist in Jira (typo) | Required |

#### Fetch from Jira (preferred source)

The Atlassian MCP tools are deferred: load them first with ToolSearch, e.g. `select:mcp__claude_ai_Atlassian_MCP__getAccessibleAtlassianResources,mcp__claude_ai_Atlassian_MCP__getJiraIssue,mcp__claude_ai_Atlassian_MCP__listJiraIssueComments,mcp__claude_ai_Atlassian_MCP__searchConfluence,mcp__claude_ai_Atlassian_MCP__getConfluenceContent`.

1. `getAccessibleAtlassianResources` once → `cloudId`.
2. `getJiraIssue` for the ticket key. Capture summary, description, acceptance criteria (also check custom fields; request `view: full` if the AC isn't in the compact view), type, status, parent epic, labels, and linked issues.
3. If there's an epic, `getJiraIssue` it for broader context (goal, scope). Do not review against sibling stories' scope.
4. `listJiraIssueComments` — look for clarifications or scope changes made after the description was written; treat them as amendments to the ACs.
5. Follow documentation links in the ticket (Confluence pages, designs, specs): `getConfluenceContent` for Confluence URLs, or `searchConfluence` on the ticket key/title if none are linked. Use these as requirement context (UX behaviour, API contracts, edge cases). Non-Confluence links (Figma, etc.) are listed in the report as "not reviewed" rather than fetched.
6. Derive a numbered AC list from the above (the ticket's own AC wording wins; Confluence docs fill gaps). Record each AC's source (`ticket`, `comment`, `confluence:<page>`).

If the Jira MCP is unavailable or unauthorized, or the ticket can't be read: don't block. Tell the user (Atlassian connector needs authorization), then fall back to local artifacts below, then to the PR description.

If a local `ticket.md`/`spec.md` also exists, compare it to the live ticket and flag drift (ACs changed in Jira since the spec was approved) as Required; review against the **live** ticket, since it is the source of truth.

#### Local ticket artifacts

Look for matching artifacts under `profile → effort.root` (and any `effort.legacy_roots`). They are nested by epic and story, for example:

```
<effort.root>/epic-1223-ent-pregame/story-1627-6_Transition_to_DAI_stream/
  ticket.md        ← original ticket text
  spec.md          ← AC assertions (ground truth)
  plan.md          ← file plan, no-touch list, conventions
  deviations.md    ← plan deviations (may not exist)
```

Search with a glob like `.agent/efforts/**/*<ticket-key>*` (plus any legacy roots such as `.vscode/efforts/`). Also check the PR head itself (`git show origin/pr/<N>:.agent/efforts/...`) in case the artifacts were added in the PR.

Choose the mode (best available wins):

- **Jira + plan/spec artifacts** → full trace in Step 3 (AC from live Jira, scope and deviations from `plan.md` / `deviations.md`).
- **Jira only** → trace ACs from Jira/Confluence; scope check is limited to "does the diff do what the ticket asks, and nothing else".
- **Local artifacts only** (Jira unavailable) → as before: `spec.md` or `ticket.md` ACs; skip the plan-based scope check without `plan.md`.
- **Nothing found** → derive intent from the PR title/body and commit messages. Skip Step 3 except for a lightweight "does the diff do what the PR description claims, and nothing else" check. Say so in the report.

Never block the review on missing Jira access or artifacts — just state which mode was used.

### 1b. Roku checklists

Load:
- `../sdlc-04-roku-code-reviewer/04-code-review-and-quality.md`
- `../sdlc-04-roku-code-reviewer/SKILL.md` (the Step 3 Roku checks and severity rules)
- `../sdlc-03-roku-code-generator/03-common-mistakes.md`
- `../sdlc-03-roku-code-generator/03-code-generation-rules.md`

---

## Step 2 — Read the change set

For every changed file, read the **full file at the PR head**, not just the hunks — context around a hunk is where observer leaks, missing guards, and scope bugs hide. For edited files, compare against the base version where it matters (removed guards, renamed fields, callers of changed functions).

When a function signature, interface field, or `m.global` field is changed or removed, grep the PR head for other callers/observers:

```bash
git grep -n "<symbol>" origin/pr/<N> -- '*.brs' '*.xml'
```

Ignore pure noise files when assessing scope (lockfiles, generated output), but do flag changes to `manifest` and the repo's config sources (`profile → conv.config_access`: `config.json` / `stage.json` in cbs-roku; `env_*/configs/`, `env_*/manifest`, `manifest_template`, `build/buildconfig.json` in video-roku). These are frequently committed by accident, especially files a local build rewrites (`profile → build.side_effects`), and are at least Required unless the PR clearly intends them. Edits inside `profile → protected.vendored` are Critical unless the PR is explicitly a vendor upgrade.

---

## Step 3 — Trace the PR against the ticket

Skip or reduce per the mode chosen in Step 1a.

### 3a. AC traceability

For every AC, locate the code that satisfies it:

| Status | Meaning | Severity if not ✅ |
|--------|---------|--------------------|
| ✅ Met | Code clearly implements the full GIVEN/WHEN/THEN | — |
| 🟠 Partial | Some branches of the AC are handled, others aren't | Required |
| 🔴 Missing | No code implements this AC | Critical |
| ⬜ Runtime-only | Correct-looking code exists, but only on-device behaviour can prove it (focus, rendering, playback) | FYI — list as a manual test to run |

Cite `path:line` for every ✅ and 🟠.

### 3b. Scope check (requires plan.md)

| Finding | Severity |
|---------|----------|
| A no-touch file was modified | Critical |
| A changed file is not in the plan and has no deviation entry | Required |
| A planned CREATE / EDIT / DELETE has no corresponding change | Required |
| Behaviour added that no AC or requirement asks for | Required (scope creep) |

Without a plan, only flag clearly unrelated changes (e.g. a pregame PR that also reworks unrelated tracking code) as Required, and accidental config/debug changes per Step 2.

### 3c. Deviation audit

For each `deviations.md` entry and each `AGENT NOTE:` comment in the diff, judge **Justified** or **Unjustified** (Required). Flag leftover `AGENT NOTE:` comments, `stop` statements, and debug `print` spam as at least Optional.

---

## Step 4 — Five-axis quality review

Walk every changed file through the five axes in `04-code-review-and-quality.md` (its "Review the Implementation" step), applying the BrightScript / SceneGraph translations from `../sdlc-04-roku-code-reviewer/SKILL.md` → "How to apply the five-axis review to Roku" (correctness, readability, architecture, security, performance checks). Measure readability against the conventions in `plan.md` if present, otherwise against the profile and the surrounding code in the repo. House-style differences are Optional or Nit, not Required.

If the PR includes tests (e.g. Rooibos `*.spec.bs` under `tests/source/` in video-roku; see `profile → test.*`), review the tests first per the methodology, including any `test.registration` step such as a new source file missing from `brighttest.json` `sourceGlobs`. If it has none, don't penalise that on its own — note untested logic-heavy code as Optional.

Run every item in `03-common-mistakes.md` against the diff — any hit is at least Required.

### Severity floors

| Always Critical | Always at least Required |
|-----------------|--------------------------|
| Missing AC (3a) | Partial AC (3a) |
| No-touch file modified (3b) | Out-of-scope change (3b) |
| Blocking I/O on the render thread | Unjustified deviation (3c) |
| Crash path: unguarded `invalid` dereference reachable from normal use | Any `03-common-mistakes.md` hit |
| Secret or PII written to logs | Observer or timer leak |
| | Accidental config / environment change (Step 2) |

**Lead with what matters.** A few high-conviction findings beat a long list of nits. Before reporting a finding, verify it against the full file at the PR head — drop anything you can't substantiate.

---

## Step 5 — Produce the review report

Number findings `R-1`, `R-2`, … in severity order. Save to:

```
<profile → effort.root>/pr-reviews/PR-<N>-review.md
```

Use this structure:

```markdown
# PR Review: #<N> — <PR title>

**PR:** <url>
**Author:** <author> · **Base:** <base> ← **Head:** <head> (`<short sha>`)
**State:** Open | Draft | Merged | Closed
**Date reviewed:** <YYYY-MM-DD>
**Ticket:** <KEY> — <Jira summary> (<status>) · Epic: <EPIC-KEY or none>
**Ticket context:** Jira + artifacts | Jira only | Local artifacts only | PR description only — <sources used: Jira key, Confluence pages, local paths>
**PR metadata:** ✅ Tickets & Epics present, title scope matches | ❌ <issues, see R-N>

---

## Overall result

| Check | Result |
|-------|--------|
| AC traceability | ✅ N/M met · N runtime-only | ❌ N missing, N partial | n/a |
| Scope | ✅ Matches plan/description | ❌ N out-of-scope changes |
| Deviations | ✅ N justified | ❌ N unjustified | n/a |
| Critical findings | N |
| Required findings | N |

**Recommendation: ✅ Approve | 💬 Approve with suggestions | ❌ Request changes**

## Summary
<2–4 sentences: what the PR does and the headline concerns.>

## Change set
| File | Operation | Notes |
|------|-----------|-------|
| `<path>` | ADD | EDIT | DELETE | <in plan? / see R-N> |

**Lines changed:** +N / −N across N files

## AC traceability
| AC | Source | Implemented at | Status |
|----|--------|----------------|--------|

**Documentation reviewed:** <Confluence pages / linked docs used, and any
linked docs not reviewed>

**Jira comments affecting scope:** <amendments found, or "None.">

**Spec drift vs. live ticket:** <differences, or "None." / "n/a">

**Manual test on device:**
- AC-N: <what to verify>

## Deviation audit
| Deviation | Verdict | Notes |
|-----------|---------|-------|
> "None." if there are none.

## Findings

### R-1 — [Critical] <one-line summary>
**Location:** `<path>:<line>`
**Axis:** Correctness | Readability | Architecture | Security | Performance | Ticket traceability | Scope
**Problem:** <what is wrong and the concrete consequence>
**Suggested fix:** <the specific change>

> "✅ No findings." if there are none.

## Dead code identified
> "None." if there are none.

## Recommended follow-up (non-blocking)
<pre-existing issues in surrounding code, outside this PR's scope>
```

Recommendation rules:
- Any Critical, or any Missing AC → ❌ Request changes
- Required findings open → ❌ Request changes
- Only Optional / Nit / FYI → 💬 Approve with suggestions
- No findings → ✅ Approve

---

## Step 6 — Present to the user

Print a concise summary in chat:

```
## PR #<N> review — <title>

Recommendation: [✅ | 💬 | ❌]
AC traceability: N/M met, N runtime-only   (or "n/a — no ticket artifacts found")
Findings: N Critical, N Required, N Optional, N Nit

  R-1 [Critical] <summary> — path:line
  R-2 [Required] <summary> — path:line
  ...

Full report: <effort.root>/pr-reviews/PR-<N>-review.md
```

Do **not** prompt the user to post the review. The report file is the only output unless the user asks to post.

Do **not** perform unprompted:
- "Fix R-N" → only if the user owns the branch. Confirm first, and do it in a worktree or after the user has checked out the branch — never over their uncommitted changes.

---

## Posting the review (only when the user explicitly asks)

Always use a **pending review** — even for a single comment. Comments are batched into one review, so the author gets one notification, and the review can be inspected before it goes out.

### 1. Draft the payload

- One comment per finding worth posting (typically Critical/Required, plus any Optional the user wants). Anchor each at `path` + `line` on the PR head (`side: RIGHT` for added/modified lines, `LEFT` for deleted ones). Use `start_line` + `line` for a range.
- Body format: `**R-N [Severity]** <problem and consequence>`, then the suggested fix. When the fix is a concrete replacement of the commented line(s), add a GitHub suggestion block. It replaces the whole line/range, so it must be complete, correct, and keep indentation:

  ````
  ```suggestion
  <replacement lines>
  ```
  ````

  If the replacement itself contains triple backticks (markdown files), fence with four backticks or `~~~suggestion`.
- Choose the review event from the report's recommendation:

  | Event | Use when |
  |-------|----------|
  | `COMMENT` | Default. Findings, questions, or Approve-with-suggestions. |
  | `REQUEST_CHANGES` | Only if the user names it explicitly. |
  | `APPROVE` | Only if the user names it explicitly. |

### 2. Get explicit approval

Use `AskUserQuestion`. Show, verbatim: each comment's `path:line`, its exact body (including suggestion blocks), the event type, and the overall review message. Options: **Yes, post it** / **No, let me revise**. Do not post until the user picks yes; any edit means re-showing the payload.

### 3. Create the pending review, then submit

Send a JSON body (the repeated `-f 'comments[][...]'` form is unreliable for multiple comments). Omit `event` to create it as PENDING:

```bash
gh api repos/{owner}/{repo}/pulls/<N>/reviews -X POST --input - --jq '{id, state}' <<'EOF'
{
  "commit_id": "<headRefOid>",
  "comments": [
    { "path": "<path>", "line": <line>, "side": "RIGHT", "body": "<body>" }
  ]
}
EOF
# → {"id": <REVIEW_ID>, "state": "PENDING"}

gh api repos/{owner}/{repo}/pulls/<N>/reviews/<REVIEW_ID>/events -X POST \
  -f event="COMMENT" -f body="<overall message>"
```

Notes:
- `commit_id` is the PR's `headRefOid` from Step 0. If the PR has new commits since the review, re-fetch and re-validate line numbers first.
- On Windows/PowerShell, write the JSON to a scratch file and pass `--input <file>` instead of a heredoc.
- If the API rejects a comment's line (not in the diff), fold that finding into the overall review body instead of dropping it, and tell the user.
- Report back the review URL and what was posted.

---

## Error handling

| Situation | Action |
|-----------|--------|
| No PR number given | Ask for one. |
| `gh` not installed or not authenticated | Stop at Step 0; give the install link / tell the user to run `gh auth login`. |
| Review API rejects a comment line | Move that finding into the review body; tell the user (see "Posting the review"). |
| PR not found | Report it and confirm the number/repo with the user. |
| PR head can't be fetched (fork, permissions) | Use `gh pr diff` + `gh api .../contents?ref=<sha>` for full files; note reduced context in the report. |
| Diff exceeds ~1000 changed lines | Review it anyway; add an FYI recommending a split (methodology: "Change Sizing"). |
| Ticket artifacts ambiguous (multiple matching stories) | Ask the user which story the PR belongs to. |
| Jira MCP unavailable / unauthorized | Note it, fall back to local artifacts or PR description; tell the user the Atlassian connector needs authorizing. |
| Ticket key not found in Jira | Report as a PR metadata finding; ask the user for the correct key. |
| Title and `Tickets & Epics` disagree on the ticket | Ask which is correct before tracing ACs. |
| Several tickets listed in `Tickets & Epics` | Trace against each; label every AC with its ticket. Epics are context only. |
| Dead code found | List it per the methodology's "Dead Code Hygiene" section; don't remove it. |

---

## Reference files

- `../sdlc-04-roku-code-reviewer/04-code-review-and-quality.md` — Five-axis review methodology, severity prefixes, checklist
- `../sdlc-04-roku-code-reviewer/SKILL.md` — Roku-specific axis checks and severity rules (Step 3 of that file)
- `../sdlc-04-roku-code-reviewer/04-review-report-template.md` — Pipeline report template this report is adapted from
- `../sdlc-03-roku-code-generator/03-common-mistakes.md` — BrightScript mistake checklist
- `../sdlc-03-roku-code-generator/03-code-generation-rules.md` — Repo coding rules
