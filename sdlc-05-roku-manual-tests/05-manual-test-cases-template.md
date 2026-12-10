# Manual Test Cases Template

Canonical format for `manual-test-cases.md`, produced by `sdlc-05-roku-manual-tests`
(Phase 5). Modelled on the CBSENTAPPS-1627 file at
`.agent/efforts/epic-CBSENTAPPS-1223/story-CBSENTAPPS-1627/manual-test-cases.md`.

Rules for filling it in:
- Delete any section that does not apply (e.g. no regression cases). Never leave placeholder text.
- Section letters (A, B, C…) group cases by behaviour. TC numbers run continuously across sections and are never reused.
- Every **Expected** bullet gets its own result line (`- [ ] Passed / [ ] Failed`) and a `- comment:` line. All are left **unchecked** and the comment lines left empty. Whoever runs the case (a human, or `sdlc-05a-roku-agentic-manual-tests`) fills them in. There is no blanket pass/fail per case.
- Reference code by function/file name, not line number (lines drift).
- Write for a QA engineer who has the device and the build but has not read the code.

---

## Template

````markdown
# Manual test cases: [TICKET-ID] — [Ticket summary]

These cases cover the changes in this ticket:
- [Behaviour or code area 1: `file.brs` `functionName()`, …]
- [Behaviour or code area 2]
- [...]

[One line on why these are manual, e.g. "Automated tests are deferred to the end of the epic (spec Q1). These cases are the verification for this ticket." or "These cover the runtime-only ACs that unit tests cannot reach." or "This repo has no automated tests, so these cases are the verification for every AC."]

---

## Setup

**Build:** [How to sideload per `profile → qa.sideload`: environment, target/brand (`qa.app_variants`), manifest/config flags, debug console port, anything already set in the working tree.]

**[The states / preconditions]:** [Table or list of the distinct launch states the cases refer to, and how to reach each one.]

| State | How to reach it | Screen |
|-------|-----------------|--------|
| **[A]** — [name] | [data/config/auth conditions] | [screen] |

**Levers per case:** [Config values, flags, API response fields, auth state, or device settings that steer a case toward a given outcome.]

**Forcing [the hard-to-reach condition]:** [Ordered, easiest first. Typical options: a QA fixture you can wait on; an API-response rewrite per `profile → qa.proxy` (the repo's `proxy` skill if it has one); a throwaway local edit — and state clearly "Revert it before committing."]

**Log lines to watch** (`logger().info` / `print`):
- `[exact log text]`: [when it prints and what it tells you]

**Tip:** [Anything that shortens the loop, e.g. lowering a timeout for cases that aren't about the timeout.]

---

## A. [Behaviour group] ([AC-N / review R-N refs])

### TC-1 — [State / path] → [expected outcome, in one line]
**Setup:** [Preconditions specific to this case; refer to Setup states by name.]
**Steps:**
1. [Action]
2. [Action]
3. [Observation to make]

**Expected:**
- [Observable result, including exact log lines and on-screen text]
  - [ ] Passed / [ ] Failed
  - comment:
- Must not: [what must NOT happen (black frame, duplicate screen, stuck overlay, extra log line)]
  - [ ] Passed / [ ] Failed
  - comment:

### TC-2 — [...]
**Setup:** Same as TC-1, but [difference].
**Steps:** Same as TC-1.
**Expected:**
- [...]
  - [ ] Passed / [ ] Failed
  - comment:

---

## B. [Next group]

[Shared setup for the group, if several cases use it.]

### TC-N — [...]
[...]

---

## [Cancel / teardown / interruption group]

For each case, [shared action]. 

**Expected for every case in this section:**
- [Shared expectation]

### TC-N — [Interruption 1]
Expected: same as the shared expectations above. Copy each shared bullet here with its own result line:
- [Shared expectation]
  - [ ] Passed / [ ] Failed
  - comment:

---

## Regression checks

### TC-N — [Existing flow] is unaffected
**Steps:** [...]
**Expected:**
- [Behaves exactly as before this ticket: say what to look at.]
  - [ ] Passed / [ ] Failed
  - comment:

---

## Priority order if time-constrained

1. **TC-N, TC-N:** [the core happy path(s)]
2. **TC-N, TC-N:** [the highest-risk new code, e.g. review-fix paths]
3. **TC-N…:** [teardown / cancel]
4. **TC-N…:** [config / bounds]
5. Everything else.

## Remaining for sign-off

- [ ] All priority 1-3 cases pass on at least one device
- [ ] [Coverage gap to close, e.g. legacy host screen covered]
- [ ] [Open product/config question to confirm]
- [ ] Any throwaway "force" edits reverted before commit
````

---

## Case-writing conventions

| Element | Convention |
|---------|-----------|
| Title | `TC-N — [path/state] → [outcome]`; one line, scannable |
| Setup | Name states from the Setup section; never repeat the full recipe |
| Steps | Numbered, one action each, ending with what to watch. Use "Same as TC-N" for repeats |
| Expected | Bullets. Quote exact log lines/on-screen text in backticks. Always include at least one "must not" bullet where a failure mode is known |
| Result block | One `  - [ ] Passed / [ ] Failed` line under **each** Expected bullet (including each "Must not"), then `  - comment:` (optional free text: what was seen, log lines, device). One expectation per bullet so each can be ticked on its own. For a per-variant expectation (e.g. per host screen) add one result line per variant, labelled. Add `/ [ ] N/A` when optional hardware/config is needed. A case with a single expectation may put the result line directly under the **Expected:** line |
| Case verdict | Not stored. A case passes when every expectation passed; any Failed makes it failed |
| Value capture | Where a value must be recorded (e.g. random delays), add a line under that expectation: `  - values: ___ ___ ___` |
| Traceability | Mention the AC (`AC-4`), review finding (`review R-2`), or spec question (`spec Q5`) the case exists for, in the section heading or the relevant bullet |
| Optional cases | Mark `(optional)` or `(config-dependent)` in the title and explain the dependency in Setup |
