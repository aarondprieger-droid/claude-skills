---
name: roku-proxy
description: >
  Starts, controls and stops a local mitmproxy that sits between a Roku QA
  build and the network, so an agent can (a) count and time the requests the
  app makes and (b) inject faults: HTTP 429/500, a garbage or edited JSON body,
  a delayed or dropped answer. Understands the Roku app's "compose" proxy form
  (http://<addr>/;<original-url>) so no certificate is needed on the device.
  Use when a test or investigation needs to see or change app network traffic:
  "run this through the proxy", "force a 429", "make the API fail", "hold the
  response for 10 s", "how many times did the app call X", "block that host",
  "rewrite the response", or when a manual test case says Charles, mitmproxy,
  proxy rewrite, or count requests. Called by sdlc-05a-roku-agentic-manual-tests
  for class B cases. Never leaves the proxy running, never kills a program that
  already holds the port, never logs request or response bodies.
---

# Skill: roku-proxy

A controlled way to watch and fault-inject the traffic of a Roku QA build. It
replaces hand-driven Charles rewrites for repeatable test runs. The proxy is a
tool, not a test: it produces **evidence** (counts, timings, statuses) and
**conditions** (a failing server), and the caller judges the result.

Works for any Roku app whose QA build routes URLs through the "compose" form
`http://<addr>/;<original-url>` (video-roku does, via Debug Options). Nothing
here is specific to one ticket or one repo.

**Hard constraints:**
- **Ask before starting.** Starting listens on the LAN and takes a port. Say
  which port, which device IP is allowed, and what it will do.
- **Never kill or take over another program's port.** If `start` reports the
  port is in use (for example Charles), tell the user who holds it and ask.
- **Only the listed device (and loopback) may use it.** The proxy is a relay to
  arbitrary URLs, so `start` requires `--device` or `--allow`, and refuses
  other clients with 403.
- **No bodies, no headers, no secrets** in anything it logs or you report.
  Names, counts, statuses and timings only.
- **Always finish with `stop`**, even after a failure. `stop` also clears every
  rule. A leftover rule produces false failures in later runs.
- **Never change the device's proxy setting silently.** It is a state change on
  shared hardware. Ask first, or ask the human to do it.
- Do not edit the app to make it use the proxy. Use its own Debug Options.

---

## Step 0: Preflight

1. Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md`) and
   read `qa.proxy`. It may name the settings screen, the URL form and any
   repo-specific rules. If it says "none", continue with the defaults here.
2. Check the tools: `mitmdump --version` and `python --version`. If mitmproxy
   is missing, tell the user how to install it (`winget install
   mitmproxy.mitmproxy` or `pip install mitmproxy`) and stop. Do not install
   it silently.
3. Check the device is reachable (ECP, port 8060) and get its IP.
4. Choose the script path and use it as `python <this skill>/scripts/rproxy.py`
   (called `rproxy` below). Needs no third-party Python packages.

**Windows with Git Bash:** an argument starting with `/` (like `/json`) is
rewritten to `C:/Program Files/Git/json`. `rproxy` repairs `--path-contains`
and warns, but prefer PowerShell, or `export MSYS_NO_PATHCONV=1` and then use
Windows-style paths (`C:/Users/...`) for the script path.

## Step 1: Start

```
rproxy start --device <roku-ip> [--port 8888]
```

- Takes about 15 s. It waits until the port accepts connections.
- Prints the address to put in the device (`<lan-ip>:<port>`) and the URL form
  (`http://{addr}/;{0}`).
- Exit 3 means the port is in use. It prints the owner. Ask the user: stop that
  program, or pick another `--port` (then the device address must change too).
- State and logs live in `~/.roku-proxy/` (override with `ROKU_PROXY_HOME`).

## Step 2: Point the device at it, and confirm

The QA build's Debug Options hold a proxy address, a URL form and an enabled
toggle. The address may already be right (if a previous run used the same
IP and port), so check before changing anything.

```
rproxy check-device <roku-ip> --seconds 30
```

This succeeds as soon as a request from the device appears. Launch or
re-launch the channel first. If it times out: wrong address, proxy toggle off,
the firewall blocks the port (Windows asks for an inbound rule for the port),
or the build is not a QA build. Report which, don't guess.

## Step 3: Per case: mark, rule, act, read, clear

```
rproxy mark TC-11                                  # start of this case's window
rproxy rule add --id r1 --op field:getMVPDConfiguration --status 429 --times 3
...drive the app (keys, launch, sign-in)...
rproxy summary --since-mark TC-11                  # counts, statuses, timestamps, gaps
rproxy rule clear                                  # before the next case
```

- **Mark first.** Summaries are filtered from a mark, so cases don't bleed into
  each other.
- **Identify requests by operation.** GraphQL calls are labelled by their
  `operationName`, else by the named operation, else `field:<root field>`
  (anonymous queries). Look at one summary before writing rules, because the
  label a test file expects (`ListProviders`) may not be what the wire shows.
- `summary` gives per label: count, status histogram, timestamps and the gaps
  between consecutive calls. That is the evidence for "exactly 3 calls, about
  2 s then 4 s apart".
- Add `--json` for machine reading. Use `rproxy status` to see running state,
  active rules, and clients seen.

Rule recipes and the full schema are in `rules-reference.md`.

## Step 4: Stop (always)

```
rproxy stop
```

It kills the proxy, verifies the port is closed, and clears the rules. Keep
`flows.jsonl` as evidence. Afterwards tell the user: **the device is still set
to the proxy address**, so proxied calls in the app fail until a proxy (this one
or Charles) is up again, or the Debug Options toggle is turned off.

---

## What the evidence can and cannot show

- A count of **0** only means something if the same window shows other traffic
  from that device (a liveness anchor). `summary` shows total flows and
  clients, so check them.
- Only traffic that uses the compose form reaches the proxy. A third-party SDK
  that ignores the app's proxy setting will not appear. Say "not observed", not
  "not sent".
- Rules apply on the way in or out, so a rule that "rewrites" a real answer
  still makes the real call. A rule that answers (`--status`) does not.
- Timing comes from the proxy's clock. The device's console clock differs, so
  correlate by order, not by timestamp.

## Failure modes

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| `start` exits 3 | Charles or another proxy holds the port | Report the owner, ask |
| `start` exits 4 | mitmproxy missing, or crashed at start | Show the log tail printed |
| `check-device` times out | Device points elsewhere, toggle off, firewall | Report the three checks |
| Every request is 403 | Device IP not in the allowlist | `stop`, restart with `--allow` for it |
| Rule never matches | Wrong label or a Git Bash path mangle | `summary` to see actual labels, then fix the rule |
| App seems stuck after the run | Device still points at a dead proxy | Start a proxy, or disable the toggle |

## Files

- `scripts/rproxy.py`: the CLI (start, stop, status, rule, mark, summary, check-device).
- `addon/roku_proxy_addon.py`: the mitmproxy addon (unwrap, allowlist, rules, flow log).
- `rules-reference.md`: rule schema, JSON path syntax, recipes for common fault cases.
