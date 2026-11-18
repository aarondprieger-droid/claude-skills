# Roku repo profile — what it is and how skills use it

The Roku skills (the `sdlc-*` pipeline, `spike`, `github-pr-reviewer`,
`github-pr-description`) work across several channel repos (e.g. `cbs-roku`,
`video-roku`) that differ in layout, naming, build, tests, and git workflow.
None of those facts are written into the skills. Each repo describes itself in
one file:

```
<repo-root>/.claude/roku-repo-profile.md
```

Skills read the profile and follow it. When a skill's examples disagree with
the profile, **the profile wins** — the examples only illustrate the shape of
an answer.

---

## Loading the profile (every skill, before Step 1)

1. Find the repo root (`git rev-parse --show-toplevel`) and read
   `.claude/roku-repo-profile.md`.
2. **Found** → use it. Mention in your first message which repo profile you
   loaded (e.g. "Using the video-roku profile, last verified 2026-11-13").
3. **Not found** → follow `repo-discovery.md` in this folder: run
   `discover-repo.sh`, draft a profile from this template, and show it to the
   human for confirmation before saving it. Confirming a profile is a one-time
   cost per repo; don't skip it, because every later phase builds on it.
4. **Looks stale** (a path it names doesn't exist, a branch it names is gone,
   the build command fails because the script moved) → tell the human what
   differs, propose the corrected entry, and update the profile once they
   agree. Don't silently work around a wrong profile — the next run would hit
   the same problem.

Reference profile values by **section and key**, e.g. "profile →
`git.pr_base`". Keys are stable; values change. That keeps skill text valid
when a repo changes its workflow.

### When the profile is silent

If the profile doesn't cover something, look at the closest existing code
(see "Nearest-neighbour rule" below) and follow it. If the answer matters
beyond the current ticket — a new folder role, a new convention — suggest
adding it to the profile.

---

## Nearest-neighbour rule (layout and style decisions)

Profiles describe the repo in broad strokes. For any specific new file, the
best guide is the most similar file that already exists:

1. Find 1–2 existing files with the same role (same base class, same kind of
   screen/widget/task) — start from the profile's `layout.roles` examples.
2. Mirror them: folder, file-name casing, `.xml` + `.brs` pairing, `<script>`
   includes, base class, `init()` shape, observer style, logging.
3. Record which file you mirrored and why (in `plan.md` during the SDLC), so
   the human can reject a poor choice at review.

The rules that **don't** vary by repo — render-thread safety, `invalid`
guards, observer/timer cleanup, typed interface fields, resolvable `<script>`
URIs — stay strict everywhere. Those are Roku platform facts, not house style.

---

## Template

Copy this into `<repo-root>/.claude/roku-repo-profile.md` and fill it in.
Keep the section numbers and keys as they are so skills can find entries;
add rows freely. Write `none` rather than deleting a row, so it's clear the
question was answered. Put the reason for anything surprising in **Notes**.

```markdown
# Roku repo profile — <repo-name>

> Read by the Roku skills (SDLC pipeline, spike, PR review/description).
> Spec: ~/.claude/skills/roku-shared/repo-profile.md
> To change a fact, edit the Value cell of its row. Keep keys and section
> numbers stable — skills look entries up by key.

| Key | Value |
|-----|-------|
| `profile.repo` | <repo-name> |
| `profile.last_verified` | YYYY-MM-DD |

---

## 1. Tracking & effort folders

| Key | Value | Notes |
|-----|-------|-------|
| `jira.site` | | |
| `jira.project_key` | | |
| `jira.title_prefix` | | prefix for new ticket titles, e.g. `[CBS Ent CTV][Roku]` |
| `effort.root` | `.agent/efforts/` | fixed for all repos; gitignored? |
| `effort.folder_pattern` | `[epic-<EPIC-KEY>/]<type>-<TICKET-KEY>` | fixed for all repos, e.g. `story-CBSENTAPPS-1234` |
| `effort.legacy_roots` | | other places old efforts live (read-only) |

## 2. Git & GitHub

| Key | Value | Notes |
|-----|-------|-------|
| `git.github_default_branch` | | what `origin/HEAD` points to |
| `git.pr_base` | | branch feature PRs target — may differ from the default |
| `git.branch_pattern` | | |
| `git.branch_examples` | | |
| `git.commit_style` | | |
| `git.commit_examples` | | |
| `git.merge_style` | | |
| `github.pr_template` | | path, or `none` |
| `github.codeowners` | | path, or `none` |
| `github.ci` | | workflows that run on PRs |

## 3. Code layout

| Key | Value | Notes |
|-----|-------|-------|
| `layout.logic_placement` | | e.g. `.brs` beside its `.xml` in `components/` |
| `layout.entry_point` | | |
| `layout.source_dir` | | what lives in `source/` |
| `layout.shared_code` | | helper `.brs` included via `<script>` |
| `layout.include_style` | | example `<script uri=…>` |

### 3a. `layout.roles` — where each kind of file goes

| Role | Folder | Base class | Example to mirror |
|------|--------|------------|-------------------|
| Screen / page | | | |
| Dialog / overlay | | | |
| Widget / control / tile | | | |
| Task (async / network) | | | |
| Model (ContentNode) | | | |
| Service / API client | | | |
| Shared helpers | | | |

## 4. Code conventions

| Key | Value | Notes |
|-----|-------|-------|
| `conv.file_naming` | | casing of component/file names |
| `conv.task_base` | | |
| `conv.logger` | | |
| `conv.config_access` | | how code reads environment config |
| `conv.globals` | | main `m.global` fields |
| `conv.debug_flags` | | `bs_const` flags in the manifest |

## 5. Build

| Key | Value | Notes |
|-----|-------|-------|
| `build.command` | | |
| `build.cwd` | | directory to run it from |
| `build.output` | | |
| `build.side_effects` | | tracked files it rewrites, devices it touches |
| `build.prereqs` | | secrets, config, tools |
| `build.success_check` | | how to tell it worked |

## 6. Tests & lint

| Key | Value | Notes |
|-----|-------|-------|
| `test.framework` | | or `none` |
| `test.command` | | |
| `test.location` | | |
| `test.file_pattern` | | |
| `test.registration` | | anything to update when adding a test or source file |
| `test.helper_skill` | | repo-local skill to follow when writing tests |
| `test.phase6_policy` | | what sdlc-06 does in this repo |
| `lint.command` | | or `none` |

## 7. Device & QA tooling

| Key | Value | Notes |
|-----|-------|-------|
| `qa.sideload` | | how to put a build on a device |
| `qa.proxy` | | how to rewrite API responses for testing |
| `qa.local_skills` | | repo-local `.claude/skills` relevant to QA |
| `qa.app_variants` | | brands / flavors / environments to cover |

## 8. Protected paths

| Key | Value | Notes |
|-----|-------|-------|
| `protected.vendored` | | third-party code — never edit as part of a ticket |
| `protected.high_risk` | | edits allowed but flagged for extra review |

## 9. Pending changes & open items

Facts that are about to change, or that someone still has to confirm. Skills
follow the profile's current values; this section explains why a value may
look odd and when to revisit it.

- <date> — <what is changing / unconfirmed, who owns it>
```
