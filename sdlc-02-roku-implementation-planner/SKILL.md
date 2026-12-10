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
  "create the plan", or approves Checkpoint 1 (spec review) with "LGTM" / "approved". A bare
  approval routes here only when the most recent checkpoint presented in
  the conversation was Checkpoint 1; otherwise see the routing table in
  sdlc-08-checkpoint-gate. Always runs after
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

**Repo profile, effort folder and branch rules:** see `sdlc-08-checkpoint-gate`
→ "Shared pipeline conventions". "Profile → `key`" means an entry in the
repo's `.claude/roku-repo-profile.md`.

**Universal rules vs house style.** This plan decides two kinds of thing.
Roku platform rules (render-thread safety, `invalid` guards, observer and
timer cleanup, typed interface fields) are the same in every repo and are
not negotiable. Layout and style (folders, file-name casing, base classes,
logger, config access) differ per repo. Take those from the profile and the
nearest existing file, never from the examples in this skill.

---

## Step 0 — Load the repo profile and the approved spec

Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
"Loading the profile"). Then resolve `{EFFORT-DIR}` per
`sdlc-08-checkpoint-gate` and load:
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

## Step 1 — Pick a model file for every new file

For each file the spec says to create, choose the existing file it will
mirror. Use the nearest-neighbour rule in `roku-shared/repo-profile.md`:
same role, same base class, ideally the same feature area. Start from the
profile's `layout.roles` example for that role, then look for something
closer:

```bash
# e.g. other tiles beside the one the profile names
ls components/views/widgets/grids/tiles/            # cbs-roku
grep -rl 'extends="BaseService"' components/services # video-roku
```

The model file decides the new file's folder, file-name casing, `.xml`/`.brs`
pairing, base class and `<script>` includes. That's why it's chosen
explicitly here, and why the human sees the choice at Checkpoint 2. Avoid
models from `protected.vendored` paths or legacy folders the profile warns
about.

If the spec named a model file in Phase 1, confirm it or replace it with a
better one, and say why.

---

## Step 2 — Scan the codebase for conventions

**API facts:** for any node, field, or `ro*` component the design depends on that you are not sure of, look it up per `~/.claude/skills/roku-shared/roku-docs.md` (roku-docs MCP) and cite the slug in plan.md.

Before designing anything, read the existing code around the change. This
keeps the plan from introducing inconsistent styles. The profile gives the
repo-wide picture; the files you read here give the local detail, which wins
when the two differ.

### 2a. File and naming conventions
- Confirm the profile's `layout.roles`, `conv.file_naming` and
  `layout.logic_placement` hold for the folders this ticket touches. Folders
  sometimes drift from the repo-wide rule.
- Note the naming suffixes used nearby (e.g. `…Screen`, `…Tile`, `…Task`
  in cbs-roku; `…Page`, `…Service` in video-roku).
- Note any exceptions in the touched folders (an XML-only component, a
  helper `.brs` without an `.xml`).

### 2b. Component structure patterns
Read the model files from Step 1, plus 1–2 other components most similar to
what this ticket requires. Identify:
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
- Which logger call is used (`profile → conv.logger`)
- How config and globals are read (`conv.config_access`, `conv.globals`)
- Which shared helpers are included (`layout.shared_code`). Reuse them
  rather than planning new ones.

### 2d. Task node patterns (if ticket involves async work)
Read 1 existing task in the repo's task style (`profile → conv.task_base`,
e.g. `BaseTask` in cbs-roku, `BaseService` in video-roku). Identify:
- How `input` and `output` fields are typed
- How the `run()` function is structured, and what the base class already
  provides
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
1. New or edited shared helper `.brs` (if any), since other files may depend on it
2. New or edited model / ContentNode (if the data shape changes)
3. New task (`.xml` + `.brs`) or task edit (if async work is needed)
4. New component `.xml`, which defines the interface
5. New component `.brs`, which implements it
6. Edited parent component `.xml`, which adds the new component as a child
7. Edited parent `.brs`, which wires observers and handles events
8. Config sources (`profile → conv.config_access`) or `manifest`, if needed.
   Both are usually in `protected.high_risk`, so flag them.

### 3c. For each file, write a precise change description

