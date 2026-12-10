# brighttest + Rooibos reference

What is true of brighttest/Rooibos in the Roku repos, in one place. Grounded
in video-roku's `tests/README.md`, `brighttest.json` and its existing specs
(as of 2026-11-30). **When the repo's README or specs disagree with this file,
the repo wins**, and the discrepancy is worth reporting so this file can be
corrected.

Anything marked *(verify)* is standard Rooibos but not exercised by the specs
read when this was written. Grep the repo's specs, or the compiled output
under `.brighttest/`, before relying on it.

---

## 1. What runs

- **brighttest** compiles the app subset plus specs with BrighterScript and
  runs them on the **brs-node simulator**: headless, no Roku. Spec syntax is
  **Rooibos** (`.spec.bs`).
- `npm test` → `brighttest --junit reports/junit.xml`. Non-zero exit on any
  failure. `npm run test:coverage` adds `--coverage --lcov coverage/lcov.info`.
- `npm run test:device` runs the same suites on a real Roku by sideloading a
  test build **over the dev channel**. Never run it without asking.
- Node 22+ and `npm ci` are prerequisites. Don't install for the human.
- Only what `brighttest.json` `sourceGlobs` lists is compiled. The app's
  `source/main.brs` is **not** compiled (Rooibos generates its own `main`).

### `brighttest.json` keys

| Key | Meaning |
|---|---|
| `rootDir` | Must stay `tests`. `#if` resolves from `<rootDir>/manifest`; a different root silently changes `bs_const` values under `--coverage` |
| `sourceGlobs` | Strings or `{ src, dest }`. `src` is relative to `rootDir`. `dest` is the pkg path. Keep `dest` equal to the app's real path |
| `testsFilePattern` | e.g. `**/*.spec.bs` |
| `stagingDir` | build output (`.brighttest/`). Don't commit it |
| `diagnosticFilters` | Compile diagnostics hidden on purpose. Read the README's "Suppressed diagnostics" table before assuming a spec is clean |

---

## 2. Spec anatomy

```brighterscript
namespace tests
    @SGNode("UtilsTestHost")          ' host component; omit only for code needing no component scope
    @suite("GenericUtils")
    class GenericUtilsTests extends rooibos.BaseTestSuite

        protected override sub beforeEach()   ' runs before every @it
        end sub

        '++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
        @describe("getLeadingZero")
        '++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++

        @it("pads to two digits")
        @params(0, "00")
        @params(9, "09")
        function _(value, expected)
            m.assertEqual(getLeadingZero(value), expected)
        end function
    end class
end namespace
```

- Test functions are anonymous (`function _()`), annotated by `@it`.
- Private helpers on the class: `private function helper() ...`, called as
  `m.helper()`.
- Lifecycle: `beforeEach` / `afterEach` (seen in the repo). Rooibos also has
  `setup` / `tearDown` per suite *(verify)*.
- Other annotations *(verify before use)*: `@ignore`, `@tags`, `@only` (never
  commit), `@async`.
- `@params` takes **at most 6 values per row**. Each row is one case; rows
  share the `@it` name.
- File name: `tests/source/<Subject>.spec.bs`. Class name `<Subject>Tests`.
  `@suite` name is the subject.

### The three silent killers

1. **A line between `@it` and `@params`/`function`**, even a comment, makes
   Rooibos drop the test with no error. Comments go *above* `@it`.
2. **`@only` left in.** Everything else is skipped, the run is "green".
3. **Long `@it` names** break brighttest's PASS/FAIL parser. Keep them short.

Always confirm in the run output that the new cases are listed.

---

## 3. Assertions

Seen in the repo, by frequency: `assertEqual` ≫ `assertFalse` > `assertTrue`
> `assertInvalid` > `assertNotInvalid`.

| Call | Use |
|---|---|
| `m.assertEqual(actual, expected)` | The default. **Type-strict**: `1 <> 1.0`, `"1" <> 1`, `1& <> 1`. Pass the *actual* first, as the repo does |
| `m.assertTrue(x)` / `m.assertFalse(x)` | Booleans only. Don't use for "is truthy" |
| `m.assertInvalid(x)` / `m.assertNotInvalid(x)` | `invalid` checks |
| `m.fail("message")` | Unreachable branch reached *(verify)* |

