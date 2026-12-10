# Case classification

Decide a class for each `TC-N` from its **Setup**, **Steps** and **Expected**
text. When two classes fit, use the more demanding one. When unsure, ask the user.

## Signals

| Signal in the case text | Points to |
|-------------------------|-----------|
| "restart the channel", "relaunch", "browse for N s", "Settings → …", "press Back" | A |
| Expected is a log line, a count of log lines, an absence of log lines, or timing between lines | A |
| Expected is on-screen text and the screen is in the UI tree (`query/app-ui`) | A |
| Expected is a value stored by the app or a branch taken, with no existing log line | A+ |
| "proxy", "rewrite", "block the host", "hold the response", "delay", "HTTP 429/500", "Map Local", "Charles", "mitmproxy" | B |
| "count POSTs in the proxy", "open the request body" | B |
| "scan the QR", "activate on a phone", "enter the code", "sign in with your account", "approve on" | C |
| "force-quit", "unplug", "second device", "two accounts", "a different network" | C or D |
| "QA account for provider X", "entitled content", "compare with the V1 `/config` export", "write parity-report" | D |
| "visually", "looks like", "overlaps", "colour", "layout" | A only if the UI tree exposes the property, else D (human eyes) |

## Class B and the proxy

Class B cases are run through the `roku-proxy` skill. When reading a B case,
note what the rule must do (status, edited field, delay, drop, how many times)
and what the proxy must count or time, so the run can set the rule up directly.
Test files often name a GraphQL operation (such as `ListProviders`) that the
wire labels differently (such as `field:getMVPDConfiguration`). Treat that as
a mapping to confirm on a baseline run, not a reason to skip the case.

## Rules

- **A case with several expectations takes the most demanding class** of its
  parts, but the agent may report the parts it can verify. Example: a case
  needing a QR scan for the name (C) but also a log check (A) is class C, and
  the report lists the log check as verified and the name as unverified.
- **Preconditions count.** A case whose starting state needs a sign-in is C
  even if the checked behaviour is only a log line.
- **Build dependence.** Note which build the case needs (env, target, feature
  flag on or off) so runs can be batched.
- **Optional cases** (marked optional or N/A-able) start as `skipped (optional)`
  unless the user asks for them.
- **Never reclassify downward to get a result.** If a log line can't prove the
  expectation, the case is not A.

## A+ criteria

A probe is justified only when all of these hold:
1. The expectation matters to the ticket's acceptance criteria.
2. No existing console line or UI element exposes it.
3. A probe can show it without logging data the ticket forbids.
4. The probe is a single line, at one place, in code the ticket changed.

If any fail, classify the case C or D (a human reads it another way) instead.

## Output table (shown to the user at Step 1)

| Case | Title | Class | Build | Reason | Probe needed |
|------|-------|-------|-------|--------|--------------|
| TC-1 | Returning user, no list call | A | V2 | Logs + relaunch | no |
| TC-5 | Name survives restart | A+ | V2 | Stored name not logged | yes |
| TC-11 | Persistent 429 retries | B | V2 | Needs proxy rewrite | n/a |
| TC-2 | Sign in from Settings | C | V2 | Phone activation | no |
| TC-30 | List-to-list id comparison | D | V1+V2 | Needs real exports | n/a |
