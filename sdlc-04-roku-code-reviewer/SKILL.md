---
name: sdlc-04-roku-code-reviewer
description: >
  Phase 4 of the Roku ticket-to-PR SDLC. Takes the human-approved diff from
  sdlc-03-roku-code-generator and reviews the current code changes against the ticket
  — tracing every acceptance criterion in spec.md to the code that satisfies
  it, checking scope against plan.md, auditing deviations.md, and running a
  five-axis quality review (correctness, readability, architecture, security,
  performance) tuned for BrightScript + SceneGraph. Produces review-report.md,
  fixes Critical and Required findings, and presents Checkpoint 4. Use this
  skill whenever the user approves a Phase 3 diff and says anything like
  "proceed to review", "start Phase 4", "review the code", "review against
  the ticket", or approves Checkpoint 3 (diff review) with "LGTM" / "approved". A bare
  approval routes here only when the most recent checkpoint presented in
  the conversation was Checkpoint 3; otherwise see the routing table in
  sdlc-08-checkpoint-gate. Always runs after
  sdlc-03-roku-code-generator and before sdlc-05-roku-manual-tests. Unresolved Critical
  findings always block approval. Never proceed to Phase 5 (manual test cases) without explicit
  human approval of the review report.
---

# Skill: sdlc-04-roku-code-reviewer

Phase 4 of the Roku Ticket-to-PR SDLC. Reviews the code produced in Phase 3
against the ticket's contract (`spec.md` + `plan.md`) and against code-quality
standards, resolves blocking findings, and produces a human-approved
`review-report.md`.

**Pipeline position:** Phase 4 of 7 → receives approved diff → output feeds `sdlc-05-roku-manual-tests`

**Review methodology:** `04-code-review-and-quality.md` (vendored five-axis
review). This file defines how that methodology is applied inside the
pipeline; where they differ, this file wins.

**Finding policy:**
- 🔴 **Critical** → BLOCK — fixed before the checkpoint is presented
- 🟠 **Required** → fixed, unless the human explicitly defers it with a reason
- 🟡 **Optional / Consider** → reported only; fixed only if the human asks
- ⚪ **Nit / FYI** → reported only

**Hard constraints:**
- Review the ticket's changes only. Pre-existing issues in untouched lines are
  out of scope (at most an FYI under "Recommended follow-up").
- Fixes must stay inside the plan's scope — the reviewer does not add
  features or refactor adjacent code any more than the generator may.
- No proceeding past Checkpoint 4 without explicit human approval.

---

## Step 0 — Load context

Resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate` → "Shared pipeline
conventions", then load all artifacts before reading any code:

```
{EFFORT-DIR}/spec.md         ← AC assertions (ground truth)
{EFFORT-DIR}/plan.md         ← file plan, no-touch list, conventions
{EFFORT-DIR}/deviations.md   ← plan deviations (may not exist)
```

From the **spec**, extract: every AC (GIVEN/WHEN/THEN), the functional
requirements, the "what NOT to touch" boundaries, and resolved open questions.

From the **plan**, extract: the full CREATE / EDIT / VERIFY / DELETE file list,
the no-touch list, the "Conventions observed" section, and the base branch.

If spec or plan is missing, ask the user to confirm the ticket ID. Do not guess.

Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
"Loading the profile"). It defines this repo's house style (`layout.*`,
`conv.*`) and its `protected.*` paths, both of which the review checks.

Also load the Roku-specific checklists this review applies:
- `../sdlc-03-roku-code-generator/03-common-mistakes.md`
- `../sdlc-03-roku-code-generator/03-code-generation-rules.md`
- `04-code-review-and-quality.md`

---

## Step 1 — Collect the change set

Take the branch name and base branch from the plan's **Branch** section (see
`sdlc-08-checkpoint-gate` → "Shared pipeline conventions"). Confirm you are on
that branch first. If `git branch --show-current` names a different branch,
stop and ask, because reviewing the wrong branch produces a confident report
about the wrong code.

The change set is everything on the branch that is not on the base branch,
plus anything uncommitted:

```bash
git branch --show-current                  # must equal the plan's branch
git fetch origin
git diff --stat origin/<base>...HEAD       # committed changes on the branch
git diff --stat HEAD                       # uncommitted changes
git status --porcelain                     # untracked files
```

Phase 3 commits its work, so uncommitted or untracked source changes at this
point are unexpected. Include them in the review, but list them in the
report.

If the plan has no Branch section, use `profile → git.pr_base` as the base
(the same target `sdlc-07-github-pr-stager` uses). Don't fall back to the
GitHub default branch: in video-roku the default is still `develop` while PRs
target `staging`. If the profile's base doesn't exist on the remote, ask.

Read each changed file **in full**, not just the hunks — context around a
hunk is where observer leaks, missing guards, and scope bugs hide.

---

## Step 2 — Trace the change against the ticket

This is the part of the review a generic reviewer cannot do. Complete it
before the quality review.

### 2a. AC traceability

For every AC in the spec, locate the code that satisfies it and assign a status:

| Status | Meaning | Severity if not ✅ |
|--------|---------|--------------------|
| ✅ Met | Code clearly implements the full GIVEN/WHEN/THEN | — |
| 🟠 Partial | Some branches of the AC are handled, others aren't | Required |
| 🔴 Missing | No code implements this AC | Critical |
| ⬜ Runtime-only | Correct-looking code exists, but only on-device behaviour can prove it (focus, rendering, playback) | FYI — carried to Phase 5 as manual test cases |

Cite the implementing location as `path:line` for every ✅ and 🟠.

### 2b. Scope check

Compare the change set from Step 1 with the plan's file list:

| Finding | Severity |
|---------|----------|
| A no-touch file was modified | Critical |
| A changed file is not in the plan and has no deviation entry | Required |
| A planned CREATE / EDIT / DELETE has no corresponding change | Required (the plan wasn't executed) |
| An EDIT touched lines outside the change the plan described | Required |
| Behaviour added that no AC or requirement asks for | Required (scope creep) |

### 2c. Deviation audit

For each entry in `deviations.md`, judge it: **Justified** (the plan could
not be executed as written) or **Unjustified** (Required — revert to the
plan, or have the human accept it explicitly).

Deviations are recorded only in `deviations.md`, never as code comments
(`03-code-generation-rules.md`). Any `AGENT NOTE:` comment in the diff is a
leftover: raise it as a Required finding so the Step 5 fixes remove it before
the PR. If it describes a deviation that is missing from `deviations.md`, add
the entry and audit it like the others.

---

## Step 3 — Five-axis quality review

**API facts:** when correctness hinges on how a Roku API behaves, check it per `~/.claude/skills/roku-shared/roku-docs.md` (roku-docs MCP) and cite the slug in the finding.

Walk every changed file through the five axes in `04-code-review-and-quality.md`
(its Step 3 — "Review the Implementation"). Tests don't exist yet at this
phase — skip the methodology's "Review the Tests First" step; test coverage
is `sdlc-05-roku-manual-tests`'s (on-device) and `sdlc-06-roku-test-validator`'s (the repo's test framework, if any) job.

### How to apply the five-axis review to Roku

Translate the generic axes into these concrete BrightScript / SceneGraph checks:

**1. Correctness**
- `invalid` guards on `event.getData()`, API response fields, and AA lookups
- Field observer callbacks handle the field being reset to its default
- State consistency across screen re-entry (observers, timers, `m.` flags reset)
- `roTimer` / `Timer` nodes stopped and cleared when no longer needed
- Integer vs float division, string/number coercion, `Val()` on `invalid`

**2. Readability** — as written in the methodology, measured against the plan's
"Conventions observed" section and each new file's **model file** (naming,
casing, `init()` structure, header style, logger). House-style mismatches are
Optional, or Nit when cosmetic. Don't escalate them past that: a file can be
correct and readable while still differing from a generic example.

**3. Architecture**
- New files sit where the plan and model file put them (`profile → layout.roles`) and use the repo's base classes (`conv.task_base` etc.)
- Follows existing component and Task-node patterns in the repo
- Reuses existing helpers in shared `.brs` utilities instead of near-duplicates
- Feature logic isn't bolted into shared utilities or unrelated screens
- `m.global` writes only for genuinely global state
- New `<interface>` fields have explicit `type=`; `<script>` URIs resolve

**4. Security** — ignore the web-specific items (SQL, XSS, npm audit). Check:
- No tokens, auth cookies, device IDs, or PII written to `print` / debug logs
- Deep-link params, API payloads, and remote config treated as untrusted
- No credentials, keys, or environment URLs hard-coded outside the repo's config mechanism (`profile → conv.config_access`)
- No secrets added to tracked files (both known repos inject them at build time from `.env`)

**5. Performance**
- No `roUrlTransfer`, file I/O, or other blocking work on the render thread
- `observeFieldScoped` preferred; observers removed when a component deactivates
- No `findNode()` in hot paths (key handlers, timers, per-item loops) — cache in `m.`
- No large AAs or arrays copied through node fields repeatedly
- Content node trees built in the Task, not on the render thread

Run every item in `03-common-mistakes.md` against the diff as well — anything
the generator's self-review should have caught is at least Required.

### Severity rules

Use the methodology's prefixes (Step 4 — "Categorize Findings"), with these
pipeline-specific floors:

| Always Critical | Always at least Required |
|-----------------|--------------------------|
| Missing AC (2a) | Partial AC (2a) |
| No-touch file modified (2b) | Out-of-scope change (2b) |
| `profile → protected.vendored` file modified | Unplanned edit to a `protected.high_risk` path |
| Blocking I/O on the render thread | Unjustified deviation (2c) |
| Crash path: unguarded `invalid` dereference reachable from normal use | Any `03-common-mistakes.md` hit |
| Secret or PII written to logs | Observer or timer leak |

**Lead with what matters** — the methodology's ordering rule applies. A few
high-conviction findings beat a long list of nits.

---

## Step 4 — Produce review-report.md

Assemble the results using `04-review-report-template.md`. Number findings
`R-1`, `R-2`, … in severity order and give each one a `path:line` location.

Save to:
```
{EFFORT-DIR}/review-report.md
```

---

## Step 5 — Resolve blocking findings

Before presenting the checkpoint:

1. **Fix every Critical and Required finding.** Follow
   `03-code-generation-rules.md` for every fix. Change only what the finding
   calls for.
2. **Commit the fixes** — one commit per finding or logical group:
   ```
   fix(<TICKET-ID>): address code review R-N — <short description>
   ```
   (format per `profile → git.commit_style`)
3. **Re-review the fixed hunks** (Steps 2–3, scoped to what changed). A fix
   can introduce a new finding.
4. **Update the report**: mark each finding `Fixed (commit <sha>)`.

If a Critical or Required finding cannot be fixed without changing the plan
or spec (for example, the AC itself is contradictory), do not improvise —
mark it `Needs decision` and raise it at the checkpoint.

Optional, Nit, and FYI findings are left as-is unless the human asks for them.

---

## Step 6 — Present for Checkpoint 4 approval

Determine overall status:

- Any Critical unresolved, or any finding `Needs decision` → 🔴 BLOCKED
- All Critical fixed; Required fixed or deferred by the human → 🟢 APPROVED BY REVIEWER
- 🟢 plus Optional / Nit findings outstanding → 🟡 APPROVED WITH SUGGESTIONS

```
## Checkpoint 4 — Code review

