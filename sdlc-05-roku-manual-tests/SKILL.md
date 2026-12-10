---
name: sdlc-05-roku-manual-tests
description: >
  Phase 5 of the Roku ticket-to-PR SDLC. Takes the human-approved code review
  from sdlc-04-roku-code-reviewer and generates manual on-device test cases for the
  ticket — covering every acceptance criterion, the runtime-only ACs the review
  carried forward, the findings fixed in review, and regression risks — and
  writes them to manual-test-cases.md to be run on a Roku, either by hand or
  agentically via sdlc-05a-roku-agentic-manual-tests. Use this
  skill whenever the user approves a Phase 4 code review and says anything like
  "write manual test cases", "generate manual tests", "start Phase 5", "QA
  plan", "proceed to manual testing", or approves Checkpoint 4 (code review) with "LGTM" / "approved". A bare
  approval routes here only when the most recent checkpoint presented in
  the conversation was Checkpoint 4; otherwise see the routing table in
  sdlc-08-checkpoint-gate. Always
  runs after sdlc-04-roku-code-reviewer and before sdlc-06-roku-test-validator. Never proceed
  to Phase 6 without explicit human approval of the test cases.
---

# Skill: sdlc-05-roku-manual-tests

Phase 5 of the Roku Ticket-to-PR SDLC. Turns the approved spec, plan, and
review report into a runnable, device-level checklist: `manual-test-cases.md`.
This covers behaviour that unit tests cannot prove (focus, rendering,
playback, navigation, timing, multi-screen flows). In a repo with no test
framework (`profile → test.framework: none`, e.g. cbs-roku today), it also
covers every AC, because nothing else will.

**Pipeline position:** Phase 5 of 7 → receives approved code review → output feeds `sdlc-06-roku-test-validator`

**Output format:** `05-manual-test-cases-template.md`, modelled on the
CBSENTAPPS-1627 `manual-test-cases.md`.

**Who runs the cases:** the file is the single source of truth and can be
executed two ways, with the same format:
- **Manually** by a human with a device and the build.
- **Agentically** by `sdlc-05a-roku-agentic-manual-tests`, which sideloads,
  drives the app over ECP, reads the console on port 8085, uses the
  `roku-proxy` skill for forced 429/500, edited or delayed responses and
  request counts, and ticks the boxes it can verify (marked
  `(agent run <run-id>)`). It hands off to the human for phone activation,
  QR scans, physical actions and anything needing real accounts, and it
  writes `test-run-report.md`. A mixed run is normal: the agent does what it
  can and the human fills in the rest.

So write cases that both can use: exact log lines and strings, explicit
levers, and each human-only step called out as its own step so it is easy to
hand off. Don't write "check the logs" without saying which line.

**Pass/fail is per expectation, not per case.** Every bullet under
**Expected** (including each "Must not") gets its own
`- [ ] Passed / [ ] Failed` line and a `- comment:` line. The case result is
derived: all expectations passed = case passed. A tester can then record
that step 1 held but a "must not" was violated, and the agent can tick only
the expectations it verified.

**Hard constraints:**
- This skill **writes test cases; it does not run them.** A human or
  `sdlc-05a-roku-agentic-manual-tests` executes them. Leave every result box
  unchecked and every `comment:` empty.
- One behaviour per **Expected** bullet, so each can be ticked on its own.
  Never combine several observations in one bullet.
- Do not modify source code. The only throwaway edits are ones the cases
  describe for the human ("force active"), clearly marked for revert.
- Every case must be traceable to an AC, a review finding, or a regression risk.
  Do not invent behaviour the ticket doesn't change.
- Cases must be executable by someone who has the device and build but has not
  read the code.

---

## Step 0 — Load context

Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
"Loading the profile"). Its `qa.*` and `test.*` entries decide which
variants to cover, how testers build and sideload, and how they force states.
Resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate` → "Shared pipeline
conventions", then load:

```
{EFFORT-DIR}/spec.md            ← ACs, resolved open questions, boundaries
{EFFORT-DIR}/plan.md            ← file/function changes, Manual QA items, test surface
{EFFORT-DIR}/review-report.md   ← runtime-only ACs, fixed findings (R-N), deferred findings
{EFFORT-DIR}/deviations.md      ← plan deviations (may not exist)
```

Extract:
- **Every AC** (GIVEN/WHEN/THEN) from the spec, plus resolved open questions
  that define behaviour (cite them as `spec Q#`).
