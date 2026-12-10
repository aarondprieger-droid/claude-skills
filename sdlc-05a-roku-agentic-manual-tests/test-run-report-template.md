# Test run report: {TICKET} {title}

**Run ID:** {run-id, e.g. 2026-12-03T21-50}
**Device:** {model, OS version, IP masked to last octet}
**Build:** {env} / {target} / flag state; package name; {clean | probed}
**Test file:** {path}
**Branch / commit:** {branch} @ {short sha}, working tree {clean | has uncommitted changes}
**Run by:** agent (sdlc-05a-roku-agentic-manual-tests)
**Nothing committed.**

## Summary

| Verdict | Count | Cases |
|---------|-------|-------|
| pass | N | TC-… |
| fail | N | TC-… |
| inconclusive | N | TC-… |
| blocked | N | TC-… |
| skipped: needs proxy (B) | N | TC-… |
| skipped: needs human (C) | N | TC-… |
| skipped: manual only (D) | N | TC-… |

## Failures and findings first

For each failure: case, which expectation failed, the evidence lines with
timestamps, the capture file, and a one-line suspected cause (labelled as
suspected). No fixes are made by this skill.

## Per-case results

### TC-N: {title}
- **Class:** A | A+ | C | …   **Build:** {…}   **Probed:** yes | no
- **Verdict:** pass | fail | inconclusive | blocked | skipped (derived: pass only if every expectation passed; the same per-expectation results are ticked in manual-test-cases.md)
- **Checks:**
  | Expectation | Result | Evidence |
  |-------------|--------|----------|
  | No `X` line after launch | pass | 0 matches in 1462 lines, anchor `Y` at 21:50:53 |
  | Name equals earlier name | not verified | needs a QR scan |
- **Human handoffs:** {what the user was asked to do, their answer, and how it was
  confirmed from logs or UI; observations they reported are marked
  **human-reported** with their words. None if the case needed no one.}
- **Capture:** `{path}`
- **Notes:** re-runs, state changes, anything surprising.

## Not verified by the agent

A list of every expectation the agent could not check, with what a human needs
to do (for example "scan the Contact Us QR and compare the name").

## Unexpected observations

Errors or oddities seen in the console that are outside the cases (with
timestamps), clearly separated from case verdicts.

## Cleanup

- Probes used: yes | no. Scan result: `clean` (real tree, package).
- Temp copy removed: yes.
- Files changed by the build (vs the pre-run snapshot): {list}. Restored: {list} | left as is.
- Device left in: {signed in / out, build installed, proxy set}.
- Nothing committed or pushed.
