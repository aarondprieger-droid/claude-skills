# Roku Ticket-to-PR SDLC Definition
**Skill Set:** Autonomous Agent / AI-Powered Code Writing  
**Target App:** Roku channel repos (BrightScript + SceneGraph), e.g. `cbs-roku`, `video-roku`. Each repo's layout, build, tests and git workflow are described in its `.claude/roku-repo-profile.md` (spec: `roku-shared/repo-profile.md`)  
**IDE:** Visual Studio Code  
**Ticket System:** Jira  
**Source Control:** GitHub  
**Test Framework:** Per repo (`profile → test.framework`): video-roku uses Rooibos via brighttest; cbs-roku has none (Phase 6 is build-only)  
**Autonomy Model:** Checkpoint-heavy — human approves each phase before proceeding

---

## Overview

This SDLC defines the end-to-end pipeline an AI agent follows to take a Jira ticket from raw description to a staged GitHub pull request for a Roku channel application. The pipeline is divided into **7 sequential phases**, each followed by a **human approval checkpoint**. The agent does not proceed to the next phase until the human explicitly approves the current phase's output.

An optional **Phase 0** (`jira-ticket-to-markdown`) can run first. It mirrors the Jira ticket into `{EFFORT-DIR}/ticket.md`, which Phase 1 reads as its primary source. Phase 0 has no checkpoint of its own: `ticket.md` is reviewed as part of Checkpoint 1. The shared approval protocol, effort-folder rules and branch rules all phases follow live in `sdlc-08-checkpoint-gate`, which is a protocol, not a phase.

---

## Phase 1 — Ticket Ingestion & Analysis

**Goal:** Transform a raw Jira ticket into a structured, unambiguous internal spec the agent can act on.

**Inputs:**
- Jira ticket (title, description, acceptance criteria, labels, priority, linked tickets)

**Agent actions:**
1. Pull the full ticket payload from Jira via API or MCP connector
2. Classify ticket type: `feature` | `bug` | `refactor` | `chore` | `spike`
3. Extract and structure:
   - What to build / change (functional requirements)
   - What NOT to touch (explicit or inferable boundaries)
   - Acceptance criteria (converted to testable assertions)
   - Labels, priority, linked tickets, attached assets
4. Map impacted files and modules in the Roku codebase:
   - Identify SceneGraph components (`.xml`) likely affected
   - Identify BrightScript files (`.brs`) likely affected
   - Identify test files that need updating (per `profile → test.framework`)
5. Surface ambiguities — list anything underspecified with a recommended default assumption
6. Produce a **Spec Document** (structured markdown output)

**Output:** `spec.md` — structured requirements, impacted file list, open questions with proposed defaults

**Checkpoint 1 — Human approves spec:**
- Reviewer confirms requirements are correct and complete
- Reviewer resolves any open questions flagged by the agent
- Reviewer approves or edits the impacted file list
- ✅ Agent proceeds to Phase 2 only after explicit approval

---

## Phase 2 — Planning & Design

**Goal:** Produce a concrete, file-level implementation plan the agent can execute deterministically.

**Inputs:** Approved `spec.md` from Phase 1

**Agent actions:**
1. Generate an implementation plan:
   - List of files to **create** (with intended purpose)
   - List of files to **edit** (with description of changes)
   - List of files that **must not be changed**
2. Design SceneGraph component structure:
   - Component hierarchy (parent/child relationships)
   - New or modified `.xml` component definitions
   - Field definitions (`<interface>` fields, types, observers)
3. Design BrightScript module breakdown:
   - New `.brs` functions, libraries, and utility scripts
   - Observer patterns to wire up (`observeField` / `observeFieldScoped`)
   - Task nodes for any async operations (network, file I/O)
   - Roku-specific constraints flagged (memory limits, render thread safety)
4. Define test surface:
   - Unit test cases to write (per `profile → test.framework`; none if the repo has no framework)
   - Integration touchpoints to verify
   - Edge cases derived from acceptance criteria
