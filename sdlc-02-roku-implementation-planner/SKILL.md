---
name: sdlc-02-roku-implementation-planner
description: >
  Phase 2 of the Roku ticket-to-PR SDLC. Takes an approved spec.md from
  sdlc-01-jira-ticket-ingestion and produces a concrete, file-level implementation
  plan (plan.md) that the human must approve before any code is written.
  Covers file creation/edit/delete decisions, SceneGraph component design,
  BrightScript module breakdown, Task node design, test surface definition,
  and a PR description skeleton. Use this skill whenever the user approves
  a Phase 1 spec and says anything like "proceed to planning", "start Phase 2",
  "create the plan", or "LGTM" after a spec review. Always runs after
  sdlc-01-jira-ticket-ingestion and before sdlc-03-roku-code-generator. Never generate or
  modify code — this phase is planning only.
---

# Skill: sdlc-02-roku-implementation-planner

Phase 2 of the Roku Ticket-to-PR SDLC. Converts an approved `spec.md` into a
reviewed, human-approved `plan.md` that becomes the exact execution contract
for `sdlc-03-roku-code-generator`.

**Pipeline position:** Phase 2 of 7 → receives approved `spec.md` → output feeds `sdlc-03-roku-code-generator`

**Hard constraint:** This skill produces plans, not code. Do not create, edit,
or delete any source files during this phase. The only file written is
`plan.md`.

---

**Effort folder and branch rules:** see `sdlc-08-checkpoint-gate` → "Shared
pipeline conventions".

---

## Step 0 — Load the approved spec

Resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate`, then load:
```
{EFFORT-DIR}/spec.md
```

If the ticket is not clear from context, ask the user: "Which ticket are we
planning? Please confirm the ticket ID." Do not create the folder — if it or
`spec.md` is missing, Phase 1 has not run.

Read the full spec before proceeding. Extract and hold in working memory:
- Ticket ID, type, and priority
- All functional requirements
- All acceptance criteria (GIVEN/WHEN/THEN assertions)
- The direct impacted file list and no-touch list
- All resolved open questions (and any still unresolved)

If any open questions from the spec are still marked unresolved, surface them
now and ask the human to resolve them before continuing. Do not assume defaults
silently at this stage — the spec approval was the moment for that.

---

## Step 2 — Scan the codebase for conventions

Before designing anything, read the existing codebase to understand patterns
already in use. This prevents the plan from introducing inconsistent styles.

### 2a. File and naming conventions
- List all files in `components/screens/`, `components/cells/`, `components/dialogs/`,
  and `source/` (logic files are flat — no subfolders under source/)
- Identify naming patterns: suffixes in use (`Screen`, `Cell`, `Dialog`, `Logic`, `Task`, `Utils`, `Api`)
- Confirm the pairing rule: `.xml` in its type subfolder, `.brs` flat in `source/`
- Note any files that deviate from this structure (Task `.xml` files may live at `components/` root)

### 2b. Component structure patterns
Read 1–2 existing `.xml` component files that are most similar to what this
ticket requires. Identify:
- How `<interface>` fields are declared (names, types, aliases used)
- How `<script>` tags reference logic files
- Whether `<children>` or code-driven children are preferred
- Indentation and formatting style

### 2c. BrightScript patterns
Read the paired `.brs` files for those same components. Identify:
- `init()` function structure
- How observers are set up (`observeField` vs `observeFieldScoped`)
- How Task nodes are created and their result fields observed
- Error handling patterns
- Whether utility functions are inlined or imported from shared files

### 2d. Task node patterns (if ticket involves async work)
Read 1 existing Task node pair (`.xml` + `.brs`) if one exists. Identify:
- How `input` and `output` fields are typed
- How the `run()` function is structured
- How the calling component creates the task and observes completion

Document all conventions found. These become the **style baseline** that
`sdlc-03-roku-code-generator` must follow. Save them in the plan.

For detailed BrightScript + SceneGraph design patterns, see:
`02-brightscript-patterns.md`

---

## Step 3 — Build the file plan

Produce a precise, ordered list of every file operation this ticket requires.
This is the core deliverable the code generator executes against.

### 3a. Classify each file operation

For every file in the spec's impacted list, assign one of:

| Operation | Meaning |
|-----------|---------|
| `CREATE` | New file that does not exist |
| `EDIT` | Existing file that needs modification |
| `DELETE` | File to be removed (rare — confirm explicitly) |
| `VERIFY` | File to read and confirm is untouched (no-touch list) |

### 3b. Order by dependency

Files must be listed in the order the code generator should work through them.
The rule: a file that is *consumed by* another must be created/edited first.

Typical order for a feature:
1. New shared utility `.brs` (if any) — other files may depend on it
2. New Task node `.xml` + `.brs` pair (if async work needed)
3. New component `.xml` — defines the interface
4. New component logic `.brs` — implements the interface
5. Edited parent component `.xml` — adds the new component as a child
6. Edited parent logic `.brs` — wires observers and handles events
7. `manifest` (if version bump or new permissions needed)

### 3c. For each file, write a precise change description

**For CREATE files:**
```
CREATE components/[screens|cells|dialogs]/[Name].[Screen|Cell|Dialog].xml
  Purpose: [One sentence]
  Extends: [Group | Rectangle | Label | etc.]
  Interface fields:
    - [fieldName] (type: [string|integer|boolean|array|node|assocarray])
      direction: [in|out|both], observer: [yes|no]
      purpose: [what it carries]
  Children: [static layout description or "none — code-driven"]
  Script: source/[Name]Logic.brs

