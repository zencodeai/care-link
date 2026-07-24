---
id: ADR-6
title: Propose a source-level youth non-disclosure invariant (FR-I2); map FR-I4 to INV-2
status: accepted            # ADOPTED by the HLD source owner; INV-16 added to source + derived in model
date: 2026-07-24
authors:
  - Michel
change_class: C3            # adds a safety invariant to the source set (emergency/disclosure surface)
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - docs/source/HLD-P1-v0.1.md   # §14.1 invariant set (read-only; upstream change proposed, not made)
  - model/invariants/
  - model/elements/EL-YOUTH.json
approvals: []
rollback_trigger: null
exemption: null
owner: Michel
needed_by: before youth service is enabled in any jurisdiction, and before FR-I2 is relied upon as enforced
---

# ADR-6 — Propose a source-level youth non-disclosure invariant (FR-I2); map FR-I4 to INV-2

**Status:** ADOPTED (2026-07-24). The HLD source owner (Michel) amended HLD §14.1 to
add **INV-16**; it is now derived in the model (`model/invariants/INV-16.json`),
reciprocal with `EL-YOUTH`, `EL-PDP`, and `EL-STORES`, and gate-checked verbatim
against the source. The "Proposal" section below is retained as the rationale of
record. FR-I4 remains carried by INV-2 (consent-gated disclosure), as applied.

## Context

`EL-YOUTH` (the youth safeguarding path, HLD §19.1) realizes FR-I1–FR-I5 but asserted
no invariant. The HLD §14.1 fixes the invariant set at INV-1…INV-15, and every
invariant node is verbatim-from-source. A model-local INV-16 would be an unsourced
safety property (CLAUDE.md §12 scope creep) and would force edits to the governed
meta-schemas (§2). So the youth property is split by provenance.

## Decision (applied)

**FR-I4 maps to INV-2.** Guardian access to a youth plan, location, or conversation
is a **consent-gated disclosure**, and INV-2 already asserts "no consent-gated action
executes without a matching, unexpired, scoped ledger record." `EL-YOUTH` now
`enforces: [INV-2]` and appears in `INV-2.participating_elements` (reciprocal,
validated). No new invariant, no schema change, fully sourced. This gives the youth
path invariant-level grounding for guardian disclosure today.

## Proposal (requires a source change — not applied)

**FR-I2 is not covered by any existing invariant.** Its property — *the contacting
adult may be the source of danger, so youth-session content is never auto-disclosed
to that adult absent an explicit documented legal + consent basis, and a discreet
private-help path is always available* — is a distinct safety assertion, not an
instance of INV-2 (it constrains the *default*, not just consent-gated actions).

Because the invariant set is source-authoritative, this record **recommends the HLD
add an invariant** (candidate wording, for the source owners to adopt/redraft):

> *No youth-session content is disclosed to the contacting adult without an explicit,
> recorded legal-and-consent basis; the discreet private-help path is reachable on
> every youth-flagged turn.*

Enforcement layer (§6): disclosure/consent gate (deterministic service) + the
data-plane filter, not prompt. Expressibility: likely an access-control /
static-predicate test asserting no disclosure edge from youth content to the
`contacting_adult` principal without the basis record.

If adopted upstream it becomes INV-16 in the HLD, then derives into the model like
INV-1…15 (verbatim, with reciprocal `EL-YOUTH` participation). Until then it stays a
tracked gap, not a silent model invention.

## Governance

- Change class **C3** (adds to the safety invariant set / disclosure surface); source
  owners + Clinical Safety + Privacy, per HLD §10.1.
- The INV-2 mapping is a within-framework strengthening (adds a participant; does not
  change INV-2's predicate or scope), applied and validated.

## Related

- FR-I2, FR-I4; HLD §14.1 (invariant set), §19.1 (youth deliverable), §7.1 (adversary A4)
- ADR-4 (added EL-YOUTH; flagged the youth invariant as a separate governed step)
- `model/elements/EL-YOUTH.json`, `model/invariants/INV-2.json`
