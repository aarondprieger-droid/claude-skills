---
name: sdlc-05a-roku-agentic-manual-tests
description: >
  Runs the on-device manual test cases from a manual-test-cases.md (written by
  sdlc-05-roku-manual-tests, or any file in the same TC-N format) agentically,
  against a Roku on the network: classifies each case by what it needs,
  sideloads the build, drives the app with ECP key presses, reads the debug
  console on port 8085, optionally adds temporary marker-tagged validation
  logging in an isolated copy of the tree and removes it afterwards, then
  writes a test-run-report.md with log evidence per case. Use when the user
  says "run the manual tests", "run the test cases on the Roku", "test this
  on the device", "automate the manual tests", "run TC-N", "agentic manual
  test run", or "start 5a". Runs after sdlc-05-roku-manual-tests (cases
  approved) and before or alongside sdlc-06-roku-test-validator. Never commits,
  never edits the human's working tree for probes, never ticks a box a human
  already ticked. Cases that need a proxy (forced 429/500, edited or delayed
  responses, request counts) run through the roku-proxy skill. Phone activation
  stays a human step: those cases run up to it and ask.
---

# Skill: sdlc-05a-roku-agentic-manual-tests

Executes the device-level checklist from Phase 5 as far as an agent can, and
says plainly which cases it could not decide. It works for any ticket or
effort: nothing here is specific to one story. Examples cite CBSENTAPPS-1278
only to show the shape of an answer.

**Pipeline position:** after `sdlc-05-roku-manual-tests` → feeds
`sdlc-06-roku-test-validator` (its `test-run-report.md` is evidence for the
validation report). It can also be used on its own, on any file in the
`TC-N` format.

**Hard constraints:**
- **Never commit or push.** Leave every change uncommitted.
- **Never put probes in the human's working tree.** Probed builds come from an
  isolated copy (Step 4). The real tree is only touched by the repo's normal
  build script, and only after the human agrees (Step 3).
- **Never print or log secrets**: device password, channel tokens, account
  credentials. Mask them when showing config (`sed -E 's/("Password": ")[^"]*/\1***/'`).
- **Never tick or untick a box a human ticked, or edit a human's comment.**
  Results are per expectation (see Step 7), not per case.
- **Never claim a pass that rests on an empty capture.** See "Liveness anchors".
- **Do not edit product source** to make a case pass. A failing case is a
  finding to report.
- **Ask before** sideloading, rebooting, signing out, or clearing channel data
  on the device. Each is a state change on a shared piece of hardware.
- **Whenever a step needs the user, stop and wait for their answer.** Never
  skip it, guess it, or work around it. See "Human handoffs" in Step 5.

---

## Step 0: Load context

1. Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
   "Loading the profile"). Mention which one you loaded. Use these keys:
   `build.command`, `build.cwd`, `build.side_effects`, `build.prereqs`,
   `qa.sideload`, `qa.proxy`, `qa.app_variants`, `conv.debug_flags`,
   `conv.logger`.
2. Resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate` → "Shared pipeline
   conventions". The inputs are `{EFFORT-DIR}/manual-test-cases.md` (or a path
   the user gives), plus `spec.md` and `review-report.md` if present, for
   acceptance-criteria context.
3. Read the test file in full. Extract the **Setup** section (build matrix,
   launch states, levers, log lines to watch, "must never appear" lines) and
   every `TC-N` block: title, setup, steps, each expected / must-not bullet
   with its own `Passed / Failed` line and `comment:` line (see `test_example.md`).
   Older files may have one blanket `Passed` / `Failed` pair per case; treat
   that as a single expectation.
   If the file has no such structure, stop and say so. Do not invent cases.

---

## Step 1: Classify every case

Read `case-classification.md` in this folder for the full rules. In short, each
case gets exactly one class, decided from its Setup and Steps text:

| Class | Meaning | Agent does |
|-------|---------|------------|
| **A** | Keys, launch and logs are enough | Runs it end to end |
| **A+** | As A, but a probe is needed to see the result | Runs it on the probed build (Step 4) |
| **B** | Needs a proxy rewrite, block, delay or request count | Runs it through the `roku-proxy` skill (Step 5b). Skipped as "needs proxy" only if the proxy can't be started. |
| **C** | Needs a human at a point (phone activation, QR scan, a physical action, a value only the user can read) | Runs up to that point, then does a **human handoff** (stop, ask, wait for the answer), verifies it, and continues |
| **D** | Needs real accounts, entitlements or data the agent doesn't have | Skip: "manual only" |

Show the user a classification table (case ID, title, class, one-line reason)
and the proposed run order. Add a short **"what I'll need from you"** list:
every human handoff the plan contains (for example "scan one QR code to sign
in, reused by TC-3, 6 and 22; read the Contact Us email line for TC-2 and 5"),
so the user knows what to expect and can be at the device. **Wait for approval
or corrections before touching the device.** Treat the user's correction as
final.

---

## Step 2: Preflight (read-only)

Check each item; report failures with the fix, don't work around them silently.

| Check | How | If it fails |
|-------|-----|-------------|
| Device reachable | ECP `query/device-info` (port 8060) via the Roku MCP `ecp` tool or `curl` | Ask for the IP; read it from the build config (`profile → build.prereqs`) |
| Developer mode and password | Build config has real values (not placeholders such as `127.0.0.1`, `username`) | Ask the user to fill the file. Never ask for the password in chat. |
| Console reachable | Open port 8085 from the shell (`scripts/capture-console.sh`). The MCP `logs` tool needs an `rk server`, so prefer the script. | Note that only ECP-visible checks are possible |
| Screenshots | `capture_screen`. Needs the dev password saved with `rk device update`. | Continue without; note screenshots unavailable |
| Proxy for class B | If any class B case is in the plan: `mitmdump --version` works, and note who holds the proxy port (Charles?) and what the device's proxy address is. Do not start anything yet. | Without mitmproxy, class B cases become "skipped: needs proxy" and you say how to install it. |
| Build target matches the case | Compare the Setup build matrix with the build config (`BuildEnv`, `BuildTarget`, feature flags) | Plan a rebuild |
| Working tree | `git status --porcelain`, saved to the scratchpad | Used by cleanup in Step 8 |

Also note environment quirks and handle them without editing repo scripts. For
example, on Git Bash a build script that parses JSON with `uname`-dependent
`sed` flags may leave trailing quotes in the IP and target; run it with
`uname() { echo Linux; }; export -f uname` for that one invocation.

---

## Step 3: Build and sideload

Follow `profile → qa.sideload` and `build.side_effects`. These scripts change
the working tree and install on the device, so:

1. Record `git status --porcelain` first (Step 2 did).
2. **Ask the user to confirm**, naming the device, build env and target, and
   which tracked files the build will rewrite (for video-roku: `manifest`,
   `images/`, `build/buildconfig.json` stays as is).
3. Run the build from the profile's `build.cwd`. If the plan needs both a V1
   and a V2 build, or both targets, **batch cases by build** so there is one
   sideload per build.
4. Success means the package exists and the device accepted it. A failed
   install is a separate failure from a failed build.
5. Launch the channel (ECP `POST /launch/dev`) and confirm it is up by reading
   a known line from the console. `query/app-ui` may report "No active app"
   during startup, which is not a failure.

---

## Step 4: Probes (optional, for class A+ cases)

Some "Expected" lines have no existing log line: a stored value, a cache hit,
which branch ran. Probes add temporary `print`/logger lines to make them
visible. Read `probe-protocol.md` in this folder before adding any. The rules
in brief:

- **Plan first.** List each probe: file, function, the line it adds, the case
  it serves, and what it prints. Show it to the user and wait for approval.
- **Isolated copy.** Copy the working tree (including uncommitted changes, which
  are what is under test) to a temp directory outside the repo, excluding
  `.git`, `node_modules`, `out`. Add probes only there. Build and sideload
  from the copy. Do **not** use `git worktree`: it checks out committed state
  and would test the wrong code.
- **Marker.** Every added line contains `AGENT_PROBE` plus the case ID, e.g.
  `AGENT_PROBE TC-4 nameIsId=true`.
- **Privacy.** Probes print booleans, counts, lengths or hashes. Never print the
  data the ticket says must not be logged (IDs, names, tokens, URLs, bodies).
- **Cases decided on a probed build are tagged `probed`** in the report. Where
  feasible, re-run the case once on the clean build and note whether the
  non-probe evidence agrees. Probes change code and timing.
- **Removal is a hard gate**, not a courtesy: Step 8 refuses to finish while
  `scripts/probe-scan.sh` finds the marker in the real tree, in the clean build
  zip, or in the device's installed channel.

---

## Step 5: Run the cases

**ECP/API facts:** for unfamiliar ECP endpoints or keys, check `~/.claude/skills/roku-shared/roku-docs.md` (roku-docs MCP) rather than guessing.

For each case in the approved order:

1. **Reach the starting state.** Use the Setup's launch-state table. Any step
   you cannot do yourself (sign-in activation, a QR scan, a physical action)
   is a **human handoff**: follow "Human handoffs" below. Never skip it,
   guess its outcome, or fake it.
2. **Start a capture** to `{scratchpad}/<run-id>/<TC-N>.log` with
   `scripts/capture-console.sh <host> <seconds> <file>` *before* the action
   under test, so launch lines are not lost.
3. **Act**: ECP `keypress` / `keysequence` with delays; launch and exit with
   `POST /keypress/Home` and `POST /launch/dev`. Prefer `keysequence` for
   navigation. If a UI position is uncertain, read `query/app-ui` and filter
   the saved file with `jq`; do not read the full tree into context.
4. **Observe.** Wait the time the case states, then read the capture.
5. **Judge** against the case's *Expected* and *Must not*:
   - Each expectation becomes a check: present line, absent line, count, order,
     timing gap.
   - **Liveness anchors.** An *absence* check (no X in the log) only counts if
     the same capture contains a line that must always be present when the
     app is running and the code path ran (for example the launch-check
     result line). Record the anchor line in the evidence. No anchor means
     the verdict is **inconclusive**, not pass.
   - Run the Setup's "must never appear" scan on every capture.
   - A check you cannot make from logs/UI (a name only visible in a QR code, a
     visual layout) is **not verified**. Never infer it silently. Say which
     part is unverified.
6. **Record** verdict: `pass`, `fail`, `inconclusive`, `blocked` (state could
   not be reached), `skipped (needs proxy / manual only)`, with the evidence
   (quoted log lines with timestamps, counts) and the capture file path.
7. **Clean up between cases** when the next case needs a different state:
   Home, relaunch. Ask before anything destructive (sign-out, clearing data).

### Human handoffs

Some steps only the user can do. Examples: scanning a QR code or typing a
code on a phone, approving an OS or firewall prompt, anything needing admin
rights, plugging or unplugging hardware, saving the developer password, reading
a value that only shows on a phone or TV (for example the text a QR code
encodes), signing in with an account the agent does not have, or any physical
action on the device or remote.

**Never act around a handoff**: no fake input, no reading credentials from
files to complete a sign-in the user should do, and never ask for a password or
token in chat. When the step is not something you can do, **stop and ask, and
do not continue until the user answers.**

How to hand off:

1. **Get everything ready first.** Put the app on the right screen (for the QR
   case, the sign-in screen showing the code), start the console capture and
   any proxy mark, so the moment the user acts is already being recorded.
2. **Ask with the `AskUserQuestion` tool** so the run blocks until they reply.
   If that tool is unavailable, end your message with the request and stop.
   Do not poll, do not carry on with other work that touches the same device.
3. **Make the ask self-contained.** The user may only see the question. Say:
   - what to do, in one or two concrete steps (where to look, what to scan,
     which account or provider to use);
   - what they should see when it works;
   - what you will do next, and which case this is for (`TC-N`);
   - for an observation, exactly what to report back (for example "the
     `TV Provider:` line from the email").
4. **Offer clear answers**: `Done`, `Couldn't do it / it failed`, and
   `Skip this case`. Add a case-specific option when it helps, such as
   "Different result" with room to describe it.
