---
name: sdlc-06a-roku-unit-test-writer
description: >
  Writes headless unit tests for Roku BrightScript/BrighterScript code using
  the brighttest runner (Rooibos syntax on the brs-node simulator), as used in
  video-roku. Runs alongside the Roku SDLC: Phase 6 (sdlc-06-roku-test-validator)
  hands its "write the unit tests" step to this skill, and it also works on its
  own for any branch, file, function, or ticket. It classifies what is
  unit-testable, mirrors the repo's existing specs, registers source files in
  brighttest.json, adds a scope-correct host component and fakes when needed,
  writes the .spec.bs, runs `npm test`, and proves each new test can fail by
  breaking the code once. Use when the user says "write unit tests for X",
  "add brighttest / Rooibos specs", "test this function", "cover the new code
  with tests", "add regression tests for the review fixes", or "this spec isn't
  being picked up / is silently skipped". Only for repos whose profile has a
  brighttest/Rooibos test.framework. In a repo with no test framework (e.g.
  cbs-roku), do nothing and say so. Never writes tests for rendering, layout,
  focus, or key handling, and never runs device tests without asking.
---

# Skill: sdlc-06a-roku-unit-test-writer

Writes brighttest unit tests that can actually fail, in the shape the repo
already uses, and leaves the suite green.

**Pipeline position:** a helper for Phase 6. `sdlc-06-roku-test-validator`
Step 2 calls it; Phase 6 still owns lint, the channel build, the
`validation-report.md` and Checkpoint 6. This skill has **no checkpoint of its
own** and never advances the pipeline. It also runs standalone, outside any
ticket.

**Profile, effort folder, branch rules:** see `sdlc-08-checkpoint-gate` →
"Shared pipeline conventions". Where this skill says "profile → key", the
values come from the repo's `.claude/roku-repo-profile.md`.

**Deep reference:** `references/brighttest-rooibos-reference.md` (annotations,
assertions, scope and host rules, test doubles, runner gotchas) and
`references/spec-template.bs` (skeleton). Read the reference once per session
before writing anything.

---

## Step 0 — Load context and decide whether to run

1. Load the repo profile (`~/.claude/skills/roku-shared/repo-profile.md` →
   "Loading the profile"). Read section 6 (Tests & lint).
2. **Gate on the framework:**

   | `profile → test.framework` | Action |
   |---|---|
   | Rooibos / brighttest | Continue |
   | `none` | Stop. Say "this repo has no test framework; per its profile Phase 6 is build-only and the ACs go to manual QA." Don't scaffold one. |
   | Something else (roca, etc.) | Stop and tell the human this skill is brighttest-specific. Offer to follow `sdlc-06-roku-test-validator/references/test-frameworks.md` instead. |

3. **Find the target.** Pick the first that applies:

   | Situation | Target and requirements source |
   |---|---|
   | Called from Phase 6 | Resolve `{EFFORT-DIR}`; the plan's TEST-N entries, `spec.md` GIVEN/WHEN/THEN, `review-report.md` (fixed findings, runtime-only ACs), and `manual-test-cases.md` (don't duplicate manual cases as unit tests) |
   | User names a ticket | Same as above, if the effort folder exists. If it doesn't, don't create one; fall through to the next row. |
   | User names files or functions | Those, with behavior inferred from the code, its callers and its comments |
   | Nothing named | `git diff <profile → git.pr_base>...HEAD` plus uncommitted changes; ask which parts matter if the diff is large |

   In standalone mode there is no spec to trace. Derive the expected behavior
   from the code and any docs, and **say which behaviors you inferred** so the
   human can correct a wrong reading before it's frozen into a test.

4. Confirm dependencies are installed (`node_modules/.bin/brighttest` exists).
   If not, ask the human to run `npm ci`. Don't install packages yourself.

## Step 1 — Learn the repo's test shape (read before writing)

Never write from memory of Rooibos in general. The repo's setup has local
rules that change what is valid. Read, in this order:

1. `tests/README.md` (or `profile → test.location` equivalent): its rules
   override anything in this skill's reference.
2. `test.helper_skill`, if it names a repo-local skill that exists on this
   branch. Follow it. If it's named but missing, say so and carry on with the
   README and the specs.