Paths below are placeholders. Real paths come from the model file chosen in
Step 1 and the profile's `layout.roles`. In both known repos the `.brs` sits
beside its `.xml`.

**For CREATE files:**
```
CREATE components/[role-folder]/[Name].xml
  Purpose: [One sentence]
  Mirrors: [existing model file from Step 1] — [why it's the closest]
  Extends: [base class, per the model file / layout.roles]
  Interface fields:
    - [fieldName] (type: [string|integer|boolean|array|node|assocarray])
      direction: [in|out|both], observer: [yes|no]
      purpose: [what it carries]
  Children: [static layout description or "none — code-driven"]
  Scripts: [Name].brs (beside the .xml), plus the shared includes the model file uses

CREATE components/[role-folder]/[Name].brs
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
EDIT [path/to/Existing].brs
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

Read `02-plan-template.md` and fill every section: the repo profile used,
conventions observed (Steps 1–2), the file plan (Step 3), the test surface,
the PR description skeleton, and the **Branch** section.

**Test surface.** What goes here depends on the repo (`profile →
test.framework` and `test.phase6_policy`):
- **Repo has a test framework** (e.g. video-roku: Rooibos via brighttest):
  list `TEST-N` unit tests for the logic that can be unit-tested, each linked
  to an AC, with the spec file it will live in (`test.location`,
  `test.file_pattern`). Note any `test.registration` step, such as adding a
  new source file to `brighttest.json` `sourceGlobs`.
- **Repo has none** (e.g. cbs-roku today): leave the unit-test table empty
  with a note citing `test.phase6_policy`, and put every AC under Manual QA.
  Don't plan test infrastructure the ticket didn't ask for.

**Branch section.** Phase 3 creates the branch and Phases 4, 6 and 7 work
against it, so the plan is where it is decided:
- **Branch name:** `profile → git.branch_pattern`, per `sdlc-08-checkpoint-gate`.
  Check `git branch -a --list "*<TICKET#>*"` first. If a branch for this
  ticket already exists (for example from a previous attempt), record that
  one and flag it at the checkpoint instead of inventing a second.
- **Base branch:** `profile → git.pr_base` (`main` in cbs-roku, `staging` in
  video-roku), unless the ticket or the human says otherwise.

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

**Repo profile:** [repo] (verified [date])
**Branch:** [branch-name] (base: [base-branch]) [— already exists, if so]
**Files:** [N] to create, [M] to edit, [P] on no-touch list
**Model files:** [new file → mirrored file, one line each]
**Test cases:** [N] unit tests covering [M] ACs | "no test framework — all ACs to Manual QA"
**Open items:** [N] (listed in plan) or "none"

Please review `plan.md` at `{EFFORT-DIR}/plan.md`.

To approve and proceed to Phase 3 (code generation), reply: "approved" or "LGTM"
To request changes, describe what to fix and I'll update the plan.
```

**Do not proceed to `sdlc-03-roku-code-generator` until the human explicitly approves.**
Follow `sdlc-08-checkpoint-gate` for what counts as approval, change requests,
and ambiguous replies.

---

## Error handling

| Situation | Action |
|-----------|--------|
| spec.md not found | Ask user to confirm ticket ID; do not guess the path |
| Open questions still unresolved in spec | Surface them explicitly; do not assume defaults |
| Ticket type is `spike` | Note that spikes produce a findings document, not a code plan; ask human how to proceed |
| Ticket touches a `profile → protected.high_risk` path (entry point, scene, base classes, config) | Flag as high-risk; add explicit warning in plan and recommend extra reviewer |
| Ticket would edit a `protected.vendored` path | Don't plan the edit. Raise it as an open item. Vendored code changes by upgrading it, not by patching it inside a ticket. |
| No existing file of the needed role to mirror | Say so; propose a location and style from the closest related role, and mark it for the human to confirm |
| Nearby code contradicts the profile | Follow the nearby code in the plan, note the discrepancy, and suggest a profile correction |
| File in spec impacted list does not exist on disk | Flag as discrepancy; ask human whether it should be CREATE instead of EDIT |

---

## Reference files

- `02-plan-template.md` — Canonical `plan.md` output template (read during Step 4)
- `02-brightscript-patterns.md` — BrightScript + SceneGraph design patterns reference (read during Step 2)
