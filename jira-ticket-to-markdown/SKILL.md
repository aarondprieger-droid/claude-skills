---
name: jira-ticket-to-markdown
description: Fetch a Jira ticket from its URL (or key, e.g. CBSENTAPPS-1556) and write it to .vscode/efforts as a ticket.md that follows ticket-template.md (in this skill's folder). Use when asked to pull, import, save, or create a markdown file for a Jira ticket.
---

# Jira ticket → markdown

Given a Jira ticket URL, fetch the ticket and write it to a `ticket.md` that follows the repo's ticket template.

## Arguments
- A Jira URL (e.g. `https://paramount.atlassian.net/browse/CBSENTAPPS-1556`, or a board URL with `?selectedIssue=CBSENTAPPS-1556`) or a bare key (`CBSENTAPPS-1556`).
- If neither is given, ask for one. Do not guess a key.

## Steps

1. **Parse the URL.**
   - Issue key: the `/browse/<KEY>` path segment, or the `selectedIssue` query param. It matches `[A-Z][A-Z0-9]+-\d+`.
   - Site: the URL host (e.g. `paramount.atlassian.net`). Pass it as `cloudId`. If no URL was given, default to `paramount.atlassian.net`.

2. **Fetch the ticket** with the Atlassian MCP:
   ```
   mcp__claude_ai_Atlassian__getJiraIssue
     cloudId: <site>
     issueIdOrKey: <KEY>
     fields: ["*all"]
     responseContentFormat: "markdown"
   ```
   - Also call `getJiraIssueRemoteIssueLinks` to get Confluence/doc links.
   - For an epic, get its children with `searchJiraIssuesUsingJql` using `parent = <KEY> ORDER BY rank`. Fetch key, summary, issuetype, status, assignee and story points.
   - If the Atlassian tools are unavailable or unauthorized, tell the user the claude.ai Atlassian connector needs to be authorized, and stop. Do not write a file from memory.

3. **Choose the output path** under `.vscode/efforts/`:
   - Folder name: `<type>-<NUMBER>-<Short_Name>`. The type is the lowercase issue type (`story`, `bug`, `spike`, `epic`, `task`). `Short_Name` is 2–6 words from the summary, in `Title_Case_With_Underscores`, with bracket prefixes like `[S/N CTV] [Roku]` removed. Example: `story-1814-Channel_Id_Mismatch`.
   - File name: `ticket.md`. For epics, use `epic-ticket.md`.
   - If the ticket's parent epic already has a folder (`.vscode/efforts/epic-<NUMBER>*`), nest the new folder inside it. Example: `epic-1241/story-1840-.../ticket.md`.
   - Before writing, Glob for an existing folder or file for this ticket number, such as `.vscode/efforts/**/*<NUMBER>*`. If a `ticket.md` already exists, show the user what differs and ask before overwriting.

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