3. `brighttest.json`: `rootDir`, `sourceGlobs`, `testsFilePattern`,
   `diagnosticFilters`.
4. The **nearest-neighbour spec**: the existing spec that tests the most
   similar code (same file kind, same host, same dependencies). Plus its host
   XML in `tests/components/`. Mirror its structure, naming, helper methods
   and comment style. Record which spec you mirrored.

## Step 2 — Classify what to test

**API facts:** if classifying or faking a Roku component depends on its behavior, verify it per `~/.claude/skills/roku-shared/roku-docs.md` (roku-docs MCP).

For every function or behavior in the target, assign one class. This is the
most important step: it decides what goes in a spec and what is honestly
left for manual QA.

| Class | Examples | Verdict |
|---|---|---|
| **Pure logic** | parsers, formatters, validators, state machines, URL/query builders, reducers, mapping API JSON to ContentNode fields | ✅ Unit test, no host needed beyond the file's scope |
| **Component-scoped util** | functions in a `.brs` that is `<script>`-included into a component and reads `m`, `m.global`, `m.top` | ✅ Unit test through a **host component** that mirrors the real component's script scope |
| **Logic behind a seam** | HTTP client, registry, `roDeviceInfo`, timers, anything hard-coded to a platform object | ✅ Only if it takes the dependency as an argument or via `m.*`/`m.global`. Fake that. If it doesn't, see "Seams" below. |
| **Observer / callback wiring** | `onFieldChange` handlers that decide something | ✅ Extract or call the *decision* directly; assert on the result or on fields of a fake node |
| **Task node I/O, real timers, animation** | `Task.execute`, `Timer` firing, `Animation`, `roUrlTransfer` | ❌ Not faithful headless. Test the extracted decision logic; the rest is Manual QA |
| **Rendering, layout, focus, key handling, video playback** | `Poster`/`Label` placement, `onKeyEvent`, focus maps, `Video` states | ❌ Manual QA. Never write a unit test for these |

**Seams.** If valuable logic is untestable only because it creates its
dependency inline, prefer in this order:
1. Test the pure part that is already separable.
2. Propose a **small, behavior-preserving extraction** (move the decision into
   a function that takes inputs) and ask before touching source. Under the SDLC
   this is a Phase 3 deviation (`deviations.md`), not a silent edit.
3. Otherwise mark it Manual QA with the reason. Never write a vacuous test to
   keep a coverage table green.

Output a short **test plan** before writing code:

```
Mirroring: tests/source/<NearestSpec>.spec.bs  (host: <Host>)
New spec:  tests/source/<Subject>.spec.bs
Registration needed: <files to add to sourceGlobs | none>
Host: <existing X | new host mirroring components/<path>.xml>

Subject            Behavior (AC)                          Class        Cases
<fn>               <what it must do> (AC-2)               Pure logic   happy, empty, invalid, boundary
<fn>               <…>                                    Seam→fake    …
<fn>               <…>                                    ❌ Manual QA  <reason>
```

In the SDLC, proceed without waiting unless the plan contradicts `plan.md`'s
test surface (then tell the human what differs and why). Standalone, show the
plan and continue unless the human objects. Ask only if a Seams extraction
is needed or a behavior is ambiguous.

## Step 3 — Registration and host

Only compiled files exist in the test build. Before writing the spec:

1. **Register each source file under test** in `brighttest.json` `sourceGlobs`
   in the repo's form, e.g.
   `{ "src": "../components/utils/X.brs", "dest": "components/utils/X.brs" }`.
   Keep the `dest` equal to the app's pkg path so `<script uri="pkg:/…">`
   matches. Register its dependencies too (a util that calls `Log` needs
   `LogHelper.brs`).
