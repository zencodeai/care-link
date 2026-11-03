---
id: ADR-12
title: Harden model predicates and validation after the whole-model review
status: accepted
date: 2026-11-03
authors:
  - Codex — implementation agent
change_class: C3
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/invariants/INV-2.json
  - model/invariants/INV-16.json
  - model/policies/PL-CONSENT.json
  - model/policies/PL-DISCLOSURE.json
  - model/policies/PL-TRIAGE.json
  - model/contracts/triage_features.v1.json
  - model/data/DC-TRIAGE-FEATURES.json
  - model/elements
  - tools
approvals: []
rollback_trigger: Any previously denied action becomes permitted, any stub promotes above demo, any machine emergency capability appears, or regeneration ceases to be deterministic.
owner: Solution Architect
needed_by: Before implementation consumes the core model
exemption: null
---

# ADR-12 — Harden model predicates and validation

## Status and authority

Accepted for repository implementation following the user's instruction to proceed
with the whole-model review findings. This records that implementation direction,
not clinical, legal, privacy, equity, security, or release approval. No signed
attestation is supplied; `approvals` remains empty, every policy remains `stub`,
implementation/environment evidence remains `not_assessed`, and no open question
is closed by this record. Production overlays and deployment bindings remain in
the consuming `care-link-prod` repository.

## Context

FRS §6.8 FR-H2 and §6.12 FR-L3 require scoped, revocable consent. HLD §8.5
requires append-only revocation. The previous existential predicate could accept
the original grant after a revocation was appended.

FRS §6.9 FR-I4 and HLD §14.1 INV-16 require a recorded legal **and** consent
basis. The former predicate accepted either basis alone. FRS §6.5 FR-E7 and
HLD §6.3 require prohibited triage features to be absent, yet the former
`situation_factors` object had no closed shape. HLD §11.1 requires synthetic
person data, which the data validator did not enforce.

The authority validator treated most illegal edges as warnings. INV-6 fixtures
trusted schema/hash-validity booleans instead of checking event data; INV-7
fixtures omitted the authorizing act's session binding. Promotion fixtures
accepted missing or unknown artifact classifications. Trace resolution accepted
nonexistent risks and hazards by identifier prefix. Evidence could be relabelled
across subjects/categories, and global results were copied onto every invariant.

## Decision

1. For INV-2, an appended revocation invalidates **all** grants sharing that
   `consent_id`, irrespective of ledger order. A new grant requires a new id.
   This is a conservative snapshot rule: no revocation propagation deadline is
   invented, and source SAD AQ-3 / model AQ-20 stays open for in-flight behavior.
   Match `session_ref` explicitly in PL-CONSENT as INV-2 already requires.
2. For INV-16, require both recorded, currently valid, disclosure-scoped legal
   and consent bases. Either basis alone denies. Add executable cases for the
   disclosure core; retain the existing partially-expressible classification,
   youth tagging residual, discreet-help availability obligation, and legal stub.
3. Close the existing `situation_factors` placeholder to the empty object. Add
   `triage_features.v1` with the existing two field names and no approved clinical
   feature fields. No usable feature set is invented. Authoring a feature set
   remains a Clinical/Equity C3 change under AGENTS.md §5. No older contract is
   edited, and no new assessment capability is claimed.
4. Block every illegal authority edge. Restrict intentionally unclassed nodes to
   ADR-5's eight reviewed passive nodes; deletion of an authority role does not
   grant a passive exemption. Passive dependencies remain a separate schema
   proposal in ADR-13, rather than invented authority edges.
5. Declare existing broker-to-consent, rationale, and continuation routes. Bind
   contract participants to exact contract ids through the existing `interfaces`
   field, with reciprocal validation. Do not add a Z2 capability or route.
6. Validate synthetic-only person data, declared prohibited attributes, closed
   triage shapes, actual source declarations, and retention-question references.
7. Generate reference payload schemas from existing contracts' indicative type
   strings. Untyped nested values remain visibly untyped; schemas are fixture
   tools, not evidence of implementation conformance. Normative complete schemas,
   minor versions, and data/wire mappings remain structural proposals in ADR-13.
8. For INV-6 fixtures, validate event data against the generated audit shape,
   recompute the digest, compare the chain anchor and sequence, and check durable
   commit ordering. Correlate the returned `audit_event_id` with the canonical
   event id instead of inventing an `action_ref` wire field. Fixture hashing uses
   UTF-8, sorted keys, compact separators, no non-finite numbers, and excludes
   `hash` and storage-only `committed_at`; this reference convention is not a
   claim that a deployed audit writer exists. A deployed canonicalization contract
   and checkpoint proof remain downstream conformance obligations.
9. Check the AL3 act belongs to a session in the proposed link. Reject empty,
   missing, or unknown promotion classifications; keep the stub/demo restriction.
10. Pin each evaluator mapping to a digest of the formal predicate so a model
    change requires explicit review of its evaluator and regression cases.
11. Accept passing evidence only in registry version 1.1.0, with artifact digest,
    model digest, category, subject, version, producer, invariant ids, verification
    methods, and individual test outcomes bound to machine-readable results.
    Reject out-of-tree artifacts, stale results, relabelling, and failed cases
    hidden by passing summaries. Retain empty version-1 registries as
    `not_assessed`. Invariant status requires explicit obligation and participant
    coverage, rather than inheriting the global registry status. Digests establish
    binding and integrity, not authenticity or a human approval.

## Enforcement layer

Deterministic repository validation and generated predicate fixtures. Infrastructure,
runtime audit ordering, network confinement, replay, availability, and adversarial
residuals continue to require separately version-bound downstream evidence. No
control depends on prompt adherence.

## Verification

Independent negative regression tests cover appended revocation in both orders,
unrelated/missing AL3 session binding, fabricated audit-validity flags, artifact
classification omissions, legal-only youth disclosure, illegal/declassified
authority nodes, real-person data, prohibited triage attributes, unknown source
references and interfaces, and evidence tampering/relabeling/staleness. Generated
tests additionally cover nested prohibited triage fields and each missing youth
basis. The normal regeneration, drift gate, and tooling suites remain required.

## Open findings

ADR-13 records structural proposals and source conflicts that this change does not
silently resolve: regenerability metadata, complete normative payload schemas,
minor versions, field mappings, artifact manifests, passive dependencies, youth
entry routing, inference egress, safe-mode operation contracts, and unscheduled
parameter ownership. Real runtime conformance, audit checkpoint authentication,
and freshness/availability/kill/replay evidence remain unassessed.

## Governance

C3 because consent, youth disclosure, and triage-input exclusion are safety surfaces.
Required review roles follow HLD §10.1: Privacy; Legal; Clinical Safety; Equity;
Security; Architecture; Operations where applicable. User implementation direction
does not replace their artifact-bound attestations. No regenerability flag is
introduced or changed, no threshold is defaulted, and no exception is granted.
