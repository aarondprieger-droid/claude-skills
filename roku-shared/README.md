# roku-shared

Shared reference material for the Roku skills. This is not a skill itself (no
`SKILL.md`), so it never triggers on its own. Skills link here.

| File | Purpose | Read by |
|------|---------|---------|
| `repo-profile.md` | What a repo profile is, how skills load and apply it, the nearest-neighbour rule, and the profile template | Every Roku skill, before its first step |
| `repo-discovery.md` | How to draft a profile for a repo that doesn't have one | Any skill that finds no profile |
| `roku-docs.md` | When and how to look up Roku API facts via the roku-docs MCP | Planner, generator, reviewer, unit-test writer, agentic tests, spike |
| `discover-repo.sh` | Read-only script that prints a repo's layout, tooling, and git facts | `repo-discovery.md` Step 1 |

Known profiles live in each repo at `.claude/roku-repo-profile.md`, e.g.:
- `C:\Users\Aaron\Work\Repos\cbs-roku\.claude\roku-repo-profile.md`
- `C:\Users\Aaron\Work\Repos\video-roku\.claude\roku-repo-profile.md`