2. **Pick or create a host.** Component-scoped `.brs` files only resolve their
   names inside a component, so the spec is bound to one with
   `@SGNode("HostName")`.
   - **Reuse** a host whose script list already contains your file and whose
     other scripts the file needs.
   - **Create** a host in `tests/components/` only when none fits. Its
     `<script>` list **mirrors the real component** that includes the file, in
     the same order, so names resolve in the same scope the app uses. State
     which real component it mirrors in a header comment.
   - **Never** put two files that define the same function name into one host
     (the README's `Store.brs` vs `GenericUtils.brs` `isNullOrEmpty` clash).
     Make a second host.
3. **Fakes.** Fake nodes and services live in `tests/components/` (an `.xml`
   with the interface the code calls, plus a `.brs`). Plain stubs for objects
   passed as arguments can live in the spec as `private function` helpers.
   Fakes record calls and return canned answers; they contain no real logic.
4. **Fixtures** (JSON responses etc.) go in `tests/fixtures/`, loaded with
   `ReadAsciiFile("pkg:/fixtures/...")`. Make sure `fixtures/**/*` is in
   `sourceGlobs`.

## Step 4 — Write the spec

Start from `references/spec-template.bs`, then follow the rules below. Rules
that the **repo's README adds or contradicts always win**.

**Structure**
- One spec per subject file, `tests/source/<Subject>.spec.bs` (match
  `test.file_pattern`), `namespace tests`, one `@suite` class extending
  `rooibos.BaseTestSuite`.
- One `@describe` per function (or per behavior group), a divider comment in
  the style of the neighbour spec, and `@it` blocks beneath it.
- Test names state the behavior: `"returns empty for invalid"`, not
  `"test1"` or `"works"`. Keep `@it` names **short**: long names break
  brighttest's PASS/FAIL parser.
- Use `@params` for tables of inputs (≤6 values per row). Prefer a table over
  copy-pasted `@it`s, but keep each row readable.

**Silent-failure traps (these drop or fake tests with no error)**
- **No lines between `@it` and its `@params`/`function`,** not even a comment.
  Put comments above `@it`. Rooibos drops the test silently otherwise.
- **Never commit `@only`.** Grep for it before you finish.
- `assertEqual` is **type-strict**: `1 <> 1.0`, `"1" <> 1`. SceneGraph numeric
  fields come back as floats. Cast, or compare to the right literal.
- A test with no assertion passes. Every `@it` must assert something that can
  fail.
- Don't assert inside a `for each` over a collection that could be empty
  without first asserting its count.

**Content rules**
- **Cover, in this order:** one test per AC/behavior with unit-testable logic;
  regression tests for bugs fixed in review; edge cases (empty, `invalid`,
  wrong type, boundary, error responses); guard clauses (`if x = invalid
  then return`) each handling bad input without a crash.
- **Deterministic.** No wall clock, no random, no network, no real registry.
  Pass a fixed `nowMs`/seed, or fake the source. A test that depends on today's
  date will rot.
- **Isolated.** Reset anything the code caches or mutates in `beforeEach`
  (`m.global` fields, caches on the host's `m`, e.g. `m.node.cache =
  invalid`). Tests must pass in any order and alone.
- **One reason to fail** per `@it`; several asserts on one result are fine.
- Assert **observable outcomes** (return values, fields, calls recorded by a
  fake), not that a private helper was called.
- **Don't mock what you can pass.** Global functions can't be mocked here
  (brighttest doesn't enable Rooibos global mocking). Inject the dependency or
  fake `m.global` and nodes.
- Don't test the framework or restate the implementation. A test that
  recomputes the answer with the same formula as the code proves nothing:
  hard-code the expected value.
- No `print` debugging left behind. No dead code. No comment that restates the
  line below it; a comment is for *why* (a platform quirk, an AC reference).
- Reference the ticket/AC in a single header comment (as the neighbour spec
  does), not on every test.

**Simulator gaps** (from the repo README; re-check it for the current list):
write conditional compile as `#if`/`#end if` with no space; keep Task-node I/O,
timers and key input out of unit tests.

## Step 5 — Run, then prove the tests can fail

1. Run `profile → test.command` (video-roku: `npm test`). Read the output
   rather than the exit code alone, and confirm:
   - the **new suite appears**, with the number of `@it`/`@params` cases you
     expect. A missing suite or missing cases means a silent drop (annotation
     spacing, file not matching the pattern, or a compile error being
     filtered);
   - zero failures, and no new diagnostics beyond those in `diagnosticFilters`
     that the README documents.
2. **Break-it check (mandatory for every new test group).** A test you have
   never seen fail is a guess. For each described behavior:
   1. Make a small, deliberate break in the source under test (flip a
      comparison, drop a guard, return the wrong constant).
   2. Run the suite and confirm the **right** test fails, with a message that
      points at the cause.
   3. Revert the break exactly, then re-run to confirm green.

   Do this with the working tree's real edits in mind: **before** the first
   break, note `git status --porcelain` and `git diff --stat`; after the last
   revert, confirm the source files are byte-for-byte what they were (the diff
   must be identical, with no leftover breaks). Never commit a broken state or
   leave one behind if a run is interrupted. If you can't revert cleanly,
   stop and tell the human.
   One break can cover several tests; you don't need one break per `@it`, but
   each `@describe` should be shown failing at least once.
3. **If a test fails for a real reason,** decide whether the *test* or the
   *source* is wrong and fix only that one. A source fix is a finding. Under
   the SDLC, record it as in Phase 6 ("Validation reveals a bug"). Don't bend
   a test to match a bug. If the cause is a simulator limitation, move the
   case to Manual QA and say why.
4. Optionally run the coverage command noted beside `profile → test.command`
   (video-roku: `npm run test:coverage`) to see which new lines are
   uncovered. Use it to find missed branches, not to chase a percentage.

**Never** run `npm run test:device` (or any command that sideloads over the
dev channel on a real Roku) without asking first. It replaces the installed
dev channel.

## Step 6 — Hand back

Files to commit (only when called from Phase 6 or when the human asks):
each new/changed spec, host, fake and fixture, plus `brighttest.json` if
changed. Never commit `.brighttest/`, `reports/`, `coverage/`, or any file the
build regenerated. Commit style follows `profile → git.commit_style`, e.g.
`test(<TICKET-ID>): add unit tests for <subject>`.

Return this summary (Phase 6 pastes it into `validation-report.md`):

```
## Unit tests written

Mirrored: tests/source/<Neighbour>.spec.bs
Files:    <spec(s)>, <host/fakes/fixtures>   Registration: <brighttest.json change | none>
Result:   <N> suites, <M> cases, 0 failed   (npm test)

Coverage of the target:
  <fn / AC-1>   → <Describe> (<k> cases)  ✅
  <fn / AC-2>   → ⬜ Manual QA — <reason>
Break-it check:  <describe → what I broke → test that caught it>  (all reverted; tree clean of breaks)
Inferred behavior to confirm (standalone only): <list | none>
Seams / source changes proposed: <list | none>
```

---

## Error handling

| Situation | Action |
|---|---|
| New spec doesn't show up in the output | Check, in order: no line between `@it` and `@params`/`function`; file ends `.spec.bs` and sits under `rootDir`; `@suite` and `@SGNode` host names are right; source file registered in `sourceGlobs`. Then look for compile errors hidden by `diagnosticFilters`. |
| `cannot find function` at run time | The host's scripts don't include the file, or it isn't registered. Fix the host or `sourceGlobs`, not the spec. (Code `1140` is filtered at build time on purpose, so this only appears at run time.) |
| Two functions with the same name in one host | Split into two hosts; never rename app code for a test. |
| "Cannot find name 'rooibos'" in the IDE | Editor-only noise. Trust `npm test`. |
| brs-node can't run something (platform object, `# if` with a space) | Fake it, extract the decision, or mark Manual QA with the reason. Don't work around the simulator in app code. |
| A test is flaky | Find the nondeterminism (clock, ordering, shared `m` state) and remove it. Never retry until green. |
| Repo's README contradicts this skill | The README wins. Suggest updating this skill's reference. |
| Nothing in the target is unit-testable | Say so and list what goes to Manual QA. Writing zero tests is a valid outcome. |

## Reference files

- `references/brighttest-rooibos-reference.md`: syntax, assertions, hosts, doubles, runner gotchas (read once at the start of Step 1)
- `references/spec-template.bs`: spec skeleton (copy in Step 4)
- `~/.claude/skills/sdlc-06-roku-test-validator/references/test-frameworks.md`: per-repo framework facts
- `~/.claude/skills/roku-shared/repo-profile.md`: loading the profile, nearest-neighbour rule
