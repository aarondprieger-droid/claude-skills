---
name: sdlc-08-checkpoint-gate
description: >
  The shared human-approval protocol used by every phase of the Roku
  ticket-to-PR SDLC. Defines exactly what counts as approval, how to handle
  ambiguous responses, how to process change requests, and how to re-present
  after fixes. Also defines the shared effort-folder ({EFFORT-DIR}) and
  feature-branch conventions every phase uses to hand off artifacts. This
  skill is not triggered directly by the user — it is
  imported and followed by sdlc-01-jira-ticket-ingestion, sdlc-02-roku-implementation-planner,
  sdlc-03-roku-code-generator, sdlc-04-roku-code-reviewer, sdlc-05-roku-manual-tests, sdlc-06-roku-test-validator, and
  sdlc-07-github-pr-stager at their
  respective checkpoint steps. If any phase skill is unclear about how to
  handle a human response at a checkpoint, the answer is in this document.
---

# Skill: sdlc-08-checkpoint-gate

The shared approval protocol for the Roku Ticket-to-PR SDLC. Every phase
ends at a checkpoint. This skill defines the rules all checkpoints follow —
what approval looks like, what a change request looks like, how to handle
ambiguity, and how to iterate cleanly before re-presenting.

**Used by:** All seven phase skills at their respective Checkpoint N steps.
**Not triggered directly** — referenced by phase skills as a protocol.

This file also defines the conventions every phase shares: which repo profile
applies, where the ticket's artifacts live, and which branch the code lives
on. Each phase hands its output to the next through these, so they are
defined once here rather than per phase. If a phase skill shows a different
path or branch rule, this section wins.

---

## Shared pipeline conventions

### The repo profile — read first, every phase

The pipeline runs in several Roku repos (e.g. `cbs-roku`, `video-roku`) whose
layout, naming, build, tests and git workflow differ. Those facts live in the
repo's own profile, not in these skills:

```
<repo-root>/.claude/roku-repo-profile.md
```

Before anything else in a phase, load it as described in
`~/.claude/skills/roku-shared/repo-profile.md`. If the repo has no profile,
that file explains how to draft one (discovery script plus human
confirmation). Phase skills refer to profile entries as "profile → `key`".
Wherever a phase skill's examples disagree with the profile, follow the
profile. The examples only show the shape of an answer.

### The effort folder — `{EFFORT-DIR}`

Every artifact for a ticket (`ticket.md`, `spec.md`, `plan.md`,
`deviations.md`, `review-report.md`, `manual-test-cases.md`,
`validation-report.md`, `pipeline.log`) lives in one folder, referred to in
all phase skills as `{EFFORT-DIR}`:

```
.agent/efforts/<type>-<TICKET-KEY>/                      (standalone ticket)
.agent/efforts/epic-<EPIC-KEY>/<type>-<TICKET-KEY>/      (ticket under an epic)
```

The effort root is always `.agent/efforts/` (relative to the repo root) in
every repo, regardless of what the repo profile says. Folder names are the
lowercase Jira issue type plus the full Jira key. No short names, no bare
numbers.

Examples:
- `.agent/efforts/story-CBSENTAPPS-1234/ticket.md` (also `spec.md`, `plan.md`, …)
- `.agent/efforts/epic-CBSENTAPPS-5678/story-CBSENTAPPS-7890/ticket.md`
- `.agent/efforts/bug-CBSENTAPPS-4321/review-report.md`

**Resolving it (every phase, before loading anything):**

1. Take the full ticket key (`CBSENTAPPS-1627`).
2. Glob `.agent/efforts/` (recursively, so nested epic folders are found) for
   directories whose name is `<type>-<KEY>`, matching the key as a whole token
   (so `CBSENTAPPS-162` does not match `CBSENTAPPS-1627`). Also check any
   `profile → effort.legacy_roots` read-only for older work.
   Ignore `epic-*` folders unless the ticket itself is the epic.
3. **Exactly one match** → that is `{EFFORT-DIR}`. State the resolved path in
   your first message of the phase so the human can catch a wrong match.
4. **Several matches** → list them and ask which one. Do not pick.
5. **No match:**
   - Phase 1 creates it (see naming below).
   - Phase 0 (`jira-ticket-to-markdown`) may create it, using exactly the
     naming rule below.
   - Phases 2–7 never create it. A missing folder means an earlier phase did
     not run; ask the human rather than starting a fresh, empty folder that
     would silently lose the spec and plan.

