---
name: jira-ticket-to-markdown
description: >
  Fetch a Jira ticket from its URL (or key, e.g. CBSENTAPPS-1556) and write a
  faithful copy of it to the repo's effort folder (always
  .agent/efforts/<type>-<KEY>/, nested under epic-<EPIC-KEY>/ when applicable)
  as a ticket.md that follows ticket-template.md (in this skill's folder).
  Also serves as the optional Phase 0 of the Roku ticket-to-PR SDLC — Phase 1
  (sdlc-01-jira-ticket-ingestion) reads the ticket.md it writes. Use when asked
  to pull, import, save, mirror, or "create a ticket.md / markdown file" for a
  Jira ticket or epic, e.g. "pull down CBSENTAPPS-1759", "make a ticket file
  for this story", or "save this epic as markdown". This skill only
  transcribes: do not use it to analyze a ticket, write a spec, or start
  implementation (that is sdlc-01-jira-ticket-ingestion), or to estimate or
  break down work (that is spike).
---

# Jira ticket → markdown

Given a Jira ticket URL, fetch the ticket and write it to a `ticket.md` that follows the repo's ticket template.

This is a faithful transcription, not an analysis. It doubles as the optional
**Phase 0** of the Roku SDLC: `sdlc-01-jira-ticket-ingestion` reads the
`ticket.md` written here as its primary source, and `ticket.md` is reviewed as
part of Checkpoint 1 — there is no checkpoint for this skill. After writing,
mention that the user can run Phase 1 next if they intend to implement the
ticket.

## Arguments
- A Jira URL (e.g. `https://paramount.atlassian.net/browse/CBSENTAPPS-1556`, or a board URL with `?selectedIssue=CBSENTAPPS-1556`) or a bare key (`CBSENTAPPS-1556`).
- If neither is given, ask for one. Do not guess a key.

## Steps

1. **Parse the URL.**
   - Issue key: the `/browse/<KEY>` path segment, or the `selectedIssue` query param. It matches `[A-Z][A-Z0-9]+-\d+`.
   - Site: the URL host (e.g. `paramount.atlassian.net`). Pass it as `cloudId`. If no URL was given, default to `paramount.atlassian.net`.

2. **Fetch the ticket** with the Atlassian MCP:
   ```
   mcp__claude_ai_Atlassian_MCP__getJiraIssue
     cloudId: <site>
     issueIdOrKey: <KEY>
     view: "full"
     responseContentFormat: "markdown"
   ```
   `view: "full"` returns every field, including issue links and custom fields (acceptance criteria, story points) mapped to readable names. Don't pass `fields: ["*all"]`; the tool marks that as the expensive route.
   - Also get the remote issue links (Confluence/doc links). This is not a primary tool: call `discover` with a goal like "get remote issue links for a Jira issue", then run the returned operation with `executeRead`. If nothing suitable comes back, skip remote links and say so in the report.
   - For an epic, get its children with `searchJiraIssuesUsingJql` using `parent = <KEY> ORDER BY rank`. Fetch key, summary, issuetype, status, assignee and story points.
   - If the Atlassian tools are unavailable or unauthorized, tell the user the claude.ai Atlassian connector needs to be authorized, and stop. Do not write a file from memory.

3. **Choose the output path** under the effort root, which is always `.agent/efforts/` in the repo root (regardless of the repo profile):
   - Folder name: `<type>-<KEY>`. The type is the lowercase issue type (`story`, `bug`, `spike`, `epic`, `task`); the key is the full Jira key. Example: `story-CBSENTAPPS-1814`.
   - File name: `ticket.md`. For epics, use `epic-ticket.md`.
   - If the ticket has a parent epic, nest the folder inside `epic-<EPIC-KEY>/`. Example: `.agent/efforts/epic-CBSENTAPPS-1241/story-CBSENTAPPS-1840/ticket.md`. Standalone: `.agent/efforts/story-CBSENTAPPS-1234/ticket.md`.
   - Before writing, Glob for an existing folder or file for this ticket key, such as `.agent/efforts/**/*<KEY>*` (also search any `effort.legacy_roots`). If a `ticket.md` already exists, show the user what differs and ask before overwriting.

4. **Read the template** at `ticket-template.md` in this skill's folder and fill it in:
   - Title: `# <KEY>: <summary exactly as in Jira>`. Second line: `## https://<site>/browse/<KEY>`.
   - Keep the sections that match the issue type, as listed in the template's comment block, and delete the rest. Delete the comment block itself. Remove `---` separators that no longer separate anything.
   - Map the Jira description into the template sections. Keep the author's wording, tables, code blocks and links. Re-head or re-order content, but do not paraphrase it away. If content doesn't fit a template section, put it under **Other information**. Never drop it.
   - **Acceptance criteria**: if the description already has them, use them as `- [ ]` checkboxes. If it has none, write `- [ ] _None in Jira — add before starting._` and do not make any up.
   - **Related**: list issue links as `<KEY> — <link type>` (e.g. blocks, is blocked by, relates to) along with the parent epic, sub-tasks and remote links.
   - **Child tickets** (epics only): build the table from the JQL results.
   - Add a short metadata block under the title link, using only the fields that are set:
     ```markdown
     | Type | Status | Priority | Assignee | Reporter | Story points | Labels | Parent |
     | ---- | ------ | -------- | -------- | -------- | ------------ | ------ | ------ |
     ```
   - Include comments only if they add requirements or decisions, under **Other information** as `- <author>, <YYYY-MM-DD>: <comment>`. Skip comments that are only status chatter.
   - Do not invent root causes, file paths, scope or Roku platform notes. If a template section's type applies but Jira has nothing for it, delete the section. Do not leave `[placeholder]` text in it.

5. **Write the file** and report the path back as a clickable link. Also report:
   - template sections left empty or removed because Jira had no content for them (especially missing acceptance criteria);
   - whether an existing file was overwritten or a new folder was created.
