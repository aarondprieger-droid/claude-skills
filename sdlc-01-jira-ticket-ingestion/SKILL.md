---
name: sdlc-01-jira-ticket-ingestion
description: >
  Phase 1 and entry point of the Roku ticket-to-PR SDLC. Use when the user
  wants to start implementing a Jira ticket through the SDLC pipeline — e.g.
  "start on CBSENTAPPS-1759", "pick up 1759", "implement this ticket", "kick
  off the SDLC / workflow for this ticket", "start Phase 1", or "write the
  spec for this story". Reads the ticket (an existing ticket.md in the effort
  folder first, else pasted text, else a Jira fetch by key) and produces a
  structured spec.md that the human must approve before any planning or code
  generation begins. Phase 1 must complete before Phases 2–7 — every later
  phase depends on the approved spec.md. A ticket key or pasted ticket on its
  own is not enough to trigger this skill: to just save a ticket as markdown
  use jira-ticket-to-markdown (Phase 0); to estimate, size, or break down work
  use spike.
---

# Skill: sdlc-01-jira-ticket-ingestion

Phase 1 of the Roku Ticket-to-PR SDLC. Transforms a raw Jira ticket into a
reviewed, human-approved `spec.md` that becomes the contract for all downstream
phases (planning, code generation, testing, PR staging).

**Pipeline position:** Phase 1 of 7 → receives `ticket.md` from optional Phase 0 (`jira-ticket-to-markdown`, if present) → output feeds `sdlc-02-roku-implementation-planner`

**Repo profile, effort folder and branch rules:** see `sdlc-08-checkpoint-gate`
→ "Shared pipeline conventions". `{EFFORT-DIR}` below means the folder
resolved by those rules, and "profile → `key`" means an entry in the repo's
`.claude/roku-repo-profile.md`.

---

## Step 0 — Load the repo profile, resolve the effort folder and input mode

Load the repo profile first (`~/.claude/skills/roku-shared/repo-profile.md`
→ "Loading the profile"). If the repo has none, draft and confirm one now.
File mapping in Step 3 can't be done reliably without it.

Get the ticket key from the user's message (a bare number like `1759` means
`<profile → jira.project_key>-1759`). Then resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate`.
If no folder exists yet, you will create one in Step 4 — note the name you
plan to use (`.agent/efforts/<type>-<KEY>/`, nested under
`epic-<EPIC-KEY>/` if the ticket has a parent epic), but don't create it until then.

Then identify how the ticket content is provided, in this priority order:

| Signal | Mode |
|--------|------|
| `{EFFORT-DIR}/ticket.md` exists (Phase 0 output from `jira-ticket-to-markdown`, or hand-written) | **File mode** — read `ticket.md` as the primary source; use Jira MCP only to fill fields it omits. Its metadata table (status, assignee, story points) is a snapshot from when it was written — re-fetch those fields if the spec depends on them |
| User pastes raw text containing a title, description, or ticket body | **Parse mode** — extract from pasted content |
| User provides a ticket key and neither of the above exists | **Fetch mode** — retrieve from Jira via MCP |
| Pasted text **and** `ticket.md` both present | Use the pasted text as primary, but tell the human the two differ (if they do) — the `ticket.md` may contain hand edits they intended |

`ticket.md` is preferred over a fresh fetch because it may carry local
additions (doc paths, notes, images in the folder) that Jira does not have.

If there is no key, no pasted text and no `ticket.md`, ask: "Please share the Jira ticket — either the ticket key (e.g. CBSENTAPPS-1759) or the ticket content."

---

## Step 1 — Retrieve the full ticket payload

### Fetch mode (ticket ID provided)
Retrieve the issue with the Atlassian MCP:

```
mcp__claude_ai_Atlassian_MCP__getJiraIssue
  cloudId: <profile → jira.site, e.g. paramount.atlassian.net>
  issueIdOrKey: <KEY>
  view: "evidence"
  responseContentFormat: "markdown"
```

The hostname works as `cloudId`; you don't need `getAccessibleAtlassianResources`.
`view: "evidence"` returns the issue links and maps custom fields (acceptance
criteria, story points, sprint) to readable names. Don't list standard fields
in `fields`: that parameter takes custom-field IDs. From the response, take:

```
summary, description, issuetype.name, priority.name, status.name,
labels, components, assignee, reporter, created, updated,
customfield_* (scan for: acceptance criteria, story points, sprint),
subtasks, issuelinks (linked issues + relationship type),
attachment (filenames only — do not download)
```

If the MCP call fails or the ticket is not found, report the error clearly and
ask the user to confirm the ticket ID or paste the content manually.

### File mode (`ticket.md` in the effort folder)
Read `{EFFORT-DIR}/ticket.md` in full, plus any other docs or images in the
same folder (`doc-*.md`, attachments) — they are part of the ticket's context.
If the Atlassian MCP is available, fetch only the fields `ticket.md` lacks
(type, priority, labels, linked issues). If it is not available, proceed from
the file alone and mark the missing fields `[not provided]`.

### Parse mode (pasted text)
Extract as much structure as possible from the free text. Map it to the same
fields as above. Clearly mark any field as `[not provided]` if it cannot be
inferred.

---

## Step 2 — Extract and structure requirements

Parse the ticket into these five structured sections. Read the full description
carefully — acceptance criteria may appear as a dedicated Jira field OR as a
section heading (e.g. "## Acceptance Criteria", "**AC:**", "Done when:") inside
the description body. Both locations must be checked.

### 2a. Functional requirements
What the system must DO after this ticket is complete. Write as an enumerated
list of concrete, present-tense statements:
- "The PlayerCard component displays the video thumbnail, title, and duration."
- "The video detail screen fetches metadata via the content API Task node."

### 2b. Boundaries — what must NOT change
Infer from the ticket what is explicitly or implicitly out of scope:
- Screens, components, or `.brs` files not mentioned
- Behaviours that should remain identical
- Explicitly call out: "This ticket does NOT touch [X]."

### 2c. Acceptance criteria (as testable assertions)
Convert every AC item into a machine-readable assertion format:

```
GIVEN <precondition>
WHEN  <action or event>
THEN  <expected outcome>
```

If the ticket has no AC whatsoever, derive assertions from the functional
requirements and flag them as `[agent-derived — confirm]`.

### 2d. Metadata
```
Ticket ID:      APP-XXX
Type:           feature | bug | refactor | chore | spike
Priority:       Blocker | High | Medium | Low
Labels:         [list]
Linked tickets: [ID — relationship type]
Attachments:    [filename list, if any]
```

### 2e. Open questions
List every ambiguity found in the ticket. For each, provide a recommended
default assumption the agent will use if the human does not respond:

```
Q1: [Question text]
    → Recommended default: [assumption]
    → Impact if wrong: [what breaks or changes]
