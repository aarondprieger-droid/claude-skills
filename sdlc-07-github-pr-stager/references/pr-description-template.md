# PR Description Template

Canonical format for all PRs produced by `sdlc-07-github-pr-stager`.
Fill every section. Remove placeholder text before opening the PR.

---

```markdown
## [TICKET-ID] [Ticket summary]

### What changed
<!-- One bullet per file or logical change group. -->
<!-- Each bullet should complete the sentence "This PR..." -->
- Adds `[path]` — [one-sentence purpose]
- Edits `[path]` — [what changed and why]

### Why
<!-- 2–3 sentences. The user/business reason, not the technical implementation. -->
<!-- Source: Jira ticket description / motivation section. -->
[Motivation from ticket]

### Test plan

**Automated (roca):**
<!-- One line per test case. Format: TEST-N (covers AC-N): [description] -->
- TEST-1 (covers AC-1): [description]
- TEST-2 (covers AC-2): [description]

**Manual QA (on-device):**
<!-- Items that cannot be tested in roca. Reviewer verifies after merging. -->
<!-- Includes runtime-only ACs from review-report.md. -->
<!-- If none: "None." -->
- [Verification step and how to check it]

### Assumptions & deviations

**Resolved open questions:**
<!-- From spec.md open questions — what was assumed and why. -->
<!-- If none: "None." -->
- [Question] → [resolution / assumption made]

**Deviations from plan:**
<!-- From deviations.md AGENT NOTEs — what differed from plan.md and why. -->
<!-- If none: "None." -->
- [What the plan said] → [what was done instead] — [reason]

**Deferred review findings:**
<!-- From review-report.md "Deferred findings" — Required findings knowingly left open. -->
<!-- If none: "None." -->
- R-N [summary] (`[path]:[line]`) — [reason] — follow-up: [ticket ID or "none"]

### Linked ticket
<!-- Use "Resolves" if ticket closes on merge, "Relates to" for sub-tasks. -->
Resolves [TICKET-ID]: [full Jira ticket URL]
```

---

## Title format

```
[TICKET-ID] [Ticket summary — verbatim from Jira]
```

Keep under 72 characters. GitHub truncates long titles in the PR list view.

If the ticket summary is very long, truncate naturally at a word boundary and
add "..." — do not paraphrase. Examples:

```
APP-123 Add ContentCell component to home screen grid
APP-456 Fix thumbnail aspect ratio on 4K displays
APP-789 Refactor FetchContentTask error handling
```

---

## Section guidance

### What changed — what makes a good bullet

✅ Good — specific, locates the change, explains the purpose:
```
- Adds `components/cells/ContentCell.xml` — new grid cell component with
  title, thumbnail, and duration interface fields
```

❌ Too vague — reviewer can't locate the change or understand the scope:
```
- Added new component
- Updated logic file
```

❌ Too implementation-heavy — belongs in a code comment, not a PR description:
```
- Modified `init()` to call `observeFieldScoped` on the content field and
  cache `m.titleLabel` reference before registering the onContentChange
  callback which calls getData() and guards against invalid...
```

### Why — what to include

- The user-facing or business reason for the change
- What was broken or missing before (for bugs)
- What user action or screen this enables (for features)
- Do NOT describe how the code works — that's what the diff is for

### Manual QA — how specific to be

Each item should tell a reviewer exactly:
1. How to reproduce the scenario (sideload, navigate to X, perform Y)
2. What to look for (the expected visual or behavioural outcome)

❌ Too vague:
```
- Check that ContentCell looks right
```

✅ Specific enough to act on:
```
- Sideload build on a Roku device. Navigate to the home screen. Confirm
  each ContentCell displays a thumbnail at 320×180 without letterboxing,
  a white title label below it, and a grey duration string in the
  bottom-right corner.
```
