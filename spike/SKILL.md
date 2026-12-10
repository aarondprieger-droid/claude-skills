---
name: spike
description: Complete a spike / investigation ticket for a Roku channel repo (e.g. cbs-roku, video-roku). Understands the requirement definition (Jira key, pasted text, or ticket.md), evaluates the codebase to determine the effort needed, breaks the work into implementation tickets sized 1-3 story points each, and documents gaps and blockers in the current codebase. Use when asked to "do the spike for CBSENTAPPS-1234", "estimate this ticket", "size this epic", "break this down into tickets", "what would it take to build X", or "investigate feasibility of X". Produces a report and proposed tickets only — not for implementing a ticket (use sdlc-01-jira-ticket-ingestion) or just saving a ticket as markdown (use jira-ticket-to-markdown).
---

# Spike: requirement → codebase evaluation → sized ticket breakdown

A spike answers **"what will it take?"** — not "build it". The deliverable is a
`spike-report.md` that a lead can use to plan a sprint: what the requirement
really means, what the codebase already gives us, what's missing, what blocks
us, and a list of implementation tickets each sized 1-3 story points.

**Do not write production code during this skill.** Throwaway probes (a
`print` statement, a curl against an API, a proxy capture) are fine to answer a
question, but revert them and never commit them.

## Repo profile