5. Draft PR description skeleton (title, summary, test plan section)
6. Produce a **Plan Document**

**Output:** `plan.md` — file-level implementation plan, component design, test surface, PR description skeleton

**Checkpoint 2 — Human approves plan:**
- Reviewer confirms the implementation approach is correct
- Reviewer catches architectural issues before any code is written
- Reviewer approves or adjusts the test surface
- ✅ Agent proceeds to Phase 3 only after explicit approval

---

## Phase 3 — Code Generation

**Goal:** Write all code changes defined in the approved plan, following repo conventions and Roku best practices.

**Inputs:** Approved `plan.md` from Phase 2, access to the local codebase

**Agent actions:**
1. Execute the plan file-by-file in dependency order (create/edit files)
2. BrightScript `.brs` files:
   - Follow existing function and library conventions in the repo
   - No synchronous I/O on the render thread — use Task nodes
   - Observer pattern for reactive data binding (`observeField` / `observeFieldScoped`)
   - Use `m.` scope intentionally; avoid polluting global scope
3. SceneGraph `.xml` files:
   - Declare `<interface>` fields with explicit types
   - Use `<children>` for static layout, code for dynamic
   - Follow existing component naming conventions
4. Follow repo code style:
   - Indentation, naming, file structure as observed in codebase
   - No dead code, no commented-out blocks
5. Make incremental, logical commits with descriptive messages:
   - Format: `[TICKET-ID] <verb> <what>` (e.g. `[APP-123] Add PlayerCard component`)
6. Record any deviations from the plan in `deviations.md` (not as inline code comments)

**Output:** Modified/created source files committed to a feature branch (`feature/[TICKET-ID] short-description`)

**Checkpoint 3 — Human reviews the diff:**
- Reviewer inspects generated code in VS Code / GitHub diff view
- Reviewer checks for correctness, style, and Roku-specific issues
- Reviewer may request targeted edits before proceeding
- ✅ Agent proceeds to Phase 4 only after explicit approval

---

## Phase 4 — Code Review

**Goal:** Verify the change does what the ticket asks — no more, no less — and meets code-quality standards before tests are written against it.

**Inputs:** Approved diff from Phase 3, `spec.md`, `plan.md`, `deviations.md` (if any)

**Agent actions:**
1. Collect the change set: committed changes vs. the base branch, plus uncommitted and untracked files
2. **Trace against the ticket:**
   - Map every acceptance criterion to the code that implements it (`path:line`) — Met / Partial / Missing / Runtime-only
   - Compare changed files against the plan's file list and no-touch list — flag out-of-scope changes
   - Audit every `deviations.md` entry — justified or not; flag any leftover `AGENT NOTE:` comment in code for removal
3. **Five-axis quality review** (correctness, readability, architecture, security, performance), applied with Roku-specific checks: render-thread safety, observer/timer hygiene, `invalid` guards, `findNode` caching, no secrets/PII in logs
4. Classify findings: Critical / Required / Optional / Nit / FYI
5. Fix all Critical and Required findings, committed as `[TICKET-ID] Address code review — R-N <description>`; re-review fixed hunks
6. Produce a **Review Report**

**Output:** `review-report.md` — AC traceability matrix, scope check, deviation audit, findings with status

**Checkpoint 4 — Human approves the review:**
- Reviewer confirms every AC is met (or runtime-only and carried to the Phase 5 manual test cases)
- Reviewer may request fixes for Optional findings, or defer Required findings with a stated reason
- Critical findings cannot be deferred
- ✅ Agent proceeds to Phase 5 only after explicit approval

---

## Phase 5 — Manual Test Case Generation

**Goal:** Produce a runnable on-device checklist covering the behaviour unit tests cannot prove (and every AC in a repo with no test framework) — focus, rendering, playback, navigation, timing, and multi-screen flows.

