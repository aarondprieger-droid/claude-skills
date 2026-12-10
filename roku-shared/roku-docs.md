# Roku docs lookup (roku-docs MCP)

The `roku-docs` MCP server is a local, searchable mirror of the Roku developer
docs (SceneGraph nodes, BrightScript components/APIs, ECP, certification, specs).
Use it to **verify** API facts instead of relying on memory.

## Tools (deferred: load with ToolSearch first)

`select:mcp__roku-docs__search_docs,mcp__roku-docs__get_doc,mcp__roku-docs__list_docs,mcp__roku-docs__docs_status`

| Tool | Use |
|------|-----|
| `search_docs(query, limit=8)` | Full-text search; returns slug, title, url, snippet |
| `get_doc(slug, max_chars=30000)` | Full markdown for one page, e.g. `roarray`, `label` |
| `list_docs(prefix, limit=200)` | Browse slugs, e.g. prefix `ro` |
| `docs_status()` | Page count and last refresh, if docs look stale |

## When to look something up

- Planning or writing code that uses a node field, interface, or `ro*` component
  you are not certain about (field names, types, defaults, observers, methods).
- Reviewing code whose API usage looks unusual, deprecated, or version-dependent.
- Choosing ECP commands or keys for device testing.
- A ticket cites a certification or platform requirement.

## When not to

- Anything the repo itself answers (conventions, existing usage): read the repo.
- APIs you already confirmed in this session.
- Do not search for every call. Look up only what the work depends on.

## Rules

1. Search first, then `get_doc` only the one or two best slugs.
2. Repo conventions win over docs for style; docs win for what the API does.
3. If the docs and the repo's existing working code disagree, say so; don't
   silently pick one. Record it as a deviation/finding where the phase has one.
4. Cite the slug when a decision rests on a doc (e.g. in plan.md or a review finding).
5. If the server is unavailable, continue without it and note that the API
   fact was unverified. Never block a phase on it.