This skill runs in several Roku repos whose layout, tooling and workflow
differ. Before Step 1, load the repo's `.claude/roku-repo-profile.md` as
described in `~/.claude/skills/roku-shared/repo-profile.md` ("Loading the
profile"). If the repo has none, draft and confirm one first; the
codebase evaluation depends on it. "Profile → `key`" below means an entry in
that file.

## Arguments (parse from the user's request)
- **Ticket key** — e.g. `CBSENTAPPS-1234` or just `1234` (assume the `profile → jira.project_key` prefix).
- **Pasted text** — the ticket body, a PRD excerpt, or a Slack thread.
- **Folder** — an existing effort folder (under `.agent/efforts/`) containing a `ticket.md` / docs.
- `quick` — skip the deep second-order dependency sweep (Step 3d) and live probes; flag the reduced confidence in the report.

If none of these is present, ask: "Share the spike — a Jira key, the ticket text, or the effort folder."

---

## Step 1 — Get the requirement definition

1. **Effort folder.** Look under `profile → effort.root` (and any `effort.legacy_roots`) for a folder whose name contains the ticket number (it may be nested under an `epic-*` folder). If one exists, read **every** `ticket.md`, `doc-*.md`, `DOC-*`, `spec.md`, and image in it — prior spikes and API docs often live there. If none exists, the report will go into a new folder (Step 6).
2. **Jira (fetch mode).** If a key was given and no `ticket.md` exists, fetch it with `mcp__claude_ai_Atlassian_MCP__getJiraIssue` (`cloudId`: the `profile → jira.site` hostname, `issueIdOrKey`: the key, `view: "evidence"`, `responseContentFormat: "markdown"`). The evidence view includes issue links, parent, subtasks, attachments, and custom fields such as acceptance criteria mapped to readable names. Don't pass standard field names in `fields`, which takes custom-field IDs. Also fetch the **parent epic** and **linked issues** — sibling stories frequently define the context or already cover part of the work. If the connector is unavailable, ask the user to paste the ticket.
3. **Parse mode.** If text was pasted, use it as the primary source; use Jira only to fill gaps.

## Step 2 — Understand the requirement

Before touching the codebase, restate the requirement in your own words. Produce:

- **Goal** — one or two sentences: the user-visible or system outcome.
- **Questions the spike must answer** — spike tickets usually list goals/scope; turn each into an explicit question. If the ticket is a feature with no spike framing, the implicit questions are "how much work, how risky, what's missing?"
- **Functional requirements** — numbered, concrete, testable statements.
- **Non-goals / out of scope** — explicit or inferred.
- **Platform constraints** — which app variants (`profile → qa.app_variants`: e.g. login states in cbs-roku, `sports`/`news` targets in video-roku), which environments (`profile → conv.config_access`), which Roku OS / device classes, which entitlement states (anon, MVPD, Paramount+ bundled).
- **Ambiguities** — each with a recommended default assumption and the impact on estimate if the assumption is wrong. Ambiguities that swing the estimate by more than a ticket are **blockers**, not just questions (see Step 4).

## Step 3 — Evaluate the codebase

**API facts:** to judge feasibility of a platform capability, check `~/.claude/skills/roku-shared/roku-docs.md` (roku-docs MCP).

Work outward from the requirement to the code. Do this yourself for focused areas; for broad sweeps across many directories, delegate to `Explore` agents (in parallel, one per area) and keep only their conclusions.

### 3a. Orient in the repo
This is a BrightScript / SceneGraph channel. The profile is the map:

| Area | Profile entry |
|------|---------------|
| Entry point, framework (logger, env) | `layout.entry_point`, `layout.source_dir`, `conv.logger` |
| Screens, widgets, tasks, models, services | `layout.roles` (folder, base class, example file per role) |
| Shared helpers | `layout.shared_code` |
| Config and remote flags | `conv.config_access`, `conv.debug_flags` |
| Consent, 3rd-party SDKs | `protected.vendored` (e.g. `components/ParamountCMP/`) |
| Riskiest code (scene, player, base classes) | `protected.high_risk` |

In both known repos, components are `.xml` + `.brs` pairs in the same folder,
so when a component is impacted both files usually are. Treat the profile as
a starting map and confirm against the code. Where the code disagrees, the
code wins; note the profile correction in the report.

### 3b. Find what already exists
Grep for the domain nouns in the requirement (feature names, API paths, field names, screen names, analytics event names). For each relevant hit, record `path:line` and classify it:

- **Reusable as-is** — existing component/task/helper that does what we need.
- **Extend** — exists but needs new fields, states, or branches.
- **Missing** — nothing to build on; net-new code.
- **Conflicting** — existing behaviour that contradicts the requirement and must change (higher risk: regressions).

Check `git log --oneline -- <path>` and recent branches for related work — the feature may be partially built on another branch (e.g. `feat/epic-*`).

### 3c. Check the data/API side
For every piece of data the requirement needs, answer: which endpoint/GraphQL operation provides it, which task fetches it, and does the response actually contain the field? Confirm from code, docs in the effort folder, or a live capture (`profile → qa.proxy`, e.g. the repo's `proxy` skill in cbs-roku) — don't assume a field exists because the web app shows it. Missing or unconfirmed data is the most common blocker.

### 3d. Second-order impact (skip in `quick` mode)
For each file you'd change: who instantiates it, who observes its fields, and which other screens reuse it (a tile change can ripple to every grid). Note analytics (Adobe/AVIA/Conviva/MOPS) and consent touchpoints — these frequently have hidden tracking requirements.

### 3e. Roku-specific risk check
Flag anything that touches: render-thread work (must move into a Task), timers/observers lifecycle, video player / DAI / ad (RAF, IMA, Freewheel) flows, deep linking, memory-heavy content lists, focus handling, or device-class differences (HD vs. FHD, low-end devices).

### 3f. Testability
Note how the work can be verified, per `profile → test.framework`. Is there automated coverage for this area (e.g. Rooibos specs in video-roku's `tests/source/`), or is it on-device manual testing only (cbs-roku today)? A missing test seam is a gap worth recording, and so is the extra QA effort it implies in the sizing.

## Step 4 — Record gaps and blockers

Separate these clearly — they drive different actions:

- **Blocker** — work cannot start or cannot be estimated until resolved. Examples: API doesn't return a required field; product decision missing; dependency on another team (backend, Video Infra, Adobe, MVPD partner); access/credentials not available; platform limitation with no known workaround. Each blocker gets an **owner** (team or role), **what's needed**, and **which tickets it blocks**.
- **Gap** — something missing or weak in the codebase that adds work but doesn't stop it. Examples: no reusable component for X; logic duplicated across tiles; no test harness; hard-coded values that should be config/remote flags; tech debt that must be paid down first. Each gap maps to a ticket in the breakdown (or is explicitly deferred).
- **Risk** — could go wrong during implementation (regression surface, timing/race conditions, device performance). Each has a mitigation.

Every claim about the codebase must cite `path:line`. If you couldn't confirm something, say so and mark it **Unverified** rather than guessing.

## Step 5 — Break the work into tickets (1-3 points each)

### Sizing scale
| Points | Meaning | Typical shape |
|--------|---------|---------------|
| **1** | Small, well-understood, low risk. ~half day to 1 day including on-device verification. | One component or task; follows an existing pattern; config/flag change; copy/asset update. |
| **2** | Moderate. ~1-2 days. | A few files across one feature area; extends an existing component with new state; new task following an existing task pattern; requires a proxy capture or a couple of device test passes. |
| **3** | Large but still understood. ~2-3 days. | Spans several components or touches a risky flow (playback, DAI, auth, analytics); new component with real design work; meaningful regression testing. |

**Rules:**
- **No ticket above 3.** If a slice estimates higher, split it — by layer (data/task → model → UI → analytics), by state (happy path → edge states → error states), or by surface (marquee → carousel tile → detail screen).
- **No ticket estimated on an unknown.** If a slice can't be sized because of an open question or blocker, either (a) create a **time-boxed follow-up spike** ticket (1-2 points, with the specific question it must answer), or (b) mark the slice **Blocked by B-N** and give a provisional range.
- Each ticket must be **independently mergeable and testable** — it should leave the app shippable (use a remote flag or dark code path if the feature can't be visible yet).
- Include the work people forget: analytics/tracking, remote-flag wiring, stage vs. prod config, accessibility/audio guide if UI changes, removal of temporary code, and QA/regression passes on risky flows.
- Order tickets by dependency and note parallelizable ones.

### Ticket format
Each ticket must be ready to paste into Jira (compatible with the `ticket.md` layout used in the repo's effort folders):

```
### T-N: <profile → jira.title_prefix> <concise title>  — <1|2|3> pts
**Depends on:** T-x, B-y (or "none")
**Summary:** what and why, 1-3 sentences.
**Scope:**
- concrete change, with the file(s) it lands in (`path`)
**Acceptance criteria:**
- GIVEN … WHEN … THEN …
**Sizing rationale:** why this size (pattern reuse, files touched, risk, test effort).
**Notes / risks:** optional.
```

## Step 6 — Write spike-report.md

Use [report-template.md](report-template.md). Save to the ticket's effort folder as `spike-report.md`. If no folder exists, create `.agent/efforts/<type>-<KEY>/` (e.g. `spike-CBSENTAPPS-1234`; nested under `epic-<EPIC-KEY>/` if the ticket has a parent epic), and also save the requirement there as `ticket.md` so the folder is self-contained. The effort root is gitignored; nothing here gets committed.

If `spike-report.md` already exists, summarize what changed and ask before overwriting.

## Step 7 — Present and stop

Reply with a short summary — do not paste the whole report:

```
Spike for <KEY> — <title>
Report: <effort.root>/<folder>/spike-report.md

Answer: <one-line verdict: feasible / feasible with blockers / not feasible as specified>
Total: <N> tickets, <X> pts (<range if blockers make it uncertain>)
Blockers: <count> — <one line each, with owner>
Top gaps: <1-3 most significant>
Confidence: High | Medium | Low — <why>
```

Then stop. **Do not create Jira tickets, comment on the spike, or transition its status** unless the user explicitly asks — those are visible to the team. If they ask, create the tickets under the spike's parent epic via the Atlassian MCP, link each to the spike ("relates to"), set story points only if the user confirms the field, and report the created keys.

---

## Quality bar (self-check before presenting)
- Every spike question from Step 2 has an explicit answer, or is listed as a blocker/follow-up spike.
- Every functional requirement maps to at least one ticket (include the traceability table).
- Every ticket is 1-3 points with a sizing rationale; no "TBD" estimates hiding inside a ticket.
- Every codebase claim has a `path:line` or is marked Unverified.
- Blockers have owners; gaps have tickets or an explicit deferral.
- No production code was changed (`git status` matches what it was at the start, apart from files in the effort root).
