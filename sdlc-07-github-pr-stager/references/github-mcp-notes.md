# GitHub MCP Notes

Usage notes and common failure modes for the GitHub MCP connector used
by `sdlc-07-github-pr-stager` Step 5.

---

## Creating a draft PR

The GitHub MCP `create_pull_request` tool accepts:

```json
{
  "owner":     "cbs-sports",
  "repo":      "video-roku",
  "title":     "fix(CBSENTAPPS-1234): short imperative summary",
  "body":      "Full PR description markdown",
  "head":      "fix/CBSENTAPPS-1234/short_slug",
  "base":      "<profile → git.pr_base>",
  "draft":     true,
  "reviewers": ["github-handle-1", "github-handle-2"]
}
```

**Important:** `reviewers` takes an array of GitHub usernames WITHOUT the
`@` prefix. Strip `@` before passing to the API.

Labels cannot be set at PR creation time in most GitHub MCP versions —
apply them in a separate `add_labels_to_issue` call after the PR is created,
using the PR number as the issue number (GitHub PRs are issues).

---

## Applying labels after PR creation

```json
{
  "owner":        "org-or-username",
  "repo":         "repo-name",
  "issue_number": 47,
  "labels":       ["feature", "needs-device-qa"]
}
```

If a label doesn't exist in the repo, this call will fail with a 422.
Note the missing label in the staging summary — do not create labels
autonomously.

---

## Common failure modes

### 422 Unprocessable Entity — reviewer not found
**Cause:** A GitHub username in the `reviewers` array doesn't exist or
doesn't have access to the repo.
**Fix:** Remove the invalid username. List the failure in the staging summary.
Ask the human to verify the correct handle and add as reviewer manually.

### 422 Unprocessable Entity — label doesn't exist
**Cause:** A label name in the `labels` array hasn't been created in the repo.
**Fix:** Skip the label. Note the missing label in the staging summary with
the suggestion to create it: Settings → Labels → New label.

### 404 Not Found — branch not on remote
**Cause:** `git push` was not run, or the push failed silently.
**Fix:** Go back to Step 1 and confirm the push succeeded.

### 422 — A pull request already exists for this branch
**Cause:** A previous run already opened a PR for this branch.
**Fix:** Report the existing PR URL (visible in the error response).
Ask the human: update the existing PR description, or close and re-open?
Do not create a duplicate PR.

### Authentication / permissions error
**Cause:** GitHub MCP token lacks `pull_requests: write` or `contents: read`
scope, or the token has expired.
**Fix:** Report the error verbatim. The human must re-authenticate the GitHub
MCP connector in Claude settings. Do not attempt workarounds.

### MCP connector unavailable / timeout
**Cause:** The GitHub MCP server is unreachable (network, outage).
**Fix:** Report the failure. Provide the human with everything they need to
open the PR manually:
- Branch name and base (`profile → git.pr_base`)
- Full PR title
- Full PR description (paste from the staging summary)
- Reviewer list
- Label list
Note: the Jira update (Step 6) can still be attempted via Atlassian MCP
independently of the GitHub PR creation.

---

## Checking an existing PR

To verify the PR was created correctly after Step 5:

```json
{
  "owner":       "org-or-username",
  "repo":        "repo-name",
  "pull_number": 47
}
```

Confirm: `state = "open"`, `draft = true`, `base.ref` = the profile's `git.pr_base`,
`head.ref = "[BRANCH]"`.

---

## Repo coordinates

The agent must know `owner` and `repo` to make any GitHub MCP call.
These should be inferable from the git remote:

```bash
git remote get-url origin
# e.g. https://github.com/acme-corp/roku-channel.git
# → owner: acme-corp, repo: roku-channel
```

If the remote URL cannot be parsed (SSH format, non-standard host), ask
the human to confirm the owner and repo name before proceeding.