5. **Verify, don't trust.** After "Done", confirm from the logs or UI tree that
   the action happened (for a sign-in, the `regcode` then `authn` lines or the
   signed-in launch check). If the evidence disagrees, say so and ask again once.
   A human-reported observation is recorded as **human-reported** in the report,
   with the user's words, not as agent-verified.
6. **Time limit.** Do not wait forever inside a capture: if the user takes
   longer than the capture window, re-open a new capture after they answer and
   anchor on log lines after that time.
7. **Batch handoffs.** Before the run, list every handoff the approved cases
   need (the Step 1 table already tells you). Group cases that share one so the
   user acts once, for example a single sign-in that several cases can reuse,
   and do the other cases around it. Do not ask twice for the same thing.
8. **If they skip or don't answer**, mark the case `blocked (needs human)` or
   `skipped`, say why, and move on. Never mark it passed.

Keep each ask short. One action per question.

### Step 5b: Class B cases (proxy)

Follow the `roku-proxy` skill (`~/.claude/skills/roku-proxy/SKILL.md`) for the
mechanics. Do not re-implement them here. What this skill adds:

1. **One proxy session per run, not per case.** Before the first class B case,
   ask the user once: port, the device IP allowed, who currently holds the
   port, and that the device's Debug Options must point at this machine. Then
   `rproxy start`, `rproxy check-device`, and leave it up while the class B
   cases run (batched by build). **Stop it in Step 8 even if the run fails.**
