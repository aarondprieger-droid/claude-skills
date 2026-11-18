# Roku test frameworks — how Phase 6 uses each

Phase 6 doesn't pick a framework. It uses the one named in `profile →
test.framework`. This file collects what's known per framework, so the phase
knows where to look. For syntax and patterns, prefer the repo's own material
(its `test.helper_skill` and existing spec files) over anything here. The
repo's version is what actually runs.

---

## Rooibos (run by brighttest) — used by video-roku

| Item | video-roku |
|------|-----------|
| Run | `npm test` (`brighttest --junit reports/junit.xml`); coverage `npm run test:coverage` |
| Config | `brighttest.json` (`rootDir: tests`, `testsFilePattern: **/*.spec.bs`) |
| Specs | `tests/source/<Subject>.spec.bs` (BrighterScript `.bs`) |
| Hosts / fakes | `tests/components/` (e.g. `UtilsTestHost.xml`, `FakeCmp.*`) |
| Fixtures | `tests/fixtures/` |
| Registration | Each app source file a spec needs must be listed in `sourceGlobs` in `brighttest.json` (e.g. `{ "src": "../components/utils/HeliosUtils.brs", "dest": "components/utils/HeliosUtils.brs" }`) |
| How to write tests | The repo skill `.claude/skills/writing-rooibos-tests/`; failures: `debugging-failing-tests` |

Model new specs on an existing one that tests similar code (e.g.
`tests/source/HeliosSignIn.spec.bs` for service and transport logic).

## No framework — cbs-roku (as of 2026-11-13)

`test.framework: none`. Phase 6 runs in **build-only** mode: `make build`,
with no unit tests and no test scaffolding. ACs are verified by the Phase 5
manual cases. `.brighttest/studio/` and the `feat/headless-testing` branch are
exploratory. Don't treat them as a test setup.

## A framework not listed here

If a repo's profile names a framework this file doesn't cover:
1. Look for a repo-local skill or README about it (`.claude/skills/`,
   `tests/README.md`).
2. Read 2–3 existing test files and the runner config. Write new tests in the
   same shape.
3. Run the repo's own test command. Don't swap in a different runner.
4. Afterwards, offer to add a section here describing it.