**Inputs:** Approved code from Phase 4, `spec.md`, `plan.md`, `review-report.md` (runtime-only ACs, fixed findings), `deviations.md` (if any)

**Agent actions:**
1. Read the changed code to find launch states, config/API levers, observable log lines and UI, teardown/cancel paths, and fallback bounds
2. Map every AC, runtime-only AC, fixed review finding, and plan Manual QA item to at least one test case
3. Write cases grouped by behaviour (happy paths, alternate conditions, config/bounds, display/teardown, cancel/interruption, regression), each with setup, steps, expected results (including "must not" outcomes), and unchecked result boxes
4. Document how to build, reach each state, and force hard-to-reach conditions (QA fixture → `proxy` skill → throwaway edit to revert)
5. Add a priority order and a sign-off checklist

**Output:** `manual-test-cases.md` — the human runs these on a device; the agent never ticks result boxes

**Checkpoint 5 — Human approves the test cases:**
- Reviewer confirms coverage of every AC and review fix, and that setup instructions are executable
- Approval covers the *cases*, not their execution; running them may proceed in parallel with Phase 6
- ✅ Agent proceeds to Phase 6 only after explicit approval

---

## Phase 6 — Testing & Validation

**Goal:** Verify the generated code is correct, passes tests, and builds cleanly.

**Inputs:** Reviewed code from Phase 4, approved plan's test surface, `review-report.md` (runtime-only ACs, fixed findings to regression-test), `manual-test-cases.md` (on-device items — not duplicated in unit tests)

**Agent actions:**
1. **Read the repo profile** (sections 5–6) to pick the mode: *Test + build* when the repo has a test framework, *Build only* when it doesn't. No framework is selected or installed by the pipeline.
2. Where the repo has a framework, write or update unit tests in its conventions (`test.location`, `test.file_pattern`, `test.helper_skill`):
   - Cover the acceptance criteria from `spec.md` that have unit-testable logic
   - Cover edge cases identified in `plan.md` and the fixes from Phase 4
3. Run the repo's linter if one is configured (`lint.command`): zero errors required; warnings reviewed
4. Run the repo's **channel build** (`build.command`, e.g. `make build` in cbs-roku, `build/sideload.sh` in video-roku). It must produce a valid `.zip`; side effects on tracked files are restored per the profile.
5. Capture and summarize results:
   - Test pass/fail counts (if framework is in place)
   - Lint warnings (if any, with justification)
   - Build output confirmation
6. Flag any test that had to be skipped with explicit justification

**Output:** Test files committed, validation summary report (`validation-report.md`)

**Checkpoint 5 — Human approves test results:**
- Reviewer inspects test coverage and validation report
- Reviewer may request additional test cases or fixes
- ✅ Agent proceeds to Phase 7 only after explicit approval

---

## Phase 7 — PR Staging

**Goal:** Package everything into a reviewable, correctly linked GitHub pull request.

**Inputs:** Validated branch, `spec.md`, `plan.md`, `review-report.md`, `manual-test-cases.md`, `validation-report.md`

**Agent actions:**
1. Write the final **PR description** using the skeleton from Phase 2:
   - Title: `[TICKET-ID] <concise summary>`
   - Linked Jira ticket (auto-close syntax if applicable)
   - Summary of changes (what changed and why)
   - List of files changed
   - Test plan (automated results, plus `manual-test-cases.md` for on-device verification)
   - Screenshots / notes for UI changes (if applicable)
   - Documented assumptions or deviations from the original ticket
   - Deferred code-review findings from `review-report.md`
2. **Self-review the diff** — flag any items that warrant extra reviewer attention:
   - Complex logic, workarounds, performance-sensitive code
   - Any deviations recorded in `deviations.md`
3. Apply appropriate **labels** (e.g. `feature`, `bug`, `needs-review`)
4. Set **draft status** (PR opened as draft)
5. Assign **reviewers** (from repo CODEOWNERS or specified in ticket)
6. Post a **comment on the Jira ticket** linking the PR and transitioning ticket status to `In Review`

