# CBSENTAPPS-[NNNN]: [S/N CTV] [Roku] [Ticket summary]
## https://paramount.atlassian.net/browse/CBSENTAPPS-[NNNN]

<!--
Ticket template for .vscode/efforts/<type>-<NNNN>-<Short_Name>/ticket.md
(e.g. story-1556_fullDrm_filter_supported_events, epic-1241/epic-ticket.md).

Type: story | bug | spike | epic
Keep the sections that apply to the type and delete the rest:
  - All types:   Summary, Description, Acceptance criteria
  - story:       User story, Scope, Environment
  - bug:         Steps to reproduce, Root cause, Proposed fix, History
  - spike:       Questions to answer, Deliverable
  - epic:        Source docs, Open items, Child tickets, Suggested order
Optional for any type: Platform notes, Related, Out of scope, Other information.

File/line references go stale; note the branch + date they were taken from.
-->

## Summary

[One or two sentences: what is wrong or what is needed, and who it affects (Sports build, News build, or both).]

## User story

As a [role], I want [capability] so that [outcome].

## Description

[Background and context. What the app does today, why that is a problem, and why the change is needed now.
Name the relevant files/functions, e.g. `components/services/DataService.brs` → `parseRows()`.]

## Scope

- [Change 1 — concrete and testable]
- [Change 2]
- [Any value or behaviour that must be confirmed before implementing, e.g. "confirm exact current set"]

## Out of scope

- [Behaviour or area that must not change]

## Environment

- [Builds affected: Sports (channel `17112`) / News (channel `27536`)]
- [Backend / config dependencies: Kitchen Sink, Helios QA/Prod, Adobe staging/prod, feature flags]
- [Playback scenarios: user-initiated, autoplay, hero, rows/tiles]

---

## Steps to reproduce

1. [Precondition / account / proxy setup, e.g. Charles rewrite to return 403 / 429 / 500 / timeout]
2. [Navigation]
3. [Action]

**Actual:** [What happens]

**Expected:** [What should happen]

## Root cause

[Why it happens, with file/line references. One short paragraph per contributing cause.]

## Proposed fix

- [Fix 1]
- [Fix 2]
- [Copy/UX changes pending product decision, if any]

## History

- [TICKET-ID] ([commit], PR #[N], [release], [YYYY-MM-DD]) — [what it introduced]

---

## Questions to answer

- [Question the spike must resolve]

## Deliverable

[Written findings / audit doc / follow-up tickets, and where they will live.]

---

## Source docs

- [Doc title](https://paramount.atlassian.net/wiki/...)

## Open items / blockers

- **[Item]** — [owner / blocking ticket, e.g. PRW-NNNN]

## Child tickets

| Step | Work | Roku ticket | Status |
| ---- | ---- | ----------- | ------ |
| 1 | [Work item] | CBSENTAPPS-[NNNN] | [To Do] |

## Suggested order

[TICKET] → [TICKET] and [TICKET] in parallel → [TICKET]

---

## Platform notes: Roku

- [How Roku does this today, e.g. service, endpoint, requestor]
- [Existing code to reuse or retire]
- [Highest-risk behavioural difference]
- [Test approach: Rooibos vs manual/Charles verification]

## Acceptance criteria

- [ ] [Observable, testable outcome]
- [ ] [Existing behaviour that must keep working]
- [ ] [Verification scenario, e.g. "verified with proxied 403/429/500/timeout responses"]
- [ ] Verified on Sports and News builds

## Related

- [TICKET-ID] — [relationship: blocks / blocked by / follow-up / caused by]

## Other information

[Anything else: separate findings not covered by this ticket, attachments, Slack threads.]
