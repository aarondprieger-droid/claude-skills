# spike-report.md Template

Canonical layout for the report produced by the `spike` skill. Fill every
`{brace}`; omit a section only if it genuinely has no content (say "None
found" for Blockers/Gaps rather than deleting them — an empty blocker list is
a finding).

---

```markdown
# Spike: {ticket summary}
## [{KEY}](https://paramount.atlassian.net/browse/{KEY})
**Parent:** [{EPIC-KEY}](https://paramount.atlassian.net/browse/{EPIC-KEY}) — {epic summary}
**Date:** {YYYY-MM-DD} · **Branch evaluated:** `{branch}` @ `{short sha}`

## TL;DR
- **Verdict:** Feasible | Feasible with blockers | Not feasible as specified
- **Estimate:** {N} tickets, {X} points ({low}–{high} if blockers unresolved)
- **Blockers:** {count} — {one-liners}
- **Confidence:** High | Medium | Low — {reason}

## 1. Requirement understanding
**Goal:** {1-2 sentences}

**Questions this spike answers**
| # | Question | Answer |
|---|----------|--------|
| Q1 | {question} | {answer, or "Blocked — see B-1"} |

**Functional requirements**
1. FR-1 {requirement}

**Out of scope:** {list}

**Assumptions** (defaults used where the ticket is ambiguous)
| # | Assumption | Impact if wrong |
|---|-----------|-----------------|
| A1 | {assumption} | {+N pts / changes T-x} |

## 2. Current codebase evaluation
| Capability needed | Status | Where | Notes |
|-------------------|--------|-------|-------|
| {capability} | Reusable / Extend / Missing / Conflicting | `path:line` | {notes} |

**Data / API sources**
| Data | Source (endpoint / operation) | Fetched by | Confirmed? |
|------|-------------------------------|-----------|-----------|
| {field} | {endpoint} | `{task path, per profile → layout.roles}` | Yes (code / doc / proxy capture) / Unverified |

**Second-order impact:** {components/screens that reuse the changed code, analytics/consent touchpoints}

**Testability:** {automated coverage available? manual-only? test seams missing?}

## 3. Blockers
| # | Blocker | Owner | Needed to unblock | Blocks |
|---|---------|-------|-------------------|--------|
| B-1 | {description} | {team / role} | {decision, API change, access …} | T-x, T-y |

## 4. Gaps
| # | Gap | Evidence | Addressed by |
|---|-----|----------|--------------|
| G-1 | {what's missing or weak} | `path:line` | T-x / Deferred — {reason} |

## 5. Risks
| # | Risk | Likelihood | Mitigation |
|---|------|-----------|------------|
| R-1 | {risk} | Low / Med / High | {mitigation} |

## 6. Ticket breakdown
**Total: {X} points across {N} tickets.** Suggested order: T-1 → T-2 → (T-3 ∥ T-4) → …

| Ticket | Title | Pts | Depends on |
|--------|-------|-----|-----------|
| T-1 | {title} | {1-3} | none |

### T-1: {jira.title_prefix} {title} — {pts} pts
**Depends on:** {T-x, B-y, or none}
**Summary:** {what and why}
**Scope:**
- {change} (`path`)
**Acceptance criteria:**
- GIVEN {precondition} WHEN {action} THEN {outcome}
**Sizing rationale:** {pattern reuse, files touched, risk, test effort}
**Notes / risks:** {optional}

## 7. Requirement traceability
| Requirement | Ticket(s) |
|-------------|-----------|
| FR-1 | T-1, T-3 |

## 8. Follow-ups
- {follow-up spikes, product questions, cross-team asks not already listed as blockers}

## Appendix: evidence
- {proxy captures, sample responses, doc links, commands run}
```