```

---

## Step 3 — Map impacted files

With VS Code / full repo access, scan the codebase to identify affected files.

### 3a. Orient using the repo profile
The profile tells you where things live in this repo, so you don't have to
guess from a generic Roku layout:
- `layout.roles`: which folder holds screens, widgets, tasks, models and
  services, and their base classes
- `layout.logic_placement`: in both known repos, a component's `.brs` sits
  beside its `.xml`, so an impacted component usually means two files
- `layout.shared_code`: helpers included via `<script>`. A change here
  ripples to every includer.
- `protected.vendored` / `protected.high_risk`: see 3d

Use the profile as a map, not as proof. Confirm each impacted path exists on
disk before listing it.

### 3b. Identify directly impacted files
Search by component name, screen name, API path, field name, and any other
identifiers mentioned in the ticket. For each file, record WHY it is impacted.
For a new file, name the existing file it will mirror (see the nearest-neighbour
rule in `roku-shared/repo-profile.md`). The planner will confirm the choice.

```
# cbs-roku example
components/views/widgets/grids/tiles/pregameTile.xml — Create (mirrors brandTile.xml)
components/views/widgets/grids/tiles/pregameTile.brs — Create
components/views/screens/browseScreen.brs            — Edit: observe the tile's selection field
components/tasks/content/loadCarouselPageTask.brs    — Edit: map the new API field

# video-roku example
components/controls/EventBadge.xml       — Create (mirrors BannerMsg.xml)
components/controls/EventBadge.brs       — Create
components/pages/ByTagPage.brs           — Edit: add the badge to the row item
components/services/BookmarkService.brs  — Edit: parse the new field
```

### 3c. Identify potentially impacted files (second-order)
Files that consume or depend on the directly impacted files. Flag these as
`[may need updating — verify during planning]`.

### 3d. Declare the no-touch list
Explicitly list files that must NOT be modified by this ticket. Always include
any `profile → protected.vendored` paths near the change. If a direct
impact falls on a `protected.high_risk` path, keep it in the direct list but
flag it, and add an open question if the ticket doesn't make that edit
clearly necessary.

---

## Step 4 — Produce spec.md

Assemble all extracted information into a single `spec.md` file. Use the
canonical template in `01-spec-template.md`.

Save the file as:
```
{EFFORT-DIR}/spec.md
```

If Step 0 found no effort folder, create it now using the naming rule in
`sdlc-08-checkpoint-gate` → "Shared pipeline conventions". Phase 1 is the only
phase allowed to create it. If you fetched the ticket from Jira or parsed
pasted text, also save the ticket content as `{EFFORT-DIR}/ticket.md`, so
that later phases and re-runs have the same source.

---

## Step 5 — Present for Checkpoint 1 approval

After saving `spec.md`, present it to the human with this framing:

```
## Checkpoint 1 — Spec review

I've completed ticket ingestion for [TICKET-ID]. Here's what I found:

**Source:** [ticket.md | Jira fetch | pasted text]
**Type:** [type]
**Requirements:** [N] functional requirements extracted
**Acceptance criteria:** [N] assertions ([X] from ticket, [Y] agent-derived)
**Impacted files:** [N] direct, [M] potential
**Open questions:** [N] (listed in spec)

Please review `spec.md` at `{EFFORT-DIR}/spec.md`.

To approve and proceed to Phase 2 (planning), reply: "approved" or "LGTM"
To request changes, describe what to fix and I'll update the spec.
```

**Do not proceed to `sdlc-02-roku-implementation-planner` until the human explicitly approves.**
Follow `sdlc-08-checkpoint-gate` for what counts as approval, change requests,
and ambiguous replies.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Jira MCP unavailable | Fall back to parse mode; note MCP was unavailable in spec metadata |
| Ticket not found in Jira | Ask user to confirm ID or paste content |
| Description is very short (<3 sentences) | Flag all requirements as `[agent-derived — confirm]`; increase open questions scrutiny |
| No acceptance criteria anywhere | Derive from requirements; mark ALL as `[agent-derived — confirm]` |
| No repo profile | Draft one with `roku-shared/repo-discovery.md` and get it confirmed before file mapping |
| Codebase disagrees with the profile (a path or role folder that doesn't exist) | Tell the human what differs, propose the profile correction, and map files using what is actually on disk |

---

## Reference files

- `01-spec-template.md` — Canonical `spec.md` output template (read during Step 4)
- `~/.claude/skills/roku-shared/repo-profile.md` — How to load and apply the repo profile; nearest-neighbour rule (read during Step 0)
- `~/.claude/skills/roku-shared/repo-discovery.md` — Drafting a profile for a repo that has none (only if needed)
