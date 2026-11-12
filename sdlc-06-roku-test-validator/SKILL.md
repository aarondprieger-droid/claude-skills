---
name: sdlc-06-roku-test-validator
description: >
  Phase 6 of the Roku ticket-to-PR SDLC. Takes the reviewed code and manual test cases approved in
  sdlc-04-roku-code-reviewer and validates it by writing roca unit tests, running
  bslint, and executing a channel package build — then produces a
  validation-report.md the human must approve before PR staging begins.
  Use this skill whenever the user approves the Phase 5 manual test cases and says
  anything like "proceed to testing", "start Phase 6", "run the tests", "validate
  the code", or "LGTM" after manual test cases. Always runs after
  sdlc-05-roku-manual-tests and before sdlc-07-github-pr-stager. Test failures always
  block approval. Lint warnings are reported but do not block. Never proceed
  to Phase 7 without explicit human approval of the validation report.
---

# Skill: sdlc-06-roku-test-validator

Phase 6 of the Roku Ticket-to-PR SDLC. Writes roca unit tests covering the
approved plan's test surface, runs the full validation suite (lint → tests →
package build), and produces a human-approved `validation-report.md`.

**Pipeline position:** Phase 6 of 7 → receives approved manual test cases → output feeds `sdlc-07-github-pr-stager`

**Test framework:** roca (headless BrightScript unit testing, no device needed)
**CI:** GitHub Actions (tests must pass locally before checkpoint presentation)
**Failure policy:**
- 🔴 Test failures       → BLOCK — checkpoint cannot be approved until fixed
- 🟡 Lint warnings       → REPORT only — human decides, does not block
- 🔴 Package build error → BLOCK — checkpoint cannot be approved until fixed

---

## Step 0 — Load context

Resolve `{EFFORT-DIR}` per `sdlc-08-checkpoint-gate` → "Shared pipeline
conventions", and confirm you are on the plan's feature branch
(`git branch --show-current`). Then load these artifacts before writing a
single test:

```
{EFFORT-DIR}/plan.md     ← test surface defined in Phase 2
{EFFORT-DIR}/spec.md     ← AC assertions (ground truth)
{EFFORT-DIR}/review-report.md  ← Phase 4 review: runtime-only ACs, fixed findings
{EFFORT-DIR}/manual-test-cases.md  ← Phase 5 manual cases (do not duplicate in roca)
```

From the **plan**, extract:
- The full test surface table (TEST-N entries with linked ACs)
- Mocking needs (API responses, Task node results to stub)
- Edge cases flagged for coverage
- Manual QA items (on-device only — these go into the report, not into roca)

From the **spec**, extract all GIVEN/WHEN/THEN assertions. Cross-reference
against the test surface — every AC must map to at least one TEST-N entry.
If any AC is uncovered, add a test case now before writing any code.

From the **review report**, extract:
- Runtime-only ACs — add each to the Manual QA list
- Findings fixed in Phase 4 — add a regression test for each one that is
  unit-testable (these were real bugs; a test keeps them fixed)

---

## Step 1 — Confirm roca setup

Before writing tests, verify roca is installed and configured in the repo.
Check for these files and their key contents:

```
package.json       — roca listed as devDependency: "@rokucommunity/roca"
bsconfig.json      — rootDir, files globs, and roca plugin entry
jest.config.js     — optional, roca can use its own config
```

For the expected shape of each config file, see:
`references/roca-setup.md`

If roca is **not yet installed**, do not install it silently. Present the
required setup steps to the human and ask them to run:

```bash
npm install --save-dev @rokucommunity/roca
```

Then confirm setup is complete before proceeding.

If roca **is installed**, note the version and confirm it matches the
patterns in `references/roca-setup.md`. Adapt test syntax to the installed
version if there are minor differences.

---

## Step 2 — Write the test files

### 2a. File location and naming

roca test files live alongside source files in a `__tests__/` directory that
mirrors the `source/` structure:

