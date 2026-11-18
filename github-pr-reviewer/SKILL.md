---
name: github-pr-reviewer
description: >
  Review a GitHub pull request by number. Fetches the PR (metadata, diff, and
  full file contents at the PR head) with `gh`, locates the matching ticket
  artifacts (spec.md / plan.md / deviations.md) if they exist, traces the
  change against the ticket's acceptance criteria, and runs the same
  five-axis quality review (correctness, readability, architecture, security,
  performance) tuned for BrightScript + SceneGraph that sdlc-04-roku-code-reviewer
  uses. Produces a review report with severity-ranked findings. Use whenever
  the user says anything like "review PR #123", "review pull request 123",
  "code review PR 123", or gives a PR number/URL and asks for a review.
  Read-only by default: never edits code, pushes, or posts to GitHub without
  explicit approval.
---

# Skill: github-pr-reviewer

Reviews an existing GitHub pull request — typically a teammate's — using the
same methodology as `sdlc-04-roku-code-reviewer` (SDLC Phase 4), but sourced from a PR
number instead of the local working tree.

**Review methodology:** `../sdlc-04-roku-code-reviewer/04-code-review-and-quality.md`
(vendored five-axis review). The Roku-specific application rules come from
`../sdlc-04-roku-code-reviewer/SKILL.md` →
"How to apply the five-axis review to Roku" and "Severity rules". This file
defines how they are applied to a PR; where they differ, this file wins.

**Finding severities:**
- 🔴 **Critical** → must be fixed before merge
- 🟠 **Required** → should be fixed before merge unless the author justifies it
- 🟡 **Optional / Consider** → suggestion
- ⚪ **Nit / FYI** → informational

**Hard constraints:**
- **Read-only.** Do not check out the PR over the user's working tree, edit
  files, commit, push, approve, request changes, or comment on GitHub unless
  the user explicitly asks in this conversation. The user's local branch may
  have uncommitted work — leave it alone.
- Review the PR's changes only. Pre-existing issues in untouched lines are
  out of scope (at most an FYI under "Recommended follow-up").
- Every finding cites `path:line` **at the PR head**, so it maps directly to a
  line in the GitHub "Files changed" view.

---

## Arguments

- A PR number (`123`, `#123`) or PR URL. If none is given, ask the user for
  one — do not guess, and do not fall back to the current branch's PR silently.

---

## Step 0 — Fetch the PR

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
- If the PR is from a fork and `pull/<N>/head` can't be fetched, fall back to
  `gh pr diff <N>` plus `gh api repos/{owner}/{repo}/contents/<path>?ref=<headRefOid>`
  for full files.
- If the PR is closed/merged, review it anyway but state that in the report.
- If the PR is a draft, note it — the author may know it's incomplete.
- If `gh` is not authenticated, stop and tell the user to run `gh auth login`.

---

## Step 1 — Load context

### 1-pre. Repo profile

Load the repo's `.claude/roku-repo-profile.md` (see
`~/.claude/skills/roku-shared/repo-profile.md` → "Loading the profile"). It
gives this repo's house style (`layout.*`, `conv.*`), protected paths, effort
root, and test framework. Readability findings are judged against these and
the surrounding code, never against a generic Roku layout. If there's no
profile, don't block the review: use the surrounding code as the style
reference, and suggest creating a profile at the end.

### 1a. Ticket artifacts (optional but preferred)

Extract ticket IDs from the PR title, body, branch name, and commit messages
(e.g. `CBSENTAPPS-1627`, `fix(1920): …`, `chore/1274/...`). Then look for
matching artifacts under `profile → effort.root` (and any
`effort.legacy_roots`). They are nested by epic and story, for example:

```
<effort.root>/epic-1223-ent-pregame/story-1627-6_Transition_to_DAI_stream/
  ticket.md        ← original ticket text
  spec.md          ← AC assertions (ground truth)
  plan.md          ← file plan, no-touch list, conventions
  deviations.md    ← plan deviations (may not exist)
```

Search with a glob like `.agent/efforts/**/*<ticket-key>*`
(plus any legacy roots such as `.vscode/efforts/`). Also check the PR head itself
(`git show origin/pr/<N>:.agent/efforts/...`) in case the artifacts were added
in the PR.

- **Artifacts found** → run the full ticket trace in Step 3 (AC, scope, deviations).
- **Only `ticket.md` found** → derive the ACs from the ticket text and trace
  against those; skip the plan-based scope check.
- **Nothing found** → derive intent from the PR title/body and commit
  messages. Skip Step 3 except for a lightweight "does the diff do what the
  PR description claims, and nothing else" check. Say so in the report.

Never block the review on missing artifacts — just state which mode was used.

### 1b. Roku checklists

Load:
- `../sdlc-04-roku-code-reviewer/04-code-review-and-quality.md`
- `../sdlc-04-roku-code-reviewer/SKILL.md` (the Step 3 Roku checks and severity rules)
- `../sdlc-03-roku-code-generator/03-common-mistakes.md`
- `../sdlc-03-roku-code-generator/03-code-generation-rules.md`

---

## Step 2 — Read the change set