2. **Baseline first.** Run one `rproxy summary` after a normal launch and read
   the operation labels the app really sends. If the test file names an
   operation differently (for example `ListProviders` vs `field:getMVPDConfiguration`),
   map it, note the mapping in the report, and flag the wording in the test
   file as a finding. A synthetic body must be copied from a real answer's
   shape, so capture one with a baseline run first.
3. **Per case:** `rproxy mark <TC-N>`, `rproxy rule add ...` for the case's
   fault, start the console capture, act, then `rproxy summary --since-mark
   <TC-N> --json` and read the capture. Always `rproxy rule clear` before the
   next case.
4. **Judge on both sources.** The proxy gives request counts, statuses and
   timing. The console capture gives what the app did with them. A case such
   as "3 calls, about 2 s then 4 s apart, then the fallback name" needs the
   proxy for the first part and the console for the second. Apply the same
   liveness-anchor rule: an expected count of 0 is only meaningful when the same
   window shows other traffic from the device.
5. **Timing tolerance.** Judge retry gaps within a stated tolerance (say the
   expected value ±0.5 s) and report the measured values, not just pass/fail.
6. **Rules that edit real answers** still make the real call, so they depend on
   the backend being reachable. If the backend is down, the case is `blocked`,
   not failed.
7. Never include bodies or provider data in the report. Use the proxy's names,
   counts and statuses.

If the proxy can't start (mitmproxy missing, port held by a program the user
won't stop, firewall), mark the class B cases `skipped (needs proxy)`, say
exactly why, and continue with the rest.

If the app crashes or shows a BrightScript error, stop that case, capture the
backtrace, report it as `fail` with the lines, and continue with the next case.
Do not retry a failing case hoping it passes; one clean re-run is allowed when
a timing flake is plausible, and it must be reported as a re-run.

---

## Step 6: Present the run