**Naming a new folder (Phases 0 and 1 only):** create it under `.agent/efforts/`
(never a legacy root) as `<type>-<TICKET-KEY>`. `<type>` is the lowercase Jira
issue type (`story`, `bug`, `task`, `spike`, `epic`). If the ticket has a
parent epic, nest the folder inside `epic-<EPIC-KEY>/` (creating that epic
folder if needed); otherwise place it directly under `.agent/efforts/`.

The effort root is gitignored in every known repo, so effort-folder files are
never committed. They are the working record; the PR description is what
reviewers see.

### The feature branch

Code for a ticket lives on exactly one feature branch, created by Phase 3 and
carried through to Phase 7.

| Item | Convention |
|------|-----------|
| Branch name | `profile → git.branch_pattern` (e.g. `fix/CBSENTAPPS-1776/ghost_acct_var`) |
| Base branch | `profile → git.pr_base`. This is not necessarily the GitHub default branch: video-roku targets `staging` while its GitHub default is still `develop`. |
| Recorded in | `plan.md` → **Branch** section (written by Phase 2, confirmed by Phase 3) |
| Commit message | `profile → git.commit_style` (both known repos use Conventional Commits, e.g. `fix(CBSENTAPPS-1813): transition DAI event to Syncbak`). Imperative, ≤72 chars. |

Who commits what:

| Phase | Commits |
|-------|---------|
| 3 | The planned code changes, before presenting Checkpoint 3 |
| 4 | Review fixes, one commit per finding or logical group |
| 6 | Automated test files (if the repo has a test framework) and any source fixes found while validating |
| 7 | Nothing new — it pushes the branch and opens the PR |

Phases 1, 2 and 5 write only effort-folder documents and never commit.

---

## The checkpoint model

Every checkpoint has three possible outcomes:

```
Human response
     │
     ├─ APPROVED  →  Phase skill proceeds to next phase
     │
     ├─ CHANGE REQUEST  →  Phase skill applies fix, re-presents same checkpoint
     │
     └─ AMBIGUOUS  →  sdlc-08-checkpoint-gate resolves (see Step 2)
```

The agent never advances to the next phase on an ambiguous response.
When in doubt, treat the response as a change request.

### Routing an approval to the next phase

An approval such as "LGTM" carries no phase information, and six phase
skills list it as a trigger. Route it by **the most recent checkpoint
presented in the conversation**, not by the wording:

| Most recent checkpoint presented | On approval, invoke |
|----------------------------------|---------------------|
| Checkpoint 1 — Spec review | `sdlc-02-roku-implementation-planner` |
| Checkpoint 2 — Plan review | `sdlc-03-roku-code-generator` |
| Checkpoint 3 — Diff review | `sdlc-04-roku-code-reviewer` |
| Checkpoint 4 — Code review | `sdlc-05-roku-manual-tests` |
| Checkpoint 5 — Manual test cases | `sdlc-06-roku-test-validator` |
| Checkpoint 6 — Validation report | `sdlc-07-github-pr-stager` |
| Checkpoint 7 — PR staged | Nothing — the pipeline is finished |

If an approval arrives and no checkpoint has been presented in this
conversation (for example, a resumed session), do not guess from the
artifacts on disk. Ask which phase the human is approving, or check
`{EFFORT-DIR}/pipeline.log` for the last approved checkpoint and confirm
the next phase with the human before starting it.

An "LGTM" that isn't answering a checkpoint (for example, a reply to an
ordinary question) is not a pipeline approval and does not start a phase.

---

## Step 1 — Recognise approval

Judge the **whole response**, not individual words in it. A response is an
**approval** only when the message as a whole is a positive signal
directed at this checkpoint — case insensitive:

| Signal | Examples |
|--------|---------|
| Explicit approval words | "approved", "approve", "LGTM", "lgtm" |
| Proceed instructions | "proceed", "continue", "go ahead", "go for it", "next" |
| Positive affirmations | "looks good", "looks great", "all good", "good to go", "ship it", "✅" |
| Phase-specific shorthand | "start phase [N+1]", "move to [next phase name]" |

