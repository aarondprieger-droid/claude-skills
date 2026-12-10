---
name: sdlc-06-roku-test-validator
description: >
  Phase 6 of the Roku ticket-to-PR SDLC. Takes the reviewed code and the
  manual test cases approved in sdlc-05-roku-manual-tests and validates the
  branch with whatever the repo actually has, as listed in its
  .claude/roku-repo-profile.md: it writes and runs unit tests where the repo
  has a test framework (e.g. Rooibos via brighttest in video-roku), runs lint
  where configured, and always runs the repo's channel build (e.g. make build
  in cbs-roku, build/sideload.sh in video-roku). It then produces a
  validation-report.md the human must approve before PR staging begins. Use
  this skill whenever the user approves the Phase 5 manual test cases and says
  anything like "proceed to testing", "start Phase 6", "run the tests",
  "validate the code", "build it", or approves Checkpoint 5 (manual test cases) with "LGTM" / "approved". A bare
  approval routes here only when the most recent checkpoint presented in
  the conversation was Checkpoint 5; otherwise see the routing table in
  sdlc-08-checkpoint-gate. Always
  runs after sdlc-05-roku-manual-tests and before sdlc-07-github-pr-stager.
  Test and build failures block approval; a repo with no test framework or
  linter is reported, not blocked. Never proceed to Phase 7 without explicit
  human approval of the validation report.
---

# Skill: sdlc-06-roku-test-validator

Phase 6 of the Roku Ticket-to-PR SDLC. Validates the feature branch with the
repo's own tooling (unit tests where they exist, lint where it's configured,
and the channel build always) and produces a human-approved
`validation-report.md`.

**Pipeline position:** Phase 6 of 7 → receives approved manual test cases → output feeds `sdlc-07-github-pr-stager`

**Repo profile, effort folder and branch rules:** see `sdlc-08-checkpoint-gate`
→ "Shared pipeline conventions". Every tool, command and path in this phase
comes from the repo profile (`.claude/roku-repo-profile.md`, sections 5–6).
Repos differ a lot here. In the two known repos:

| | cbs-roku | video-roku |
|---|---|---|
| Unit tests | none (`test.phase6_policy`: build only) | Rooibos via brighttest, `npm test` |
| Lint | none | none |
| Build | `make build`, safe to run | `cd build && bash sideload.sh`; rewrites tracked files and installs to a device |

**Failure policy:**
- 🔴 Test failures (when the repo has tests) → BLOCK until fixed
- 🔴 Build failure → BLOCK until fixed
- 🟡 Lint warnings → reported; the human decides
- 🟡 No test framework / no linter in this repo → reported as a note, never
  a block. The ACs are covered by the Phase 5 manual cases instead.

---

## Step 0 — Load context

Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
"Loading the profile"). Read sections 5 (Build) and 6 (Tests & lint) closely.
They decide which of Steps 2–3 apply.

Resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate`, and confirm you are on
the plan's feature branch (`git branch --show-current`). Then load:

```
{EFFORT-DIR}/plan.md               ← test surface defined in Phase 2
{EFFORT-DIR}/spec.md               ← AC assertions (ground truth)
{EFFORT-DIR}/review-report.md      ← runtime-only ACs, fixed findings
{EFFORT-DIR}/manual-test-cases.md  ← Phase 5 manual cases (don't duplicate them as unit tests)
```

From the **plan**, extract the test surface (TEST-N entries with linked ACs,
spec files, any registration steps), mocking needs, edge cases, and Manual QA
items.

From the **spec**, extract all GIVEN/WHEN/THEN assertions.

From the **review report**, extract runtime-only ACs (to Manual QA) and the
findings fixed in Phase 4 (regression tests where they can be unit-tested).

## Step 1 — Choose the validation mode

| `profile → test.framework` | Mode | What runs |
|---|---|---|
| A framework (e.g. Rooibos via brighttest) | **Test + build** | Steps 2, 3a (if lint), 3b, 3c |
| `none` | **Build only** | Step 3a (if lint) and 3c. Skip Step 2 and 3b. |

Always follow `test.phase6_policy` where it says something more specific.
State the mode in your first message of the phase, e.g. "cbs-roku has no
test framework. Per its profile, Phase 6 is build-only, and the ACs are
covered by the Phase 5 manual cases."

**Build-only mode is a complete, passing outcome, not a degraded one.** Don't
install a test framework, scaffold test infrastructure, or write tests nothing
can run. If the human wants tests in such a repo, that's a separate ticket.

---

## Step 2 — Write the unit tests (Test + build mode only)

### 2a. Follow the repo's test conventions

**When the framework is Rooibos/brighttest, run `sdlc-06a-roku-unit-test-writer`
for 2a–2b** and use the "Unit tests written" summary it returns for the report.
It covers classification, registration, hosts, writing, and the break-it
check. The notes below stay as the framework-agnostic fallback and as the
rules that apply to any repo.

Everything about the tests comes from the profile and the repo itself:
- **Where and how they're named:** `test.location`, `test.file_pattern`
  (video-roku: `tests/source/<Subject>.spec.bs`; host components and fakes
  live in `tests/components/`, fixtures in `tests/fixtures/`).
- **Syntax and patterns:** if `test.helper_skill` names a repo-local skill
  (video-roku: `writing-rooibos-tests`), read it and follow it. It reflects
  how the repo's tests are actually written. Also read 1–2 existing spec files
  as models (nearest-neighbour rule, `roku-shared/repo-profile.md`).
- **Registration:** do any `test.registration` step. In video-roku, a source
  file under test must be added to `sourceGlobs` in `brighttest.json`, or
  the spec can't see it.

See `references/test-frameworks.md` for what's known about each framework
and what to do when a repo uses one not listed there.

### 2b. Coverage

Write tests in this order:
1. **One test per AC that has unit-testable logic.** Cover the GIVEN/WHEN/THEN
   directly.
2. **Regression tests for Phase 4 fixes** that can be unit-tested. These were
   real bugs, and a test keeps them fixed.
3. **Edge cases from the plan**: empty arrays, `invalid` inputs, error responses.
4. **Guard clauses**: each `if x = invalid then return` in new code handles
   bad input without crashing.

Don't write unit tests for rendering, layout, focus or key handling. Those
belong in Manual QA. Never write a test that can't fail just to fill the
coverage table. An honest "⬜ Manual QA" row is more useful than a vacuous ✅.

---

## Step 3 — Run the validation

Run in this order. Stop at the first 🔴 blocker, fix it, and re-run from the
top. A source fix can break an earlier step.

### 3a. Lint (only if `lint.command` is set)

Run `profile → lint.command`. Errors block; warnings are recorded with a
judgment (expected or review-recommended). If `lint.command` is `none`, note
"lint not configured in this repo" in the report and move on. That isn't a
finding against the ticket.

### 3b. Unit tests (Test + build mode only)

Run `profile → test.command` (video-roku: `npm test`). Zero failures are
required. Capture totals and, for each failure, the test name, file, expected
vs actual, and message.

When a test fails, decide whether the test or the source is wrong and fix
that one. A source fix goes on the feature branch with its own commit (see
Error handling).

### 3c. Channel build (always)

Run `profile → build.command` from `build.cwd`. Before running, read
`build.side_effects` and `build.prereqs`:

- **No side effects on tracked files** (cbs-roku `make build`): run it.
- **Rewrites tracked files or touches a device** (video-roku `sideload.sh`):
  1. Tell the human what the build will do (files it regenerates, the device
     it installs to) and ask before running. The device install is an action
     on hardware, and the file rewrites can collide with their own local
     edits.
  2. Record `git status --porcelain` before the build.
  3. Run the build.
  4. Afterwards, `git restore` **only** the tracked files that were clean
     before the build and are now modified. Never restore a file the human had
     already modified. List anything you left alone.
- **Missing prerequisites** (e.g. no `.env` secrets): a build that warns about
  placeholder secrets is still a valid local validation build. Note the
  warning. If the build refuses to run, report what's missing and ask.

Judge success by `build.success_check`, not by exit code alone. In
video-roku, a failed device install after the zip is written is reported
separately and isn't a build failure. Also scan the output for `<script>` URI
or missing-file errors. Those mean an `.xml` references a `.brs` that isn't
where the URI says.

---

## Step 4 — Produce validation-report.md

Fill in `references/validation-report-template.md`, keeping only the sections
for the checks that ran in this repo's mode. Save it beside the other phase
artifacts, where `sdlc-07-github-pr-stager` reads it:

```
{EFFORT-DIR}/validation-report.md
```

Commit only the test files and any registration change (e.g.
`brighttest.json`) on the feature branch, in `profile → git.commit_style`:

```bash
git add <each test file you wrote> <registration file, if changed>
git commit -m "test(<TICKET-ID>): add unit tests for <subject>"
```

Don't commit the report (the effort root is gitignored), build output, or any
file the build regenerated. In build-only mode, Phase 6 usually commits
nothing.

---

## Step 5 — Present for Checkpoint 6 approval

Overall status:
- Any test failure or build failure → 🔴 BLOCKED
- Everything that ran passed, but there are lint warnings or notes (e.g. build-only mode, device install skipped) → 🟡 PASSING WITH NOTES
- Everything that ran passed cleanly → 🟢 PASSING

```
## Checkpoint 6 — Validation report

Validation complete for [TICKET-ID] in [repo] ([Test + build | Build only]). Overall status: [🟢 | 🟡 | 🔴]

**Unit tests:**    [N passed, 0 failed | "none — no test framework in this repo (profile)"]
**Lint:**          [0 errors, N warnings | "not configured in this repo"]
**Build:**         [✅ <output zip> | ❌ failed] [— device install: ✅ | skipped | failed (not blocking)]

**AC coverage:**
  AC-1 → TEST-1 ✅
  AC-2 → ⬜ Manual QA (TC-3)
  [...]

**Working tree after build:** [clean | restored <files> | left alone: <files you had modified>]
**Manual QA items:** [N] (in report and manual-test-cases.md)

Full report at: [EFFORT-DIR]/validation-report.md

To approve and proceed to Phase 7 (PR staging), reply: "approved" or "LGTM"
To request changes, describe what to fix.
```

**Hard rule:** if status is 🔴 BLOCKED, don't present the approval prompt.
Fix the failure, re-run, update the report, and re-present. Never ask the
human to approve a failing validation.

**Do not proceed to `sdlc-07-github-pr-stager` until the human explicitly approves.**
Follow `sdlc-08-checkpoint-gate` for approvals, change requests, and ambiguity.

---

## Error handling

| Situation | Action |
|-----------|--------|
| Profile has no section 5/6 or says `unknown` | Ask the human how this repo builds and tests; offer to update the profile with the answer |
| Profile says there's a test framework but the command isn't found (e.g. `node_modules` missing) | Report it and ask the human to install dependencies (`npm ci`). Don't install packages yourself. |
| A test fails because of a framework limitation (can't mock a platform object) | Note the limitation, move that case to Manual QA, and explain why in the report |
| Build command not found or the script moved | The profile is stale. Report it, propose the corrected `build.*` rows, and ask before running anything else. |
| Build would install to a device and the human declines | Skip the build only if they say so. Record "build not run — declined" as 🟡 and say Phase 7 will flag it in the PR. |
| Validation reveals a bug from Phase 3 or 4 | Fix the source, commit it as `fix(<TICKET-ID>): <what> found during validation`, and re-run everything |
| An AC has no unit-testable logic | Mark it Manual QA in the report; don't write a placeholder test |

---

## Reference files

- `~/.claude/skills/roku-shared/repo-profile.md` — Loading the profile, nearest-neighbour rule (read during Step 0)
- `references/test-frameworks.md` — Known Roku test frameworks and how this phase uses each (read during Step 2)
- `references/validation-report-template.md` — Report template (read during Step 4)