**Output:** Draft PR on GitHub, Jira ticket updated to `In Review`

**Final human action:**
- Reviewer reads the PR description, inspects the diff one final time
- Reviewer removes draft status when satisfied → PR is live for team review

---

## Checkpoint Summary

| # | After Phase | What the human reviews | Gate |
|---|-------------|------------------------|------|
| 1 | Ticket Ingestion | `spec.md` — requirements, impacted files, open questions | Approve spec |
| 2 | Planning & Design | `plan.md` — file plan, component design, test surface | Approve plan |
| 3 | Code Generation | Full diff on feature branch in VS Code / GitHub | Approve diff |
| 4 | Code Review | `review-report.md` — AC traceability, scope, findings | Approve review |
| 5 | Manual Test Cases | `manual-test-cases.md` — coverage, setup, priority order | Approve test cases |
| 6 | Testing & Validation | `validation-report.md` + test files | Approve test results |
| 7 | PR Staging | Draft PR description, labels, Jira update | Remove draft → live |

---

## Roku-Specific Constraints (All Phases)

- **Render thread safety:** No blocking I/O, no `roUrlTransfer` on the render thread. All async work must run in Task nodes.
- **Memory discipline:** Avoid large in-memory data structures. Use array and associative array fields on nodes sparingly. Profile with Roku's BrightScript debugger if memory-sensitive code is touched.
- **Observer hygiene:** Always use `observeFieldScoped` where available to avoid leaks. Unobserve fields when components are no longer active.
- **Scope discipline:** Use `m.` for component-scoped state. Avoid `m.global` writes except for genuinely global state. Never rely on implicit global scope.
- **SceneGraph field types:** All `<interface>` fields must declare explicit types. No untyped fields.
- **Test framework:** per repo, recorded in `.claude/roku-repo-profile.md` (`test.framework`, `test.phase6_policy`).
- **Channel package integrity:** Every phase that touches code must end with a successful lint + package build, even if full test runs are only performed in Phase 6.

---

## Branch & Commit Conventions

| Item | Convention |
|------|-----------|
| Branch name | `feature/TICKET-ID-short-slug` or `fix/TICKET-ID-short-slug` |
| Commit message | `[TICKET-ID] <Verb> <what>` — imperative, ≤72 chars |
| Agent deviation note | Entry in `{EFFORT-DIR}/deviations.md` (never an inline code comment) |
| PR title | `[TICKET-ID] <Concise summary of change>` |

---

## Skill Architecture (Next Steps)

This SDLC definition will be decomposed into the following skills:

| Skill | Phase(s) | Primary tools |
|-------|----------|---------------|
| `sdlc-01-jira-ticket-ingestion` | Phase 1 | Atlassian MCP (`getJiraIssue`), codebase read |
| `sdlc-02-roku-implementation-planner` | Phase 2 | Codebase read, BrightScript/SceneGraph knowledge |
| `sdlc-03-roku-code-generator` | Phase 3 | Codebase read/write, VS Code terminal |
| `sdlc-04-roku-code-reviewer` | Phase 4 | Codebase read/write, git diff |
| `sdlc-05-roku-manual-tests` | Phase 5 | Codebase read, `manual-test-cases.md` authoring |
| `sdlc-06-roku-test-validator` | Phase 6 | Terminal (repo's build, test runner and linter, per profile) |
| `sdlc-06a-roku-unit-test-writer` | Phase 6 helper (also standalone) | Codebase read/write, repo test runner (brighttest) |
| `sdlc-07-github-pr-stager` | Phase 7 | GitHub CLI (`gh`), Atlassian MCP (`addOrEditJiraIssueComment`) |
| `sdlc-08-checkpoint-gate` | All | Human-in-the-loop approval protocol |

**Test framework decision:** made per repo and recorded in that repo's profile (`test.framework`, `test.phase6_policy`), not in the skills.
