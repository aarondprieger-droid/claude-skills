# GitHub CLI notes

Commands, flags, and common failure modes for the `gh` calls in
`sdlc-07-github-pr-stager` Step 5. Run every command from inside the repo, so
`gh` resolves the owner and repo from the `origin` remote.

---

## Repo coordinates

You rarely need them, since `gh` infers the repo. To confirm which repo it
resolved:

```bash
gh repo view --json nameWithOwner,defaultBranchRef
```

If `origin` points somewhere unexpected (a fork, a mirror), stop and confirm
with the human. Don't add `--repo` on a guess.

---

## Creating a draft PR

```bash
gh pr create --draft \
  --base  <profile → git.pr_base> \
  --head  fix/CBSENTAPPS-1234/short_slug \
  --title "fix(CBSENTAPPS-1234): short imperative summary" \
  --body-file {EFFORT-DIR}/pr-description.md
```

- **`--base` is required.** Without it, `gh` targets the GitHub default
  branch. That isn't always the profile's PR base (video-roku's default is
  still `develop`; its PR base is `staging`).
- **Use `--body-file`, not `--body`.** PR descriptions contain backticks,
  `$`, and quotes that the shell would mangle.
- **Don't pass `--fill`, `--web`, or `--assignee @me`.** The title and body
  come from Step 2, and assignment isn't part of this phase.
- On success, `gh` prints the PR URL on stdout. The number is the last path
  segment.

Reviewers and labels can be passed to `gh pr create` (`--reviewer`,
`--label`), but if any one is invalid the whole create fails. Add them
afterwards instead:

```bash
gh pr edit 47 --add-reviewer handle1,handle2,org/team-name
gh pr edit 47 --add-label feature,needs-device-qa
```

Handles have no `@`. Team slugs are `org/team-name`.

---

## Checking for an existing PR

```bash
gh pr list --head <branch-name> --state all --json number,url,state,isDraft
```

`--head` takes the bare branch name (no `owner:` prefix). An empty list `[]`
means no PR exists.

---

## Verifying the result

```bash
gh pr view 47 --json number,url,isDraft,baseRefName,headRefName,reviewRequests,labels
```

Confirm `isDraft: true`, `baseRefName` = the profile's `git.pr_base`, and
`headRefName` = the branch.

---

## Common failure modes

### `gh: command not found`
**Fix:** Stop. Ask the human to install the GitHub CLI
(`winget install GitHub.cli` on Windows, `brew install gh` on macOS) and run
`gh auth login`.

### `You are not logged into any GitHub hosts` / HTTP 401
**Fix:** Stop and report it verbatim. The human runs `gh auth login` (or
`gh auth refresh -s repo` if the token is missing scopes). Don't try to supply
a token yourself.

### `a pull request for branch "X" into branch "Y" already exists`
**Cause:** A previous run, or a teammate, already opened one. 5a's
`gh pr list` should have caught this first.
**Fix:** Report the existing PR URL. Ask the human whether to update its
description (`gh pr edit <N> --body-file …`) or leave it alone. Never create a
duplicate.

### `could not add label: 'X' not found`
**Cause:** The label doesn't exist in the repo.
**Fix:** Skip it and list it as missing in the staging summary. Don't run
`gh label create`: creating labels is the team's call.

### `could not request reviewer: 'X' not found` / HTTP 422 on reviewers
**Cause:** The handle doesn't exist, lacks repo access, or is the PR author
(GitHub won't let authors review their own PR).
**Fix:** Add the remaining reviewers one at a time and list the failures in
the summary for the human to fix.

### `Head sha can't be blank` / `No commits between <base> and <head>` / HTTP 422 on create
**Cause:** The branch isn't on the remote, or has no commits ahead of the base.
**Fix:** Go back to Step 1 and confirm the push succeeded and
`git log origin/<base>..HEAD` isn't empty.

### HTTP 403 / `Resource not accessible`
**Cause:** The token can't write PRs on this repo (SSO not authorized for the
org, or read-only access).
**Fix:** Report it verbatim. If the message mentions SSO, the human authorizes
the token for the org on GitHub (Settings → Applications) and retries. Don't
work around it.

### If the PR can't be created at all
Give the human everything they need to open it manually:
- Branch name and base (`profile → git.pr_base`)
- Title
- Path to `{EFFORT-DIR}/pr-description.md`
- Reviewer list and label list

The Jira comment (Step 6) still needs a PR URL, so skip it and say so.
