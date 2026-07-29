---
id: ADR-9
title: Make unrealized-requirement dispositions explicit and gate-enforced
status: accepted
date: 2026-07-29
authors:
  - Codex — implementation agent
change_class: C2
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - decisions/coverage-dispositions.json
  - decisions/coverage-dispositions.schema.json
  - model/elements/EL-STATIC.json
  - tools/build_registry.py
  - tools/validate_dispositions.py
  - tools/coverage_report.py
  - tools/build_traceability.py
  - tools/gate.py
approvals: []
rollback_trigger: null
owner: Michel
needed_by: M9
exemption: null
---

# ADR-9 — Make unrealized-requirement dispositions explicit and gate-enforced

## Status

Accepted. This mechanizes the deferrals recorded by ADR-4 without changing their
Phase One scope decision.

## Context

The coverage report identified 45 requirements traced by neither an invariant nor an
architectural element. ADR-4 dispositioned these findings at group level: seven FR-J
behavioral prohibitions are beyond the Phase One control-plane boundary, while the
remaining experience, operational, legal, usability, and performance obligations are
deferred to the M9 review.

A grouped prose disposition is not sufficient for automated governance. It cannot
prove that every finding was reviewed, prevent a new uncovered requirement from
appearing silently, or distinguish intentional deferral from a missing trace.

The requirements remain authoritative and active. A disposition explains their current
model state; it does not weaken, delete, or satisfy them.

## Decision

Maintain one schema-validated record for each reviewed coverage finding in
`decisions/coverage-dispositions.json`. Every record names exactly one classification,
source evidence, an accountable owner, a deadline, and a follow-up action.

The allowed classifications are:

- `realized_missing_trace`
- `deferred`
- `out_of_scope_phase_one`
- `process_control`
- `blocked_by_open_question`
- `missing_model_element`
- `source_conflict`

`tools/validate_dispositions.py` blocks the gate when:

- an unrealized requirement has no disposition;
- a requirement has duplicate or malformed records;
- a record references an unknown requirement or question;
- an open-question block has no valid open question that affects the requirement;
- `realized_missing_trace` remains untraced; or
- an unrealized disposition remains attached after a requirement becomes realized.

The review found one missing trace rather than a deferral: NFR-3 is realized by the
independent `EL-STATIC` crisis path and its separate deployment pipeline. That trace is
added to the authoritative element generator. The other 44 requirements remain
unrealized and visible under their evidence-bearing dispositions:

- 22 `deferred`
- 8 `process_control`
- 7 `blocked_by_open_question`
- 7 `out_of_scope_phase_one`

No invariant, policy, triage feature, authority edge, or source document changes.

## Enforcement layer

Disposition integrity is enforced at the deterministic gate layer through JSON Schema,
cross-reference checks, realization-state checks, and generated coverage reporting.
The classifications do not enforce the underlying requirements; deferred and
out-of-scope requirements continue to be reported as unrealized.

## Consequences

### Positive

- Every original coverage finding has an individually reviewable rationale and owner.
- A newly uncovered requirement becomes a hard gate failure.
- Trace corrections cannot be claimed without an actual invariant or element trace.
- Deferred requirements remain visible in coverage and traceability outputs.

### Negative / accepted trade-offs

- The registry duplicates small amounts of requirement context to preserve review
  evidence.
- Dispositions require maintenance when a deferred requirement becomes realized.
- An accepted disposition demonstrates governance completeness, not implementation.

### Neutral

- ADR-4 remains the source of the Phase One deferral decision.
- The requirement meta-schema is unchanged; dispositions are decision evidence rather
  than new requirement fields.

## Alternatives considered and rejected

- **Add disposition fields to every requirement node.** Rejected because this would
  structurally change the governed model meta-schema and mix source-derived requirements
  with architecture-review state.
- **Treat all 45 findings as one M9 deferral.** Rejected because it cannot validate
  individual coverage or represent open-question blocks and genuine missing traces.
- **Add broad element traces to eliminate the coverage list.** Rejected because similar
  responsibilities are not evidence that a requirement is realized.

## Verification

- The disposition schema validates every record.
- Unit tests cover clean validation, duplicates, unknown requirements, unresolved
  questions, missing realization traces, and newly unexplained requirements.
- Coverage check D1 fails unless every unrealized requirement is dispositioned.
- Generated traceability embeds the full disposition object for reviewed requirements.
- The full model gate and generated-artifact drift check must pass.

No new safety claim or invariant is introduced.

## Governance

- **Change class:** C2 — adds executable governance evidence and corrects an
  architectural trace without changing runtime authority or safety-policy outcomes.
- **Approvals required:** Architect review for the trace and governance-tool change.
- **Regenerability impact:** None. `EL-STATIC` remains generated from
  `tools/build_registry.py`; no `regenerable` value changes.

## Related

- Refines: ADR-4
- Evidence: `decisions/coverage-dispositions.json`
- Traces to: the 45 requirement IDs recorded in the disposition registry; NFR-3;
  EL-STATIC