- **Manual QA items** listed in the plan's test surface.
- From the review report: **runtime-only ACs** (⬜), **findings fixed** in
  Phase 4 (each a real bug — a case should prove it stays fixed), and
  **deferred findings** (a case may confirm the known gap is acceptable).
- From deviations: behaviour that differs from the plan.

If spec or review report is missing, ask the user to confirm the ticket ID.
Do not guess. If the review report is 🔴 BLOCKED, stop and direct the human
back to Phase 4.

---

## Step 1 — Read the implementation

Read the changed code (the change set from the review report's "Change set"
table) **in full**. You are looking for what a tester needs to know that the
spec doesn't say:

- **Entry points and launch states** — how does a user reach each new code
  path? What data, config, or auth state selects each branch?
- **Levers** — remote config keys, API response fields, feature flags,
  manifest values, sign-in state that steer outcomes.
- **Observable signals** — `logger()` / `print` lines (copy the exact text),
  on-screen text, overlays, focus changes, screen-stack changes.
- **Teardown and cancel paths** — Back, Home, channel change, screen covered
  and uncovered, timer/observer cleanup.
- **Defaults, bounds, and bad-input fallbacks** — clamps, `invalid` guards,
  type coercion.
- **Every branch the diff adds** — each `if` / `else` / early return that a
  user can reach is a candidate case or a sub-variant.

---

## Step 2 — Plan the cases

Build the coverage map before writing prose. Each AC, runtime-only AC, fixed
finding, and manual-QA item from Step 0 must map to ≥ 1 case.

### 2a. Groups

Organise cases into lettered sections by behaviour, in this order where applicable:

1. **Happy paths** — one case per distinct path/state through the main flow
2. **Alternate actors/conditions** — e.g. unauthorized user, different content
   type, different host screen
3. **Config and bounds** — defaults, overrides, zero/negative/oversized/wrong-type values
4. **Display and teardown** — what appears, holds, and is fully gone afterwards
5. **Cancel and interruption** — Back, Home, channel change, stacked screens
6. **Regression** — adjacent existing flows that share code and must be unchanged

### 2b. Case design rules

- **One behaviour per case.** Use "Same as TC-N, but …" for variants rather
  than copying steps.
- **Test the code review fixes.** For every fixed Critical/Required finding
  with user-visible impact, write a case that reproduces the original failure
  scenario and expects the fixed behaviour. Reference it as `review R-N`.
- **Include "must not" expectations** wherever a failure mode is known: black
  frame, duplicate screen, stuck overlay, leaked log line, restarted stream.
- **Mark optional cases** (extra hardware, specific config) as optional/N/A-able.
- **Don't duplicate unit tests.** Skip logic that the plan's test surface
  already covers with a unit test, unless the *integration* is the risk. If
  the repo has no test framework, there's nothing to skip.
- **Cover the app variants that matter** (`profile → qa.app_variants`), e.g.
  login states in cbs-roku, `sports` and `news` targets in video-roku. Use a
  result checkbox per variant (next rule) unless the change is clearly
  variant-specific.
- **Host-screen / variant coverage.** If a change is hosted on several screens
  (or behind a feature flag with on/off paths), add a result checkbox per
  variant instead of a case per variant, unless steps differ.

### 2c. Priority and sign-off

Rank cases into a "Priority order if time-constrained" list: core happy
paths → highest-risk new code (review-fix paths) → teardown/cancel →
config/bounds → everything else.

Build the "Remaining for sign-off" list: priority gate, variant coverage
gaps, open product/config questions from the spec, and "throwaway edits
reverted before commit" if any case uses one.

---

## Step 3 — Produce manual-test-cases.md

