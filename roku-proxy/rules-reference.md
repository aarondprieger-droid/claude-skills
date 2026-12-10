# Rules reference

A rule says: **when** a request matches, **do** one thing. Rules are kept in
`rules.json` and re-read on change, so you can add and clear them between cases
without restarting the proxy. The first matching rule wins (in the order added).

## Matching (all given fields must match)

| CLI flag | Meaning |
|----------|---------|
| `--host H` | Host contains `H` (case-insensitive) |
| `--op L` | Operation label equals `L` exactly: `operationName`, a named query, or `field:<rootField>` |
| `--path-contains P` | URL path contains `P` |
| `--method M` | HTTP method |
| `--body-contains T` | The request body contains the constant text `T`. Use it to check what the app *sent* (for example a variable value) without logging the body: add a harmless rule (`--delay-ms 1`) and read the rule id in `summary`. Never use it with data that must not be logged. |

A rule needs at least one match field. Prefer `--op` for GraphQL, since all calls
share one URL.

## Counting

| Flag | Meaning |
|------|---------|
| `--times N` | Apply to the first N matches, then let traffic through |
| `--after N` | Let the first N matches through, then apply |

Counters restart whenever the rule set changes (add, clear), and match counting
includes requests that a `--times` limit then lets pass. "Fail twice then
succeed" is `--times 2`.

## Actions (one per rule, plus an optional delay)

**Answer without calling the server** (synthetic):
`--status N` with `--body TEXT`, `--body-file F` or `--body-json JSON`.
JSON bodies get `Content-Type: application/json`.

**Edit the real answer** (the real call is made):
- `--rewrite-status N`: change the status code.
- `--json-set PATH=VALUE` (repeatable): set a value in the JSON body.
  `VALUE` is parsed as JSON, so `true`, `7`, `[]`, `"text"` and `null` work.
  To set the *string* `true`, write `'"true"'`.
- `--json-delete PATH` (repeatable): remove a key or list item.

**Delay**: `--delay-ms N` holds the answer back before it reaches the app. With
a synthetic answer the hold is before it; with an edited real answer it is
after the real call returns.

**Drop**: `--drop` kills the connection with no answer (network failure).

`--status` cannot be combined with the edit options.

## JSON path syntax

Dot-separated keys, with these segments:

| Segment | Selects |
|---------|---------|
| `key` | An object key |
| `0`, `1` | A list index |
| `*` | Every item of a list, or every value of an object |
| `[k=v]` | List items whose field `k` equals `v` (compared as text) |

Examples: `data.getMVPDConfiguration.requestor.mvpds.*.isTempPass`,
`...mvpds[id=Spectrum].isTempPass`, `...mvpds.0.id`.

Selector brackets may contain `=`: `--json-set` splits `PATH=VALUE` on the first
`=` outside brackets.

## Recipes

Replace the host and operation label with what `summary` shows for your app.
The labels below are examples from CBSENTAPPS-1278 (video-roku, Helios).

| Case | Rule |
|------|------|
| Persistent 429, expect bounded retries | `rule add --id r --op field:getMVPDConfiguration --status 429` |
| 429 twice, then OK | `... --status 429 --times 2` |
| HTTP 500 | `... --status 500` |
| Garbage body, HTTP 200 | `... --status 200 --body "not json"` |
| Empty list | `rule add --id r --op field:getMVPDConfiguration --json-set 'data.getMVPDConfiguration.requestor.mvpds=[]'` |
| A list without the provider | `--json-delete 'data.getMVPDConfiguration.requestor.mvpds[id=<ID>]'` |
| Mark one entry temp-pass | `--json-set 'data.getMVPDConfiguration.requestor.mvpds[id=<ID>].isTempPass=true'` |
| Malformed field type | `--json-set '...mvpds[id=<ID>].isTempPass="true"'` (string) |
| Entry without an id | `--json-delete '...mvpds[displayName=<Name>].id'` |
| Slow answer (hold ~10 s) | `... --delay-ms 10000` |
| Network failure for one operation | `... --drop` |
| Block a host entirely | `rule add --id r --host helios --drop` |
| Forbidden on one call | `rule add --id r --op field:authorizeMVPDDecisions --status 403 --body-json '{"errors":[...]}'` |

Check the real response shape with a baseline capture first. A synthetic body
must match what the app parses, or the test measures the parser, not the server.

## Limits

- Matching is on the request. A rule cannot depend on the response contents.
- Rules change an answer; they do not mock a whole server. For a new endpoint
  use `--status` with a full body.
- A rule has one main action (answer, edit, or drop). `--delay-ms` can be added
  to an answer or an edit, for example "return 429 after 5 s". Drop ignores it.