For every changed file, read the **full file at the PR head**, not just the
hunks — context around a hunk is where observer leaks, missing guards, and
scope bugs hide. For edited files, compare against the base version where it
matters (removed guards, renamed fields, callers of changed functions).

When a function signature, interface field, or `m.global` field is changed or
removed, grep the PR head for other callers/observers:

```bash
git grep -n "<symbol>" origin/pr/<N> -- '*.brs' '*.xml'
```

Ignore pure noise files when assessing scope (lockfiles, generated output),
but do flag changes to `manifest` and the repo's config sources
(`profile → conv.config_access`: `config.json` / `stage.json` in cbs-roku;
`env_*/configs/`, `env_*/manifest`, `manifest_template`, `build/buildconfig.json`
in video-roku). These are frequently committed by accident, especially
files a local build rewrites (`profile → build.side_effects`), and are at
least Required unless the PR clearly intends them. Edits inside
`profile → protected.vendored` are Critical unless the PR is explicitly a
vendor upgrade.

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

Without a plan, only flag clearly unrelated changes (e.g. a pregame PR that
also reworks unrelated tracking code) as Required, and accidental
config/debug changes per Step 2.

### 3c. Deviation audit

For each `deviations.md` entry and each `AGENT NOTE:` comment in the diff,
judge **Justified** or **Unjustified** (Required). Flag leftover `AGENT NOTE:`
comments, `stop` statements, and debug `print` spam as at least Optional.

---

## Step 4 — Five-axis quality review

Walk every changed file through the five axes in `04-code-review-and-quality.md`
(its "Review the Implementation" step), applying the BrightScript /
SceneGraph translations from `../sdlc-04-roku-code-reviewer/SKILL.md` → "How to apply
the five-axis review to Roku" (correctness, readability, architecture,
security, performance checks). Measure readability against the conventions in
`plan.md` if present, otherwise against the profile and the surrounding code
in the repo. House-style differences are Optional or Nit, not Required.

If the PR includes tests (e.g. Rooibos `*.spec.bs` under `tests/source/` in
video-roku; see `profile → test.*`), review the tests first per the
methodology, including any `test.registration` step such as a new source file
missing from `brighttest.json` `sourceGlobs`. If it has none, don't penalise that on its own — note
untested logic-heavy code as Optional.

Run every item in `03-common-mistakes.md` against the diff — any hit is at
least Required.

### Severity floors

| Always Critical | Always at least Required |
|-----------------|--------------------------|
| Missing AC (3a) | Partial AC (3a) |
| No-touch file modified (3b) | Out-of-scope change (3b) |
| Blocking I/O on the render thread | Unjustified deviation (3c) |
| Crash path: unguarded `invalid` dereference reachable from normal use | Any `03-common-mistakes.md` hit |
| Secret or PII written to logs | Observer or timer leak |
| | Accidental config / environment change (Step 2) |

**Lead with what matters.** A few high-conviction findings beat a long list of
nits. Before reporting a finding, verify it against the full file at the PR
head — drop anything you can't substantiate.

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
**Ticket context:** Full (spec + plan) | Ticket only | PR description only — <paths used>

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
| AC | Implemented at | Status |
|----|----------------|--------|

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

Then offer the next actions — but **do not perform any of them unprompted**:
- "Post these as inline review comments on the PR" → use
  `gh api repos/{owner}/{repo}/pulls/<N>/reviews` with `event: COMMENT` and one
  comment per finding at its `path`/`line` (on the head commit). Show the user
  exactly what will be posted and get confirmation first; never submit
  `APPROVE` or `REQUEST_CHANGES` unless the user names that event explicitly.
- "Fix R-N" → only if the user owns the branch. Confirm first, and do it in a
  worktree or after the user has checked out the branch — never over their
  uncommitted changes.

---

## Error handling

| Situation | Action |
|-----------|--------|
| No PR number given | Ask for one. |
| `gh` not installed or not authenticated | Stop; tell the user to install / run `gh auth login`. |
| PR not found | Report it and confirm the number/repo with the user. |
| PR head can't be fetched (fork, permissions) | Use `gh pr diff` + `gh api .../contents?ref=<sha>` for full files; note reduced context in the report. |
| Diff exceeds ~1000 changed lines | Review it anyway; add an FYI recommending a split (methodology: "Change Sizing"). |
| Ticket artifacts ambiguous (multiple matching stories) | Ask the user which story the PR belongs to. |
| Dead code found | List it per the methodology's "Dead Code Hygiene" section; don't remove it. |

---

## Reference files

- `../sdlc-04-roku-code-reviewer/04-code-review-and-quality.md` — Five-axis review methodology, severity prefixes, checklist
- `../sdlc-04-roku-code-reviewer/SKILL.md` — Roku-specific axis checks and severity rules (Step 3 of that file)
- `../sdlc-04-roku-code-reviewer/04-review-report-template.md` — Pipeline report template this report is adapted from
- `../sdlc-03-roku-code-generator/03-common-mistakes.md` — BrightScript mistake checklist
- `../sdlc-03-roku-code-generator/03-code-generation-rules.md` — Repo coding rules
