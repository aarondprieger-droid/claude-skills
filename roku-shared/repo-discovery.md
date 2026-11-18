# Discovering a repo profile

Use this when a repo has no `.claude/roku-repo-profile.md` yet, or when the
human asks to refresh one. Output: a filled-in profile (template in
`repo-profile.md`), confirmed by the human, saved to
`<repo-root>/.claude/roku-repo-profile.md`.

Discovery is read-only. Don't build, sideload, install, or fetch while doing it.

---

## Step 1 — Collect the raw facts

```bash
bash ~/.claude/skills/roku-shared/discover-repo.sh <repo-root>
```

The script prints counts and samples, numbered to match the profile sections.
It can't make judgment calls, which is why Step 2 exists. A number like "393
components have a `.brs` beside them, 13 don't" tells you the convention and
how many exceptions there are; it doesn't tell you which exceptions matter.

## Step 2 — Turn facts into profile entries

| Profile section | Where it comes from | Judgment needed |
|-----------------|--------------------|-----------------|
| 1 Tracking | Script §2; existing effort-folder names | Which root is current if there are two (count recent entries). Folder pattern from existing names. |
| 2 Git | Script §10–11 | **`git.pr_base` is not automatically the GitHub default.** Look for `staging`/`develop`/`main` and check what recent PRs target (`gh pr list --state merged --limit 10 --json baseRefName`). Ask the human if it's unclear. Infer `branch_pattern` and `commit_style` from the samples, and quote 2–3 real examples. |
| 3 Layout | Script §3–5 | Map each role in `layout.roles` to a folder and pick **one real, typical example file** per role. Read it briefly to confirm it's representative and not a legacy oddity. |
| 4 Conventions | Script §6–8, plus reading 2–3 example files | File-name casing, the task base class, the logger call, how config is read. |
| 5 Build | Script §9; **read the build script itself** | What it rewrites in the working tree, whether it also deploys to a device, required secrets, where the zip lands. These side effects decide whether a skill may run it unattended. |
| 6 Tests & lint | Script §9, §12 | Framework and command; anything that must be registered when a test is added (e.g. a sources list in a runner config); any repo-local skill for writing tests. If there are no tests, set `test.framework: none` and ask the human what `test.phase6_policy` should be. |
| 7 QA tooling | Script §12 | Repo-local skills for sideload/proxy. Brands/environments from build targets and config files. |
| 8 Protected | Script §13 | Vendored SDKs, submodules, and generated code go in `protected.vendored`. Entry point, the scene, and auth/playback cores go in `protected.high_risk`. |

Leave a cell as `unknown — <what to check>` rather than guessing. An honest
gap gets fixed at confirmation; a confident wrong value spreads into every
plan.

## Step 3 — Confirm with the human

Show the draft profile, calling out:
- every `unknown` cell;
- any place the repo differs from the other known repos (for example, PR base
  differs from the GitHub default, or the build rewrites tracked files);
- the example file chosen for each role.

Save it only after the human confirms, and set `profile.last_verified` to
today's date.

## Step 4 — Keep it current

Profiles go stale when a repo changes its workflow. Any skill that hits a
mismatch (see "Looks stale" in `repo-profile.md`) proposes a correction to the
specific row. A full re-discovery is only needed after a large restructure.
