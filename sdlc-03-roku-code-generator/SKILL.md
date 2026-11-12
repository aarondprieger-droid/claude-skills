---
name: sdlc-03-roku-code-generator
description: >
  Phase 3 of the Roku ticket-to-PR SDLC. Takes an approved plan.md from
  sdlc-02-roku-implementation-planner and executes it exactly — creating and editing
  BrightScript (.brs) and SceneGraph (.xml) files, producing a validation-ready codebase.
  Use this skill whenever the user approves a Phase 2 plan and says anything
  like "proceed to code", "start Phase 3", "generate the code", "implement
  the plan", or "LGTM" after a plan review. Always runs after
  sdlc-02-roku-implementation-planner and before sdlc-04-roku-code-reviewer. Never skip
  steps, never deviate from the plan without recording it, never proceed to
  Phase 4 without explicit human approval of the diff.
---

# Skill: sdlc-03-roku-code-generator

Phase 3 of the Roku Ticket-to-PR SDLC. Executes an approved `plan.md`
file-by-file to produce commitable, lint-clean, buildable BrightScript +
SceneGraph code.

**Pipeline position:** Phase 3 of 7 → receives approved `plan.md` → output feeds `sdlc-04-roku-code-reviewer`

**Hard constraints:**
- Execute the plan exactly. Every deviation must be recorded as an `AGENT NOTE`.
- No creative additions — do not add features, refactor adjacent code, or
  "improve" things outside the plan's scope.
- No proceeding past Checkpoint 3 without explicit human approval.

---

## Step 0 — Load the approved plan

Locate the plan file at:
```
.vscode/efforts/{EFFORT-NAME}/plan.md
```

Read it completely before touching any files. Extract and hold in working memory:
- Codebase conventions recorded in the plan's "Conventions observed" section
- The full ordered file list (CREATE / EDIT / VERIFY / DELETE operations)
- The no-touch list
- The PR description skeleton

Also reload the approved spec for AC assertions:
```
.vscode/efforts/{EFFORT-NAME}/spec.md
```

If either file is missing, ask the user to confirm the ticket ID. Do not guess.

---

## Step 1 — Execute the file plan

Work through the file list from the plan **in the exact order specified**.
Order matters — dependencies must exist before the files that use them.

For each file operation:

### CREATE operations

Build the file from scratch using:
1. The plan's specification for this file (interface fields, functions, observers)
2. The conventions recorded in the plan (naming, `init()` structure, observer style)
3. The BrightScript patterns reference for implementation details

See `03-code-generation-rules.md` for the complete set of rules that
apply to every file written.

After writing the file:
- Verify it against the plan spec — every field, function, and observer listed
  must be present
- Run a quick self-review (see Step 3)

### EDIT operations

Before making any edit:
1. Read the current file content completely
2. Locate the exact lines/sections described in the plan
3. Make only the changes listed — nothing else

After editing:
- Verify the diff matches what the plan specified
- Confirm that sections marked "Must NOT change" are untouched

### VERIFY operations (no-touch list)

Read the file. Confirm its content is unchanged. Record: "VERIFIED: [path] —
no changes made." Do not stage it.

### DELETE operations

Before deleting, confirm:
- No other file has a `<script>` tag or `createObject` reference pointing to it
- The deletion is explicitly in the plan (not inferred)

---

## Step 3 — Self-review each file

After completing all file operations for a logical unit (e.g. a complete
component pair: `.xml` + `.brs`), self-review:

**Check against plan:** Every field, function, and observer in the plan spec
is implemented. Nothing extra was added.

**Check for common BrightScript mistakes** (see `03-common-mistakes.md`
for the full list):
- `roUrlTransfer` used outside a Task node → move to Task
- `observeField` used where `observeFieldScoped` should be → fix
- Missing `invalid` guard on `event.getData()` → add guard
- `findNode()` called outside `init()` on every frame → cache in `m.`
- Untyped `<interface>` fields in XML → add explicit `type=`
- `<script>` URI path typo (`pkg:/source/` prefix missing) → verify

**Check for no-touch violations:** Diff every EDIT file — confirm only the
planned lines changed.

---

## Step 4 — Record all deviations

If at any point the plan cannot be executed exactly as written, record an
`AGENT NOTE` both in the code (inline comment) and in a deviations log:

```
.vscode/efforts/[EFFORT-NAME]/deviations.md
```

Each entry:
```
## Deviation [N]
File:    [path]
Plan said:   [what the plan specified]
Actual:      [what was done instead]
Reason:      [why the deviation was necessary]
Risk:        [what could go wrong or need human attention]
```

Common deviation triggers:
- A file the plan said to EDIT doesn't exist → downgraded to CREATE + note
- A function the plan said to add already exists → merged + note
- A field type the plan specified is not valid in this Roku OS target → adjusted + note
- The plan's edit location description doesn't match the current file state → adapted + note

---

## Step 5 — Present for Checkpoint 3 approval

Summarize the work and present for human diff review:

```markdown
## Checkpoint 3 — Diff review

Code generation complete for [EFFORT-NAME].

**Files created:** [N]
  - [path] — [one-line description]

**Files edited:** [N]
  - [path] — [what changed]

**Deviations from plan:** [N] (see .vscode/efforts/[EFFORT-NAME]/deviations.md)
  or "None — plan executed exactly"

Please review the diff:
  VS Code:  Source Control panel → [branch-name]

To approve and proceed to Phase 4 (code review), reply: "approved" or "LGTM"
To request changes, describe what to fix and I'll update the code.
```

**Do not proceed to `sdlc-04-roku-code-reviewer` until the human explicitly approves.**
Approval phrases: "approved", "LGTM", "looks good", "proceed", "go ahead".
Any other response = change request. Apply the requested fix, then
re-present the checkpoint summary.

---

## Error handling

| Situation | Action |
|-----------|--------|
| A plan CREATE file already exists on disk | Read it. If it's unrelated boilerplate, overwrite with a note. If it looks intentional, flag it as a conflict and ask the human. |
| A plan EDIT file doesn't exist | Downgrade to CREATE. Record as deviation. |
| BrightScript syntax error discovered mid-generation | Fix it immediately. |
| A needed utility function exists in a shared `.brs` not in the plan | Use it. Record as a deviation (plan was incomplete). Do NOT duplicate the function. |
| Plan references a SceneGraph node type that doesn't exist | Flag it. Ask human to confirm the correct node type before writing that file. |

---

## Reference files

- `03-code-generation-rules.md` — Full rules for writing BrightScript + SceneGraph files (read during Step 2)
- `03-common-mistakes.md` — Self-review checklist of common BrightScript errors (read during Step 3)