Words like "next", "continue" or "proceed" also appear in ordinary
instructions ("continue looking at the Task node", "what's next for the
error path?"), so they count as approval only when they are essentially the
entire message. Matching a word somewhere in a longer sentence is not
approval.

If the response contains an approval word AND a question, concern, or
correction — even a minor one — it is a **change request**, not an approval.

Examples:
```
"LGTM"                               → APPROVED
"Looks good, proceed"                → APPROVED
"next"                               → APPROVED
"LGTM but can you also add X"        → CHANGE REQUEST (contains correction)
"Approved — one question though..."  → CHANGE REQUEST (contains question)
"Continue checking the error path"   → CHANGE REQUEST (an instruction, not approval)
"Sure"                               → AMBIGUOUS (see Step 2)
"Yeah"                               → AMBIGUOUS (see Step 2)
```

---

## Step 2 — Resolve ambiguous responses

An ambiguous response is one that is:
- Too short to clearly signal approval or a change request ("ok", "sure",
  "yeah", "fine", "k", "👍")
- A question without a clear direction ("what about X?", "did you consider Y?")
- A statement that could be either agreement or correction depending on
  context ("that works", "makes sense")

**Resolution rule — ask once, directly:**

```
I want to make sure I have your approval before proceeding to [next phase].

Are you happy with the [spec / plan / diff / review / test results / PR]?
→ Reply "approved" to proceed to Phase [N+1]
→ Or describe any changes you'd like me to make first
```

Do not attempt to interpret "👍" as approval and proceed.

Ask this only once. If the second response is also ambiguous, **do not
advance**. Advancing commits code, pushes branches and posts to Jira, and
those are hard to undo, while waiting costs nothing. Stay at the current
checkpoint, make no further changes, and reply with one line naming the
exact word that will move things forward:

```
I'll hold at Checkpoint [N]. Reply "approved" when you're ready for Phase [N+1].
```

Then wait. Do not repeat the question again on later ambiguous replies;
answer any questions they contain and keep holding.

---

## Step 3 — Process a change request

When the human's response is a change request (explicit or inferred):

### 3a. Acknowledge and extract the request

Immediately confirm what was heard:
```
Got it — I'll [summary of the change in one sentence].
```

If the request is compound (multiple changes), list them:
```
Got it — I'll make these changes:
1. [Change A]
2. [Change B]
3. [Change C]
```

Do not ask clarifying questions unless the request is genuinely impossible
to act on without more information (see 3c). Attempt the change first.

### 3b. Apply the fix

Make only the changes the human requested. Do not:
- Refactor unrelated sections "while I'm in there"
- Pre-emptively address other things the human didn't mention
- Change the scope of the artifact beyond what was asked

For Phases 3, 4 and 6 (code or test changes on the feature branch): create a
new commit in `profile → git.commit_style`, e.g.:
```
fix(CBSENTAPPS-1627): address review feedback — [description of change]
```
In Phase 4, also update the finding's status in `review-report.md`. In Phase
6, also re-run the validation and update `validation-report.md`.

For Phases 1, 2, 5, 7 and the Phase 6 report (effort-folder documents): update
the artifact file in `{EFFORT-DIR}` in place. No commit, because the effort
root is gitignored.

### 3c. When clarification is genuinely needed

Only ask if the request contains a contradiction, references something that
doesn't exist in the artifact, or is technically impossible as stated. Ask
one focused question:

```
I want to make sure I understand — [specific question].

Once I know [X], I'll [describe what I'll do].
```

Do not list multiple clarifying questions. Resolve the one blocker, then proceed.

### 3d. Re-present the checkpoint

After applying the fix, re-present the full checkpoint summary — not just
the changed section. The human should be able to review the complete picture
without scrolling back.

Prefix the re-presentation with:
```
## Checkpoint [N] — Updated

I've made the following changes:
- [What changed and where]

Here's the updated [spec / plan / diff summary / review report / validation report / PR summary]:
[full checkpoint summary]

To approve and proceed to Phase [N+1], reply: "approved" or "LGTM"
```

---

## Step 4 — Iteration limits

To prevent infinite revision loops, apply these limits:

| Phase | Max change-request rounds before escalating |
|-------|---------------------------------------------|
| Phase 1 (spec) | 5 |
| Phase 2 (plan) | 5 |
| Phase 3 (code) | 10 (diff reviews are naturally more iterative) |
| Phase 4 (code review) | 5 |
| Phase 5 (manual test cases) | 5 |
| Phase 6 (tests) | 5 |
| Phase 7 (PR) | 3 |

If the limit is reached without approval, escalate:

```
We've gone through [N] rounds of revisions on this [spec / plan / diff / review / report / PR].
I want to make sure we're aligned.

Could you describe what the ideal outcome looks like for this checkpoint?
I'll do a clean pass from that description rather than continuing to iterate
on the current version.
```

This is not a failure — it's a signal to reframe. After the human describes
the ideal outcome, treat it as a new change request and reset the counter.

---

## Step 5 — Phase transition log

After every approved checkpoint, append one entry to the phase transition log:

```
{EFFORT-DIR}/pipeline.log
```

Entry format:
```
[ISO-8601 timestamp] CHECKPOINT [N] APPROVED
  Phase:      [phase name]
  Artifact:   [path to approved artifact]
  Rounds:     [N] (number of change-request rounds before approval)
  Notes:      [any ambiguity resolved, notable change requests, or "clean approval"]
```

This log is informational — it is not reviewed at any checkpoint but provides
a full audit trail of the pipeline run. It is included in the Phase 7 staging
summary if the human asks "how did we get here?"

`{EFFORT-DIR}` always exists by this point (Phase 1 creates it). If it is
missing, ask the human — see "Shared pipeline conventions".

---

## Step 6 — Blocking conditions by phase

Some conditions permanently block a checkpoint regardless of what the human
says. These cannot be overridden by an approval phrase:

| Phase | Blocking condition | Why it cannot be overridden |
|-------|-------------------|-----------------------------|
| 1 | Spec has unresolved open questions with no default | Downstream phases have no contract to work from |
| 2 | Plan contains a file operation with no change description | Code generator cannot execute an underspecified step |
| 3 | Committed code fails a quick self-review (known BrightScript bug) | Shipping known-broken code into the diff is a quality failure |
| 4 | Open Critical review finding (or a Missing AC) | Merging code known not to meet the ticket, or known to crash, defeats the review |
| 4 | Required review finding neither fixed nor explicitly deferred | Silence is not a deferral — the human must state a reason |
| 5 | Manual test cases omit an AC (no case and no "not manually verifiable" note) | Un-covered ACs would ship with no verification at all |
| 6 | Automated test failures > 0 (repos with `profile → test.framework` set) | Tests exist to gate quality — approving failures defeats the purpose. A repo with no test framework isn't blocked; its report says so. |
| 6 | Package build failed | A channel that won't build cannot be reviewed or deployed |
| 7 | Branch not pushed to remote | A PR cannot be created against a local-only branch |

If the human tries to approve past a blocking condition, first decide who
can clear it.

**The agent can clear it** — a code, test, build or document defect the
agent introduced or can correct within the approved scope (a failing test,
a build error, a Critical finding with a clear fix, an underspecified plan
step the agent can fill in from the spec):

```
I can't proceed past this checkpoint with [blocking condition] unresolved —
it would undermine the quality gate this step is designed to enforce.

I'll fix [issue] now and re-present Checkpoint [N].
```

Then fix it without waiting for further instruction and re-present.

**Only the human can clear it** — a product or design decision (an open
question with no default, a finding marked `Needs decision`, a fix that
would touch a no-touch file or change the approved plan), or an
environment problem (a rejected `git push`, missing credentials,
an unauthorized connector, no device or build tool available). Do not
guess a decision or work around the environment:

```
I can't proceed past this checkpoint with [blocking condition] unresolved —
it would undermine the quality gate this step is designed to enforce.

This needs you: [the one decision or action required, stated concretely].
Once that's done, I'll [what the agent will do next] and re-present Checkpoint [N].
```

Then wait. If several such items exist, list each one, but keep one line
per item.

---

## Checkpoint presentation format (canonical)

Every checkpoint presentation across all phases follows this structure:

```
## Checkpoint [N] — [Phase name]

[One-sentence summary of what was produced]

**[Key metric 1]:** [value]
**[Key metric 2]:** [value]
**[Key metric 3]:** [value]
[Open items / warnings if any]

[Location of artifact(s) to review]

To approve and proceed to [next phase], reply: "approved" or "LGTM"
To request changes, describe what to fix and I'll update and re-present.
```

Keep the summary tight — the human should be able to scan it in 10 seconds
and know whether to read the full artifact or approve immediately.

Never end a checkpoint presentation with a question. End with the approval
instruction. Questions belong in the clarification flow (Step 2 / 3c), not
in the checkpoint summary itself.