Review complete for [TICKET-ID]. Overall status: [🟢 | 🟡 | 🔴]

**AC traceability:** [N]/[M] met, [N] runtime-only (→ Manual QA)
**Scope:**           [✅ matches plan | N out-of-scope changes]
**Deviations:**      [N] justified, [N] unjustified
**Findings:**        [N] Critical, [N] Required, [N] Optional, [N] Nit
**Fixed this phase:** [N] findings in [N] commits

**Outstanding (non-blocking):**
  R-N [Optional] [one-line summary] — path:line
  [...]

Full report at: [EFFORT-DIR]/review-report.md

To approve and proceed to Phase 5 (manual test cases), reply: "approved" or "LGTM"
To request changes, describe what to fix (e.g. "fix R-5") or defer a
Required finding with a reason (e.g. "defer R-3: tracked in APP-456").
```

**Hard rule:** If status is 🔴 BLOCKED because of a Critical finding, do not
present the approval prompt — fix it, re-review, update the report, then
re-present. If blocked on a `Needs decision` finding, present the decision
as a single focused question (per `sdlc-08-checkpoint-gate` Step 3c) instead of the
approval prompt.

**Deferrals:** A human may defer a Required finding (never a Critical one).
Record the reason in the report under "Deferred findings" — `sdlc-07-github-pr-stager`
surfaces them in the PR description.

**Do not proceed to `sdlc-05-roku-manual-tests` until the human explicitly approves.**
Follow `sdlc-08-checkpoint-gate` for approvals, change requests, and ambiguity.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Base branch cannot be resolved | Ask the human for the base branch. Do not review against a guess. |
| Change set is empty | Stop. Report that there is nothing to review and ask whether Phase 3 was committed on this branch. |
| Diff exceeds ~1000 changed lines | Review it anyway, but add an FYI recommending a split (methodology: "Change Sizing"). |
| A finding contradicts the approved plan (the plan itself is wrong) | Mark it `Needs decision`. The human decides whether to amend the plan; do not silently deviate. |
| A fix requires touching a no-touch file | Mark it `Needs decision`. Never edit a no-touch file on reviewer authority. |
| Dead code found | List it per the methodology's "Dead Code Hygiene" section and ask before deleting. |

---

## Reference files

- `04-code-review-and-quality.md` — Vendored five-axis review methodology, severity prefixes, and checklist (read during Step 3)
- `04-review-report-template.md` — Canonical report output template (read during Step 4)
- `../sdlc-03-roku-code-generator/03-common-mistakes.md` — BrightScript mistake checklist (read during Step 3)
- `../sdlc-03-roku-code-generator/03-code-generation-rules.md` — Rules every fix must follow (read during Steps 3 and 5)