Before writing anything back, show the user a summary table (case, class,
verdict, one-line evidence) and the list of unverified or inconclusive items.
Highlight failures first.

---

## Step 7: Write results

1. Write `{EFFORT-DIR}/test-run-report.md` from `test-run-report-template.md`.
2. In `manual-test-cases.md`, results are recorded **per expectation**, in the
   format shown in `test_example.md`:
   ```
   - After step 1 you stay signed in.
     - [x] Passed / [ ] Failed
     - comment: (agent run <run-id>) 0 matches for `X`, anchor `Y` at 21:50:53
   ```
   Rules:
   - Tick `Passed` for an expectation the agent verified; tick `Failed` for one
     it saw fail. Leave both unticked for `not verified`, `inconclusive`,
     `blocked` and `skipped`, and say why in the comment.
   - Only touch an expectation when the human has ticked neither box on it.
     Never change a human's tick or comment; if the agent disagrees, put it in
     the report, not in their comment.
   - Write the agent's evidence into the `comment:` line, prefixed
     `(agent run <run-id>)`, short: key log lines, counts, capture path. Add
     `human-reported` where the user supplied the observation. If a comment
     already exists, append on a new line below it.
   - A case's verdict in the report is derived: all expectations passed =
     `pass`; any failed = `fail`; otherwise `inconclusive` or partial. A mixed
     case is normal, so one expectation can be ticked by the agent and the
     rest left for the human.
   - Never edit steps or expected text.
3. Do not edit `review-report.md`, `spec.md` or `plan.md`.

---

## Step 8: Cleanup and final gates

All of these must pass before saying the run is done:

1. **Probes gone**: `scripts/probe-scan.sh <real-tree> <clean-zip-if-built>`
   exits 0 (no `AGENT_PROBE` anywhere). If probes were used, rebuild a clean
   package from the real tree to prove it, and ask before re-sideloading so the
   device is left on a clean build.
2. **Temp copy deleted.**
3. **Working tree** compared with the Step 2 snapshot. List files the build
   changed. Offer to restore only those that were clean beforehand; never
   restore files the human had modified, and warn when restoring would wipe
   the device config the user filled in (back it up first).
4. **Proxy stopped**: if a proxy session was started, run `rproxy stop`, confirm
   the port is closed and the rules are cleared (`rproxy status`). Keep
   `flows.jsonl` and copy the summary used as evidence into the report.
5. **Device state**: tell the user anything left behind (signed in, a stored
   name, and **the device still pointing at the proxy address**, so proxied
   calls fail until a proxy is up or the Debug Options toggle is off).
6. Remind the user that nothing was committed.

---

## Failure modes this skill must handle

- **Empty or truncated capture**: reconnect, never pass on it.
- **Console replays old lines on connect**: timestamp-filter to the window
  after the action.
- **Wrong build running**: confirm via a build marker in the console or the
  version string before judging.
- **Device offline or rebooting mid-run**: mark remaining cases `blocked`,
  report, stop. Do not loop.
- **A case's Setup is ambiguous**: ask one question rather than guess a state.
- **User changes their mind about classification mid-run**: re-plan, don't
  re-run finished cases.

## Files in this skill

- `case-classification.md`: how to decide A, A+, B, C, D, with signals and examples.
- `probe-protocol.md`: how to add, tag, privacy-check and remove probes.
- `test-run-report-template.md`: the report structure.
- `scripts/capture-console.sh`: timed capture of the device console (port 8085).
- `scripts/probe-scan.sh`: fails if the probe marker is found in a tree or zip.
- Depends on the **`roku-proxy`** skill (`~/.claude/skills/roku-proxy/`) for
  class B cases: start, rules, counts and timing, stop.

## Out of scope

Automated phone activation (always a human step), parity checks that need real
accounts, and visual layout judgments. Cases needing these are classified C or
D and reported, not attempted. Proxy cases are in scope through `roku-proxy`.