```
source/PlayerCardLogic.brs          ← source under test
source/__tests__/PlayerCardLogic.test.brs   ← roca test file
```

One test file per source file. Do not create a test file for `.xml` components
directly — test the paired `.brs` logic file instead.

Task node `.brs` files also get their own test file:
```
source/FetchContentTask.brs
source/__tests__/FetchContentTask.test.brs
```

### 2b. Test file structure

Every roca test file follows this structure:

```brightscript
' ============================================================
' [ComponentName]Logic.test.brs
' Tests for [ComponentName]Logic.brs
' Ticket: [TICKET-ID]
' Covers: [AC-1, AC-2, ...]
' ============================================================

function TestSuite__[ComponentName]() as object
  this = BaseTestSuite()
  this.Name = "[ComponentName]"

  this.addTest("TEST-1: [description from plan]", test_[testName])
  this.addTest("TEST-2: [description from plan]", test_[testName])
  ' ... one addTest per TEST-N entry

  return this
end function

' ----- TEST-1 ------------------------------------------------
function test_[testName]() as string
  ' Arrange
  [setup code]

  ' Act
  [invoke the function under test]

  ' Assert
  return m.assertXxx([actual], [expected], "[failure message]")
end function
```

See `references/roca-patterns.md` for the full assertion API, mocking
patterns, and Task node testing techniques.

### 2c. Coverage requirements

Write tests in this priority order:

1. **One test per AC assertion** — direct GIVEN/WHEN/THEN coverage. These are
   non-negotiable; every AC must be tested.

2. **Edge cases from the plan** — empty arrays, invalid/null inputs, error
   responses. Write these after AC coverage is complete.

3. **Guard clause tests** — verify that each `if x = invalid then return`
   guard in the generated code does not crash and returns gracefully.

Do NOT write tests for:
- SceneGraph rendering or visual layout (not testable in roca)
- Focus or key-press behaviour (on-device only)
- Anything flagged as "Manual QA" in the plan

### 2d. Mocking Task nodes and external dependencies

roca runs BrightScript without a Roku device, so `roUrlTransfer`, `roSGNode`
creation, and other platform objects must be stubbed. See
`references/roca-patterns.md` → "Mocking" section for the canonical approach.

The general pattern — inject a stub AA instead of a real roSGNode:

```brightscript
function test_fetchReturnsContent() as string
  ' Arrange — stub the task result directly
  mockResult = { title: "Test Video", thumbnailUrl: "https://example.com/thumb.jpg" }

  ' Act — call the handler that processes a task result
  result = processTaskResult(mockResult)

  ' Assert
  return m.assertEqual(result.title, "Test Video", "title should match mock")
end function
```

---

## Step 3 — Run the validation suite

Run all three checks in this order. Stop at the first 🔴 blocker and report
before continuing.

### 3a. bslint

```bash
npx bslint
```

Expected output: zero errors. Warnings are acceptable.

Capture the full output. For each warning, record:
- File and line number
- Warning code and message
- Judgment: expected (e.g. unused variable in a stub) or unexpected

If bslint errors are found (not warnings — errors), they block. Fix them
before proceeding to 3b.

### 3b. roca test suite

```bash
npx roca
```

All tests must pass. Zero failures permitted.

Capture:
- Total test count
- Pass count
- Fail count
- For each failure: test name, file, line, expected vs actual

If any test fails, fix the issue — either the test or the source code,
depending on which is wrong — and re-run before proceeding to 3c.

Do NOT proceed to the package build with failing tests.

### 3c. Channel package build

Zip the channel directory to verify it forms a valid Roku package. If the
repo uses `roku-deploy` or a Makefile target, use that. Otherwise:

```bash
# Using roku-deploy (if configured)
npx roku-deploy --package

# Or manual zip (Roku format: zip contents, not the folder)
cd /path/to/channel && zip -r ../channel.zip . -x "*.git*" -x "node_modules/*"
```

