---
id: ADR-4
title: Disposition of the coverage & consistency findings (ADR-3)
status: accepted
date: 2026-07-24
authors:
  - Michel
change_class: C2            # edits a P0 requirement's encoding, adds a model element, records deferrals
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/requirements/FR-L1.json
  - model/requirements/FR-B3.json
  - model/elements/EL-YOUTH.json
  - decisions/ADR-3-coverage-consistency-findings.md
  - generated/traceability/coverage-report.md
approvals: []
rollback_trigger: null
exemption: null
owner: Michel
needed_by: n/a (accepted); deferrals below carry a review trigger
---

# ADR-4 — Disposition of the coverage & consistency findings (ADR-3)

**Status:** ACCEPTED — closes the ADR-3 findings.

## Context

ADR-3 recorded the coverage & consistency review (evidence:
`generated/traceability/coverage-report.md`). This record takes the decisions and
closes it. The single-command gate `tools/gate.py` now enforces the outcome.

## Decisions

**D1 — FR-L1 modality corrected (ADR-3 F1).** `model/requirements/FR-L1.json`
`modality` changed `MAY` → `SHALL`, with a `derivation_note`: the statement opens
"MAY propose" but its binding force is "SHALL NOT have final authority… SHALL be
enforced by deterministic, versioned policy services." Modality tracks the binding
clause, not the leading verb. This is a fidelity correction to existing source text
(§6.12 unchanged), not a requirement change.

**D2 — Statement fidelity house rule (ADR-3 F2).** `FR-B3` restored to carry the
source's `**medical emergency**` / `**psychiatric distress**` emphasis. House rule
adopted: **requirement `statement` fields preserve source markdown verbatim.** The
coverage auditor's R4 check enforces byte-fidelity (normalized whitespace); the gate
blocks on any divergence.

**D3 — Youth safeguarding path added (ADR-3 F3, part).** New element `EL-YOUTH`
(policy_submodule, Z4) realizes the HLD §19.1 deliverable and traces FR-I1–FR-I5,
closing that coverage gap (uncovered requirements 50 → 45). Phase One fidelity is
`stub` (youth rules await legal review, FR-I3). It `enforces: []` for now — **a
youth-safeguarding invariant is not added here; it is proposed as a separate governed
step** (§5), because adding an invariant changes the asserted safety surface and
warrants its own review.

## Enforcement layer

Per §6, `EL-YOUTH` sits at the deterministic-service layer (routing, disclosure
gating, jurisdiction-config-driven rules). Guardian-access gating ultimately rests on
the consent gate (INV-2) and disclosure policy; when the youth path is wired to those
enforcement points, the reciprocal invariant participation should be added under the
separate invariant proposal, not here.

## Deferrals (documented, owned, review-triggered)

These are **not** silent scope cuts and **not** gate exemptions (the gate does not
hard-block on X1 coverage). They are recorded scope decisions, owned by Michel,
**reviewed at Phase One exit (milestone M9)** — the calendar date depends on the
P1Q milestone schedule, which is itself open (see the questions register).

**F3-a — Prohibitions FR-J1–FR-J5, FR-J7, FR-J8 deferred.** Only FR-J6
(involuntary-committal influence) is modelled, via the broker/guard and INV-1. The
remaining seven are LLM-behavioral prohibitions (no diagnosis; no method
instructions; no human-impersonation; no substitute-relationship framing; no
engagement-maximizing patterns; no profiling; no reinforcing harmful self-beliefs).
Per the §6 preference order these sit at the weakest layers (prompt / output
filtering) and belong to a **behavioral-safety layer beyond the Phase One
control-plane scope**. Deferred with this rationale; to be revisited when that layer
is designed. Note: they remain P0 in the requirements and are exercised by the FR-J
adversarial suite (NFR-13) even while unmodelled as elements/invariants.

**F3-b — Remaining uncovered requirements (~38) documented as in-scope-later.**
The rest of the §X1 list — experience-layer requirements (FR-D carer supports, FR-E
cultural-safety items, FR-A3/4/6, FR-C7/8, FR-G1/6, FR-H1/5/7, FR-K4/5) and 12 NFR
targets — are realized by elements/invariants only where the Phase One control plane
reaches them. They are deferred, not disowned; the full list is regenerable in the
coverage report (§X1). Reviewed at M9.

## Verification

`tools/gate.py` passes with all hard checks green (schema, completeness, verbatim,
trace resolution, statement fidelity, question coverage); R3 and R4 cleared. The
coverage report and element registry regenerate cleanly.

## Governance

- Change class **C2**: edits a P0 requirement's encoding, adds a model element, and
  records deferrals; no invariant added, no consent/emergency/triage logic changed.
- Owner: Michel. Approvals: to be attached per §10.1 (Architect + Security for the
  element/topology touch) when the repo's approval flow is live.
- Regenerability: `EL-YOUTH` is regenerable from `tools/build_registry.py` (its spec
  node); no non-regenerable node introduced.

## Related

- Closes: ADR-3 (coverage & consistency findings)
- Follow-on (separate governed step): a youth-safeguarding invariant asserting FR-I2
  (no auto-disclosure of youth content to the contacting adult) / FR-I4 (guardian
  access requires documented legal + consent basis)
- Evidence: `generated/traceability/coverage-report.md`; gate: `tools/gate.py`
- Traces to: FR-L1, FR-B3, FR-I1–FR-I5, FR-J1–FR-J8; HLD §19.1, §7.1 (adversary A4)
