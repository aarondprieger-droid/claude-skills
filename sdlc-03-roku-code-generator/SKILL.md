---
name: sdlc-03-roku-code-generator
description: >
  Phase 3 of the Roku ticket-to-PR SDLC. Takes an approved plan.md from
  sdlc-02-roku-implementation-planner and executes it exactly — creating and editing
  BrightScript (.brs) and SceneGraph (.xml) files, producing a validation-ready codebase.
  Use this skill whenever the user approves a Phase 2 plan and says anything
  like "proceed to code", "start Phase 3", "generate the code", "implement
  the plan", or approves Checkpoint 2 (plan review) with "LGTM" / "approved". A bare
  approval routes here only when the most recent checkpoint presented in
  the conversation was Checkpoint 2; otherwise see the routing table in
  sdlc-08-checkpoint-gate. Always runs after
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
- Execute the plan exactly. Every deviation must be recorded in
  `{EFFORT-DIR}/deviations.md` (Step 3).
- No creative additions — do not add features, refactor adjacent code, or
  "improve" things outside the plan's scope.
- No proceeding past Checkpoint 3 without explicit human approval.

---

**Repo profile, effort folder and branch rules:** see `sdlc-08-checkpoint-gate`
→ "Shared pipeline conventions". "Profile → `key`" means an entry in the
repo's `.claude/roku-repo-profile.md`.

---

## Step 0 — Load the repo profile and the approved plan

Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
"Loading the profile"). If the plan records a different repo or profile
date than the one you loaded, say so before writing code: the plan may have
been made against stale conventions. Then resolve `{EFFORT-DIR}` per
`sdlc-08-checkpoint-gate` and load:
```
{EFFORT-DIR}/plan.md
```

Read it completely before touching any files. Extract and hold in working memory:
- The **Branch** section (branch name and base branch)
- Codebase conventions recorded in the plan's "Conventions observed" section,
  including the **model file** each new file mirrors
- The full ordered file list (CREATE / EDIT / VERIFY / DELETE operations)
- The no-touch list
- The PR description skeleton

Also reload the approved spec for AC assertions:
```
{EFFORT-DIR}/spec.md
```

If either file is missing, ask the user to confirm the ticket ID. Do not guess.

---

## Step 0b — Get onto the feature branch

All code for this ticket goes on the branch named in the plan. Phase 4 reviews
`<base>...HEAD`, and Phase 7 pushes this branch, so code written anywhere else
is invisible to both of them.

```bash
git status --porcelain              # must be empty before switching
git fetch origin
git branch -a --list "*<branch-name>*"
```

- **Working tree is dirty** → stop. List the changes and ask the human how to
  handle them (commit, stash, or abandon). Never stash or discard someone's
  uncommitted work on your own.
- **Branch already exists** (locally or on `origin`) → `git switch <branch-name>`
  and check `git log --oneline origin/<base>..HEAD`. If it already has commits,
  show them to the human before adding more — it may be a previous attempt.
- **Branch does not exist** → create it from the up-to-date base:
  ```bash
  git switch -c <branch-name> origin/<base>
  ```
- **Plan has no Branch section** (it predates this rule) → derive the name per
  `sdlc-08-checkpoint-gate`, tell the human which name you used, and record a
  deviation.

---

## Step 1 — Execute the file plan

**API facts:** if a step uses a node field, interface, or `ro*` method you are unsure of, verify it per `~/.claude/skills/roku-shared/roku-docs.md` (roku-docs MCP) before writing it. Record a doc/plan conflict as a deviation.

Work through the file list from the plan **in the exact order specified**.
Order matters — dependencies must exist before the files that use them.

For each file operation:

### CREATE operations

Build the file using:
1. The plan's specification for this file (interface fields, functions, observers)
2. Its **model file** (open it next to you): folder, file-name casing,
   `<script>` includes, base class, header style, `init()` shape, logger call
3. The conventions recorded in the plan and the repo profile, for anything
   the model file doesn't show
4. The BrightScript patterns reference, for platform-level implementation detail

See `03-code-generation-rules.md` for the complete set of rules that
apply to every file written.

After writing the file:
- Verify it against the plan spec — every field, function, and observer listed
  must be present
- Run a quick self-review (see Step 2)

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

## Step 2 — Self-review each file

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
- `<script>` URI that doesn't resolve (missing `pkg:/`, wrong folder, wrong casing) → `ls` the path and fix
- New file not where the plan and model file put it, or not following `profile → conv.file_naming` → move or rename

**Check for no-touch violations:** Diff every EDIT file — confirm only the
planned lines changed.

---

## Step 3 — Record all deviations

If at any point the plan cannot be executed exactly as written, record it in
the deviations log:

```
{EFFORT-DIR}/deviations.md
```

Record it **only** there, not as an inline `AGENT NOTE:` comment in the code.
The code ships to teammates through the PR, and pipeline notes in source are
noise they'd have to clean up (`github-pr-reviewer` flags them as
leftovers). The deviations log already reaches reviewers, because Phase 4
audits it and Phase 7 copies it into the PR description. If a reader of the
code genuinely needs an explanation (a non-obvious workaround, say), write
an ordinary code comment that explains the code, not the pipeline.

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

## Step 4 — Commit the changes

Commit before presenting the checkpoint. Phase 4 reviews the commits on the
branch, and the human reviews a stable diff rather than a working tree that
keeps moving.

```bash
git status --porcelain                       # confirm only planned files changed
git add <each CREATE / EDIT / DELETE path from the plan>
git commit -m "<type>(<TICKET-ID>): <imperative summary>"   # profile → git.commit_style
```

Both known repos use Conventional Commits, e.g.
`feat(CBSENTAPPS-1759): add pre-game label to carousel tile`. Follow the
profile's `git.commit_examples` if they differ.

- Stage files **by path** from the plan — not `git add -A`. That keeps stray
  files (local config, build output) out of the branch.
- If `git status` shows a changed file that isn't in the plan, don't commit
  it. Either it's a deviation (record it in Step 3 first) or it doesn't belong
  in this change.
- One commit is fine. Split it into a few only if the plan has clearly
  separate units (for example, a Task node and then the screen that uses it).
- Do not push. Pushing is Phase 7's job.

---

## Step 5 — Present for Checkpoint 3 approval

Summarize the work and present for human diff review:

```markdown
## Checkpoint 3 — Diff review

Code generation complete for [TICKET-ID].

**Branch:** [branch-name] (base: [base-branch]) — [N] commit(s), not pushed
**Files created:** [N]
  - [path] — [one-line description]

**Files edited:** [N]
  - [path] — [what changed]

**Deviations from plan:** [N] (see [EFFORT-DIR]/deviations.md)
  or "None — plan executed exactly"

Please review the diff:
  git diff origin/[base-branch]...[branch-name]
  (or VS Code: Source Control → Commits / GitLens on [branch-name])

To approve and proceed to Phase 4 (code review), reply: "approved" or "LGTM"
To request changes, describe what to fix and I'll update the code.
```

**Do not proceed to `sdlc-04-roku-code-reviewer` until the human explicitly approves.**
Follow `sdlc-08-checkpoint-gate` for what counts as approval, change requests,
and ambiguous replies. For a change request, apply the fix, commit it as a
new commit (per `sdlc-08-checkpoint-gate` Step 3b), then re-present the
checkpoint summary.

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

- `03-code-generation-rules.md` — Full rules for writing BrightScript + SceneGraph files (read during Step 1)
- `03-common-mistakes.md` — Self-review checklist of common BrightScript errors (read during Step 2)