A successful build produces a `.zip` file with no errors. Confirm:
- Build completed without errors
- Output file exists and is non-zero bytes
- No missing `<script>` URI warnings in the build output (these indicate
  a `.brs` file referenced in XML that doesn't exist on disk)

---

## Step 4 — Produce validation-report.md

Assemble all results using the template in `references/validation-report-template.md`.

Save to the effort folder, next to the other phase artifacts. This is where
`sdlc-07-github-pr-stager` reads it:
```
{EFFORT-DIR}/validation-report.md
```

Commit the test files on the feature branch. Don't commit the report: it lives
in `.vscode/` (gitignored) like every other effort artifact, and Phase 7 puts
its results into the PR description.
```bash
git add <each test file you wrote>
git commit -m "[TICKET-ID] Add roca tests"
```

---

## Step 5 — Present for Checkpoint 6 approval

Determine overall status before presenting:

- If any test failed or the build failed → status is 🔴 BLOCKED
- If all tests pass and build succeeds, but lint warnings exist → status is 🟡 PASSING WITH WARNINGS
- If everything is clean → status is 🟢 PASSING

Present with this framing:

```
## Checkpoint 6 — Validation report

Validation complete for [TICKET-ID]. Overall status: [🟢 PASSING | 🟡 PASSING WITH WARNINGS | 🔴 BLOCKED]

**roca tests:**    [N] passed, [0] failed  ← must be 0 failures to proceed
**bslint:**        [0 errors, N warnings]
**Package build:** [✅ success | ❌ failed]

**AC coverage:**
  AC-1 → TEST-1 ✅
  AC-2 → TEST-2 ✅
  [...]

**Lint warnings:** [N] (listed in report — review but not blocking)
**Manual QA items:** [N] (listed in report — verify on device after merge)

Full report at: [EFFORT-DIR]/validation-report.md

[If 🔴 BLOCKED:]
  ❌ Cannot proceed until failures are fixed. I'll address them now.
  [Fix the failures, re-run, update the report, re-present this checkpoint.]

[If 🟢 or 🟡:]
  To approve and proceed to Phase 7 (PR staging), reply: "approved" or "LGTM"
  To request changes, describe what to fix.
```

**Hard rule:** If status is 🔴 BLOCKED, do not present the approval prompt.
Fix the failures first, re-run the full suite, update the report, then
re-present. Never ask the human to approve a failing validation.

**Do not proceed to `sdlc-07-github-pr-stager` until the human explicitly approves.**
Approval phrases: "approved", "LGTM", "looks good", "proceed", "go ahead".

---

## Step 6 — Update the SDLC definition (first ticket only)

If this is the first time Phase 6 has been run on this project, update the
SDLC definition to lock in the test framework decision:

```
../roku-sdlc-definition.md  →  Test Framework: roca
```

Also add the roca test file convention to the repo conventions reference:
```
../sdlc-01-jira-ticket-ingestion/01-roku-repo-conventions.md
  → tests/: source/__tests__/[ComponentName].test.brs
```

This only needs to happen once. Skip on subsequent tickets.

---

## Error handling

| Situation | Action |
|-----------|--------|
| roca not installed | Present setup steps to human; wait for confirmation before proceeding |
| Test fails due to roca mock limitation | Document limitation in report; propose an alternative assertion or mark as manual QA |
| bslint not installed / not configured | Skip lint step; note in report as "lint not configured — recommend setup" |
| Package build tool not found | Attempt manual zip; if that also fails, note in report and flag for human |
| A test written in Phase 6 reveals a bug introduced in Phase 3 or 4 | Fix the source code, commit the fix with `[TICKET-ID] Fix [description] found during test validation`, then re-run the full suite |
| AC has no testable unit (e.g. pure visual behaviour) | Mark it as Manual QA in the report; do not write a stub test that always passes |

---

## Reference files

- `references/roca-setup.md` — Expected roca config files and installation guide (read during Step 1)
- `references/roca-patterns.md` — Test structure, assertion API, mocking, Task node testing (read during Step 2)
- `references/validation-report-template.md` — Canonical report output template (read during Step 4)