Standard Rooibos also provides `assertNotEqual`, `assertEmpty`/`assertNotEmpty`,
`assertArrayCount`, `assertArrayContains`, `assertAAHasKey`,
`assertAAContainsSubset`, `assertSubType`, `assertNodeContainsFields`,
`assertLike` *(verify each; grep the repo's specs and Rooibos version first)*.
When unsure, `assertEqual` on a plain value is always valid and clear.

Prefer asserting a whole structure to many field asserts when order and shape
matter, and a few field asserts when most of a large AA is irrelevant.

---

## 4. Scope, hosts and `m`

BrightScript names resolve per **component scope**: a `.brs` that a component
`<script>`-includes is only visible inside that component. A spec compiled in
`source` scope can't see those functions, so Rooibos runs the suite *inside* a
host component with `@SGNode("Host")`.

- **Host XML** (`tests/components/<Name>.xml`, `extends="Node"`): lists the
  `<script uri="pkg:/...">` files, **mirroring the real component's script
  list and order**. That is what makes name resolution match the app. Add a
  header comment naming the component it mirrors.
- Two files defining the same function name can't share a host (they would
  collide in the app too if included together, so the host should mirror
  whichever real component includes only one).
- Inside a suite:
  - `m` is the **suite instance**. Helpers are `m.helper()`.
  - `m.node` is the **host component's `m`**: where util caches live. Reset
    them in `beforeEach` (`m.node.consentCategories = invalid`).
  - `m.global` is the **real global node**. Set fields the code reads. There is
    no built-in `setGlobal`; the repo's specs define a private `setGlobal`
    helper that does `hasField` → `setField` / `addFields`. Copy the neighbour's
    version.
- Calling app functions from the spec: they resolve at run time inside the
  host. Diagnostic **1140** (cannot find function) is filtered for that
  reason, so a typo shows up as a run-time failure, not a build error.
- Calling app `Log(...)` (shadows the built-in) from a spec needs
  `' bs:disable-next-line: 1002`.
- Creating nodes in a spec: `CreateObject("roSGNode", "Node")` for a bare node
  (use `addFields` to give it fields), or a fake component by name.

---

## 5. Test doubles

**Global functions can't be mocked** (brighttest doesn't enable Rooibos global
mocking), so don't plan on `expectCalled`/`stub` against a global function.
Options, best first:

1. **Pass it in.** Code with a parameter for its dependency (`proxyReadKey`'s
   `reg` argument) takes a stub AA with the same methods.
2. **Fake via `m` / `m.global`.** If the code reads `m.global.thing` or
   `m.someService`, set that field to a fake.
3. **Fake component.** For things called with `callFunc` or observed by field:
   a `tests/components/FakeX.xml` (+ `.brs`) exposing the same `<interface>`,
   recording calls (`calls` counter / list field) and returning canned
   `answers`. Example: `FakeCmp`.
4. **Inline stub AA** with `function(...)` members that record onto `m.calls`
   (see `seqClient` in `HeliosSignIn.spec.bs`): returns response *n* on call
   *n*, logs every call.

Fakes hold no real logic. A stopped task fake should behave like a stopped
task (e.g. drop answers after `control = "stop"`), so the test models real
behavior.

---

## 6. Fixtures and determinism

- Fixtures: `tests/fixtures/<area>/<name>.json`, copied to `pkg:/fixtures/`
  via `sourceGlobs`; read with `ReadAsciiFile("pkg:/fixtures/area/name.json")`.
  Prefer real captured payloads (trimmed) over hand-invented ones.
- Time: pass a fixed `nowMs`. Don't call `CreateObject("roDateTime")` in a
  test. If the code reads the clock internally, test the part that takes
  time as an argument, or fake the source.
- Never hit the network, the registry or the filesystem outside `pkg:/`.
- Don't depend on test order or on state left by a previous `@it`.

---

## 7. Known simulator gaps

| Gap | Do |
|---|---|
| Conditional compile with a space (`# if`, `# end if`) rejected | Use `#if`/`#else`/`#end if` in any file a suite compiles; a source file that uses the spaced form can't be compiled into a suite until fixed (raise it, don't edit app code unprompted) |
| Task-node I/O, real timers, animation, remote input not faithful | Test the extracted decision; rest is Manual QA |
| Rendering, layout, focus, `onKeyEvent` | Manual QA |
| IDE: "Cannot find name 'rooibos'" | Editor doesn't load the Rooibos plugin; trust `npm test` |

---

## 8. Reading the output

- Look for the suite name and the case count, not just "0 failed".
- A failure shows test name, expected vs actual, message. `assertEqual` type
  mismatches print identical-looking values (`1` vs `1.0`, `"1"` vs `1`):
  check types first.
- `reports/junit.xml` is the machine-readable result; don't commit it.
- Coverage (`coverage/lcov.info`) shows uncovered lines. Use it to find
  missed branches, not to hit a number.
