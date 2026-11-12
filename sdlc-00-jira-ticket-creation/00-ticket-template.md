# ticket.md Template

Canonical layout for the `ticket.md` produced by `sdlc-00-jira-ticket-creation`.
Sections in `{braces}` are filled from Jira; any section with no content is
omitted entirely.

---

```markdown
# {summary}
## [{KEY}](https://paramount.atlassian.net/browse/{KEY})

{description — converted to GitHub-flavored markdown, author's headings and
structure preserved}

## Acceptance Criteria
{only if AC lives in a separate Jira field; otherwise omit}

## Attachments
- {filename or repo-relative path if the file exists in the output folder}

## Links
- Parent: [{PARENT-KEY}](https://paramount.atlassian.net/browse/{PARENT-KEY}) — {parent summary}
- {relationship}: [{LINKED-KEY}](https://paramount.atlassian.net/browse/{LINKED-KEY}) — {linked summary}
```

---

## Example

From `CBSENTAPPS-1759`
(`.vscode/efforts/epic-1223-ent-pregame/story-1759_7_Pre-game_Tile_Label_Update/ticket.md`):

```markdown
# [CBS CTV] [Roku] [Step 7] Pre-game Tile Label Update
## [CBSENTAPPS-1759](https://paramount.atlassian.net/browse/CBSENTAPPS-1759)

Update the **Live & Upcoming event tile** when an event is within 60 minutes of its scheduled start time and has not yet gone live.

## Trigger
The event enters the **Pregame** state when:
- `current_time` is within 60 minutes of `start_time`, and
- The event is not yet live.

## Requirements
When an event enters the Pregame state:
- Replace the normal upcoming metadata (e.g., MON, 2:50 PM) with a two-line treatment:
    - **Line 1**: Pregame
    - **Line 2**: Event at [formatted start_time]
...

## Attachments
- .vscode/efforts/epic-1223-ent-pregame/story-1759_7_Pre-game_Tile_Label_Update/image.webp
```