CREATE source/[Name]Logic.brs
  Purpose: [One sentence]
  Functions to implement:
    - init() — [what it sets up]
    - [onFieldName](event) — [what it handles]
    - [helperFunction]() — [what it does]
  Observers to register:
    - m.top.observeFieldScoped("[fieldName]", "[handlerName]")
  Task nodes created: [TaskName or none]
```

**For EDIT files:**
```
EDIT source/[Name].brs
  Reason: [Why this file needs to change]
  Changes:
    - Add function [name]() — [purpose]
    - Modify function [name]() — [what changes and why]
    - Add observer for [fieldName] → [handlerName]
  Lines/sections affected: [describe location, e.g. "inside init()", "new function after line ~45"]
  Must NOT change: [anything in this file that must remain untouched]
```

**For VERIFY files (no-touch list):**
```
VERIFY [path]
  Confirm: no edits made
  Risk if accidentally modified: [what would break]
```
---

## Step 4 — Produce plan.md

Read `02-plan-template.md` and fill every section: conventions observed (Step
2), the file plan (Step 3), the test surface, the PR description skeleton, and
the **Branch** section.

**Branch section.** Phase 3 creates the branch and Phases 4, 6 and 7 work
against it, so the plan is where it is decided:
- **Branch name:** `feature/<TICKET-ID>-<short-slug>` (`fix/…` for bugs), per
  `sdlc-08-checkpoint-gate`. Check `git branch -a --list "*<TICKET#>*"` first —
  if a branch for this ticket already exists (for example from a previous
  attempt), record that one and flag it at the checkpoint instead of
  inventing a second.
- **Base branch:** `develop` unless the ticket or the human says otherwise.

Save to:
```
{EFFORT-DIR}/plan.md
```

---

## Step 5 — Present for Checkpoint 2 approval

Present the plan with this framing:
```markdown
## Checkpoint 2 — Plan review

Planning complete for [TICKET-ID]. Here's the summary:

**Branch:** [branch-name] (base: [base-branch]) [— already exists, if so]
**Files:** [N] to create, [M] to edit, [P] on no-touch list
**Test cases:** [N] defined, covering [M] acceptance criteria
**Open items:** [N] (listed in plan) or "none"

Please review `plan.md` at `{EFFORT-DIR}/plan.md`.

To approve and proceed to Phase 3 (code generation), reply: "approved" or "LGTM"
To request changes, describe what to fix and I'll update the plan.
```

**Do not proceed to `sdlc-03-roku-code-generator` until the human explicitly approves.**
Approval phrases: "approved", "LGTM", "looks good", "proceed", "go ahead".
Any other response = change request.

---

## Error handling

| Situation | Action |
|-----------|--------|
| spec.md not found | Ask user to confirm ticket ID; do not guess the path |
| Open questions still unresolved in spec | Surface them explicitly; do not assume defaults |
| Ticket type is `spike` | Note that spikes produce a findings document, not a code plan; ask human how to proceed |
| Ticket touches `main.brs` | Flag as high-risk; add explicit warning in plan and recommend extra reviewer |
| No existing components to read for conventions | Note that conventions are TBD; write plan with explicit style decisions for human to confirm |
| File in spec impacted list does not exist on disk | Flag as discrepancy; ask human whether it should be CREATE instead of EDIT |

---

## Reference files

- `02-plan-template.md` — Canonical `plan.md` output template (read during Step 4)
- `02-brightscript-patterns.md` — BrightScript + SceneGraph design patterns reference (read during Step 2)