Write the file using `05-manual-test-cases-template.md`: title, scope
preamble, **Setup** (build, states table, levers, forcing techniques, log
lines, tips), lettered sections of `TC-N` cases, priority order, sign-off.

Setup guidance:
- State **how to force hard-to-reach conditions**, easiest first: a QA
  fixture to wait on → an API-response rewrite (`profile → qa.proxy`: the
  repo's `proxy` skill in cbs-roku; a manual mitmproxy/Charles setup where
  the repo has no skill) → a throwaway local edit (state the function and
  "revert before committing").
- Quote log lines and on-screen text **exactly** as they appear in the code.
- For build/deploy, point to `profile → qa.sideload` (e.g. the repo's
  `sideload` skill in cbs-roku, `cd build && bash sideload.sh` with
  `buildconfig.json` set in video-roku) rather than repeating the steps.
  Name the environment and target the tester should build.

Save to:
```
{EFFORT-DIR}/manual-test-cases.md
```

Self-check before presenting:
- [ ] Every AC maps to ≥ 1 case; every runtime-only AC and fixed finding has a case
- [ ] No case relies on a code detail the Setup section doesn't explain
- [ ] Log lines / strings match the source
- [ ] TC numbers are continuous and unique; all result boxes unchecked, comments empty
- [ ] Every Expected / Must-not bullet has its own `Passed / Failed` line and `comment:` line; no case-level blanket pass/fail
- [ ] Steps only a human can do (phone activation, QR scan, physical action) are explicit, so 5a can hand off cleanly
- [ ] No placeholder text remains

---

## Step 4 — Present for Checkpoint 5 approval

```
## Checkpoint 5 — Manual test cases

Manual test cases written for [TICKET-ID].

**Cases:**            [N] across [N] sections
**AC coverage:**      [N]/[M] ACs covered ([N] runtime-only ACs included)
**Review fixes:**     [N]/[M] fixed findings have a regression case
**Priority cases:**   TC-[a], TC-[b], … (run these first)
**Needs special setup:** [e.g. mitmproxy rewrite, two devices, signed-out account]
**Human-only steps:** [e.g. phone activation, QR scan; the rest can be run by 5a]

Full file at: [EFFORT-DIR]/manual-test-cases.md

To approve and proceed to Phase 6 (automated tests & validation), reply: "approved" or "LGTM"
To run the cases on a device now, run them by hand, or say "run the manual tests" to use sdlc-05a-roku-agentic-manual-tests.
To request changes, describe what to add, remove, or reword and I'll update and re-present.
```

The checkpoint approves **the content of the test cases**, not their
execution results. Running them (by hand or via
`sdlc-05a-roku-agentic-manual-tests`) can happen in parallel with Phase 6;
unchecked boxes do not block the pipeline. `sdlc-07-github-pr-stager`
carries the file and its sign-off checklist into the PR's Manual QA section.

**Do not proceed to `sdlc-06-roku-test-validator` until the human explicitly approves.**
Follow `sdlc-08-checkpoint-gate` for approvals, change requests, and ambiguity.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Spec or review report missing | Ask the human to confirm the ticket ID. Do not guess. |
| Review report is 🔴 BLOCKED | Stop; direct the human back to Phase 4. |
| An AC has no observable on-device behaviour | Note it in the case list as "not manually verifiable" with the reason; do not write a vacuous case. |
| Can't determine exact log text or UI string from the code | Read the source again; if still unknown, describe the behaviour without quoting and flag it in the checkpoint summary. |
| A launch state can't be reached without backend changes | Document the proxy/forcing technique that does work; if none, mark the dependent cases optional and list the gap under "Remaining for sign-off". |
| A manual-test-cases.md already exists | Ask whether to replace or extend. Preserve any ticked result boxes when extending. |
| Writing the cases reveals a likely bug in the code | Do not fix it here. Report it to the human and recommend returning to Phase 4. |

---

## Reference files

- `05-manual-test-cases-template.md` — Canonical `manual-test-cases.md` format and case-writing conventions (read during Step 3)
- `sdlc-05a-roku-agentic-manual-tests` — runs these cases on a device agentically; its `test_example.md` shows the per-expectation result format filled in
