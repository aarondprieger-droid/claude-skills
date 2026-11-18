---
name: sdlc-00-jira-ticket-creation
description: >
  Optional Phase 0 of the Roku ticket-to-PR SDLC. Given a Jira ticket key
  (e.g. "CBSENTAPPS-1759") and an output folder, fetches the ticket from Jira
  and writes a clean, human-readable ticket.md into that folder. Use this skill
  when the user says things like "create the ticket.md for CBSENTAPPS-1759",
  "pull down ticket 1759", or "make a ticket file for this story". This skill
  does NOT analyze the ticket or produce spec.md — that is Phase 1
  (sdlc-01-jira-ticket-ingestion), which can consume the ticket.md produced here.
---

# Skill: sdlc-00-jira-ticket-creation

Optional Phase 0 of the Roku Ticket-to-PR SDLC. Mirrors a Jira ticket into a
local `ticket.md` so the effort folder has a stable, reviewable copy of the
ticket that downstream phases (starting with `sdlc-01-jira-ticket-ingestion`) can read.

**Pipeline position:** Phase 0 (optional) → output feeds `sdlc-01-jira-ticket-ingestion`

This skill is a faithful transcription, not an analysis. Do not add
requirements, acceptance criteria, or interpretation that is not in the ticket.

---

## Step 0 — Gather inputs

Two inputs are required:

| Input | Example |
|-------|---------|
| Ticket key | `CBSENTAPPS-1759` |
| Output folder | `.agent/efforts/epic-CBSENTAPPS-1223/story-CBSENTAPPS-1759` |

The effort root is always `.agent/efforts/` (see `sdlc-08-checkpoint-gate` →
"The effort folder"). Folders are named `<type>-<TICKET-KEY>`, nested under
`epic-<EPIC-KEY>/` when the ticket has a parent epic. The Jira project comes
from the repo profile (`.claude/roku-repo-profile.md` → `jira.project_key`).

- If only a number is given (e.g. `1759`), assume the `profile → jira.project_key` prefix (`CBSENTAPPS-`).
- The output folder is **pre-created and supplied by the user**. Do not invent
  or create it. If no folder is supplied, look under `.agent/efforts/` (recursively, plus any `effort.legacy_roots`) for a
  single existing folder whose name contains the full ticket key
  (e.g. `story-CBSENTAPPS-1759`). If exactly one matches, confirm it with the user; if
  none or several match, ask the user for the folder path.
- If the supplied folder does not exist, stop and ask — do not create it.

---

## Step 1 — Fetch the ticket from Jira

Use the Atlassian MCP connector:

1. Get the cloud ID via `getAccessibleAtlassianResources` (the site is
   `https://paramount.atlassian.net`).
2. Call `getJiraIssue` with:
   - `issueIdOrKey`: the ticket key
   - `responseContentFormat`: `"markdown"`
   - `fields`: `summary, description, issuetype, status, priority, labels,
     parent, issuelinks, attachment, subtasks` plus any custom field that holds
     acceptance criteria (pass `"*all"` and `expand: "names"` if you need to
     locate it).

If the MCP call fails or the ticket is not found, report the error and ask the
user to confirm the key or paste the ticket content. If the Atlassian connector
is not authenticated, tell the user it must be authorized in their claude.ai
connector settings.

---

## Step 2 — Check for an existing ticket.md

If `{output-folder}/ticket.md` already exists, show the user a short summary of
how it differs from the Jira content and ask whether to overwrite it. Hand
edits in an existing `ticket.md` (local doc paths, notes) may be intentional —
never silently overwrite.

---

## Step 3 — Write ticket.md

Build the file using `00-ticket-template.md`. Rules:

- **Title:** `# {summary}` exactly as in Jira.
- **Key line:** `## [{KEY}](https://paramount.atlassian.net/browse/{KEY})`
- **Body:** the Jira description converted to clean GitHub-flavored markdown.
  Preserve the author's headings, lists, nesting, bold/italics, and code
  formatting. Wrap field names, API paths, and identifiers in backticks when
  the source formats them as code/monospace.
- **Acceptance criteria:** if they live in a separate Jira custom field
  (not in the description), append them under an `## Acceptance Criteria`
  heading. If they are already in the description, do not duplicate them.
- **Attachments / images:** list attachment filenames under `## Attachments`.
  Do not download them. If a matching file already exists in the output
  folder (e.g. `image.webp`), reference its repo-relative path instead.
- **Linked issues / parent:** include under `## Links` only if present.
- **Omit empty sections.** Do not emit `[not provided]` placeholders —
  this file is a copy of the ticket, not a spec.
- Do not include assignee, reporter, dates, status, or other volatile metadata.

Save to `{output-folder}/ticket.md`.

---

## Step 4 — Report

Reply briefly:

```
Created {output-folder}/ticket.md from {KEY} — "{summary}".
Sections: {list of top-level sections written}
Attachments not downloaded: {filenames, if any}

Next step (optional): run sdlc-01-jira-ticket-ingestion to produce spec.md.
```

No approval checkpoint is required for this phase — `ticket.md` is a direct
copy of Jira and is reviewed as part of Checkpoint 1 in `sdlc-01-jira-ticket-ingestion`.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Atlassian MCP unavailable / unauthenticated | Tell the user to authorize the Atlassian connector, or paste the ticket content to transcribe instead |
| Ticket not found | Ask the user to confirm the key |
| Output folder missing or not supplied | Ask for the path; never create it |
| `ticket.md` already exists | Summarize differences and ask before overwriting |
| Description empty | Write title + key line only and tell the user the ticket has no description |

---

## Reference files

- `00-ticket-template.md` — Canonical `ticket.md` layout
