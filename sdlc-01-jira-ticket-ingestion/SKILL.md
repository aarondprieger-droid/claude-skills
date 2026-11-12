---
name: sdlc-01-jira-ticket-ingestion
description: >
  Phase 1 of the Roku ticket-to-PR SDLC. Ingests a Jira ticket — either by
  fetching it from Jira by ID (e.g. "APP-123") or by parsing pasted ticket text —
  and produces a structured spec.md that the human must approve before any
  planning or code generation begins. Use this skill whenever a user provides a
  Jira ticket ID, pastes ticket content, or says anything like "start on this
  ticket", "pick up APP-123", "kick off the workflow for this ticket", or
  "ingest this Jira issue". If a ticket.md already exists in the effort folder
  (from the optional Phase 0, sdlc-00-jira-ticket-creation), it is read as the
  primary source. Phase 1 must complete before Phases 2–7 — every later phase
  depends on the approved spec.md.
---

# Skill: sdlc-01-jira-ticket-ingestion

Phase 1 of the Roku Ticket-to-PR SDLC. Transforms a raw Jira ticket into a
reviewed, human-approved `spec.md` that becomes the contract for all downstream
phases (planning, code generation, testing, PR staging).

**Pipeline position:** Phase 1 of 7 → receives `ticket.md` from optional Phase 0 (if present) → output feeds `sdlc-02-roku-implementation-planner`

**Effort folder and branch rules:** see `sdlc-08-checkpoint-gate` → "Shared
pipeline conventions". `{EFFORT-DIR}` below means the folder resolved by
those rules.

---

## Step 0 — Resolve the effort folder and input mode

Get the ticket key from the user's message (a bare number like `1759` means
`CBSENTAPPS-1759`). Then resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate`.
If no folder exists yet, you will create one in Step 4 — note the name you
plan to use, but don't create it until then.

Then identify how the ticket content is provided, in this priority order:

| Signal | Mode |
|--------|------|
| `{EFFORT-DIR}/ticket.md` exists (Phase 0 output, or hand-written) | **File mode** — read `ticket.md` as the primary source; use Jira MCP only to fill fields it omits (Phase 0 deliberately leaves out volatile metadata such as status, assignee, story points) |
| User pastes raw text containing a title, description, or ticket body | **Parse mode** — extract from pasted content |
| User provides a ticket key and neither of the above exists | **Fetch mode** — retrieve from Jira via MCP |
| Pasted text **and** `ticket.md` both present | Use the pasted text as primary, but tell the human the two differ (if they do) — the `ticket.md` may contain hand edits they intended |

`ticket.md` is preferred over a fresh fetch because it may carry local
additions (doc paths, notes, images in the folder) that Jira does not have.

If there is no key, no pasted text and no `ticket.md`, ask: "Please share the Jira ticket — either the ticket key (e.g. CBSENTAPPS-1759) or the ticket content."

---

## Step 1 — Retrieve the full ticket payload

### Fetch mode (ticket ID provided)
Use the Atlassian MCP connector to retrieve the issue. Fetch all of these fields:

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

### 3a. Understand the repo layout first
Read the top-level directory structure. Locate:
- `components/` — SceneGraph `.xml` component files
- `source/` — BrightScript `.brs` logic files
- `images/`, `fonts/`, `locale/` — static assets
- Any test directory (`tests/`, `__tests__/`, `spec/`)
- `manifest` — channel metadata

For reference on standard Roku repo conventions, see:
`01-roku-repo-conventions.md`

### 3b. Identify directly impacted files
Search by component name, screen name, and any specific identifiers mentioned
in the ticket. For each file, record WHY it is impacted:

```
components/PlayerCard.xml    — New component to create
source/PlayerCardLogic.brs   — New logic file to create
components/HomeScreen.xml    — Edit: add PlayerCard as child node
source/HomeScreenLogic.brs   — Edit: wire observer for PlayerCard field
```

### 3c. Identify potentially impacted files (second-order)
Files that consume or depend on the directly impacted files. Flag these as
`[may need updating — verify during planning]`.

### 3d. Declare the no-touch list
Explicitly list files that must NOT be modified by this ticket.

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

**Do not proceed to `sdlc-02-roku-implementation-planner` until the human explicitly approves.** Approval phrases to recognise: "approved", "LGTM", "looks good", "proceed", "go ahead", "ship it". Any other response should be treated as a request for changes.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Jira MCP unavailable | Fall back to parse mode; note MCP was unavailable in spec metadata |
| Ticket not found in Jira | Ask user to confirm ID or paste content |
| Description is very short (<3 sentences) | Flag all requirements as `[agent-derived — confirm]`; increase open questions scrutiny |
| No acceptance criteria anywhere | Derive from requirements; mark ALL as `[agent-derived — confirm]` |
| Codebase has unusual structure | Note deviation from standard layout; ask human to confirm component/source paths before file mapping |

---

## Reference files

- `01-spec-template.md` — Canonical `spec.md` output template (read before Step 5)
- `01-roku-repo-conventions.md` — Standard Roku channel repo layout reference (read during Step 4)
