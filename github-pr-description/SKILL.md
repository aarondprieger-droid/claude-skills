---
name: github-pr-description
description: Generate a filled-out PR description from a commit hash. Use when asked to write/fill a PR description, PR template, or commit summary for a given commit hash — runs git show on the hash, evaluates the diff, and fills out this repo's PR template (Comments/Description, Tickets & Epics, Screenshots, How to Test).
---

# PR description from commit hash

Given a commit hash, inspect its diff and fill out the repo's PR template.

## Arguments
- A commit hash (short or full). If none is given, ask the user for one — do not guess or use `HEAD` silently.

## Steps

1. **Inspect the commit:**
   ```sh
   git show <hash>
   ```
   If the commit is a merge or touches an unusually large number of files, also run `git show --stat <hash>` first to scope the review, then read the full diff.

2. **Evaluate the changes:**
   - Identify what behavior actually changed (not just which files/lines moved).
   - Note any ticket/issue references in the commit message or code comments (e.g. `CBSENTAPPS-####`).
   - Identify what feature area is touched (e.g. MVPD auth, playback/DAI, tracking) and, if visible from the diff, which login states it affects (not logged in / TVE provider / Paramount+ / both) — this drives the "How to Test" section.
   - Do not invent behavior that isn't evidenced by the diff. If something is unclear (e.g. exact ticket number, whether a change is user-visible), leave the corresponding template field as a clearly marked placeholder rather than guessing.

3. **Pick the template.** Use the repo's own PR template when it has one, so
   the description matches what teammates expect in that repo:
   - Read `profile → github.pr_template` from `.claude/roku-repo-profile.md`
     (see `~/.claude/skills/roku-shared/repo-profile.md`). If there's no
     profile, check `.github/pull_request_template.md` directly.
   - **Repo template found** (e.g. cbs-roku): fill *that file's* headings, in
     its order. It may be identical to the one below; if it differs, the
     repo's version wins.
   - **No repo template** (e.g. video-roku): use the template below. Adapt the
     "How to Test" variants to the repo's `profile → qa.app_variants`. For
     video-roku that means the `sports` and `news` targets, not the CBS
     login-state list.

   Keep the structure and headings exactly as the chosen template gives them.
   Only replace the placeholder body text.

   ```markdown
   ## Comments/Description:

   (Add a desc of your changes)

   ## Tickets & Epics:

   CBSENTAPPS-0000

   ## Screenshots Before:

   Before Screenshot with Copy-Paste

   ## Screenshots After:

   After Screenshot with Copy-Paste

   ## How to Test:

   - Provide Steps on how to access this feature
   - Not Logged In:
     - Provide Steps on how to access this feature
     - Once loaded Click Tile > Wait for Pre-Roll > Check Network Inspector
   - Logged In with a Provider:
     - Provide Steps on how to access this feature
     - Once loaded Click Tile > Wait for Pre-Roll > Check Network Inspector
   - Logged In with a Paramount Plus:
     - Provide Steps on how to access this feature
     - Once loaded Click Tile > Wait for Pre-Roll > Check Network Inspector
   - Logged In with both Provider & Paramount Plus:
     - Provide Steps on how to access this feature
     - Once loaded Click Tile > Wait for Pre-Roll > Check Network Inspector
   ```

   Guidance per section:
   - **Comments/Description**: 2-5 sentences on *why* the change was made and *what* changed, written from the diff + commit message. Prefer the commit's own stated intent (subject/body) over re-describing the diff line by line.
   - **Tickets & Epics**: pull the `CBSENTAPPS-####` (or similar) ticket ID from the commit message if present; otherwise leave `CBSENTAPPS-0000` as a placeholder for the user to fill in.
   - **Screenshots Before/After**: leave as the literal placeholder text — screenshots can't be generated from a diff. Tell the user these still need to be added manually.
   - **How to Test**: replace the generic steps with concrete ones inferred from the diff (which screen/menu to navigate to, which tile/feature to click). If the change is not login-state-dependent (e.g. a pure refactor, build script, or logging change with no auth/playback impact), collapse the four login-state sub-bullets into a single "Steps to verify" list instead of forcing all four — say so explicitly rather than padding with irrelevant duplicate steps.

4. **Output** the filled template as a single markdown block so the user can copy it directly into the PR description field. After the block, call out anything you left as a placeholder (ticket ID, screenshots) so the user knows what's still needed from them.
