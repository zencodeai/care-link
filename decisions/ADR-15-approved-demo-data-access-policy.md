---
id: ADR-15
title: Approved scoped demo data-access policy addition
status: accepted
date: 2026-11-02
authors:
  - Codex — implementation agent
change_class: C3
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/policies/PL-DATA-ACCESS.json
  - tools/build_data_access_policy.py
  - tools/tests/test_data_access_policy.py
  - tools/check_data_access_parity.py
approvals:
  - actor: product/repository owner
    date: 2026-11-02
    exact_statement: Approve scoped modeled data-access policy addition
owner: Michel
needed_by: P4 modeled authorization candidate
rollback_trigger: Any access-decision delta, authority expansion, non-demo promotion, live activation or weakened invariant
exemption: null
---

# ADR-15 — bounded data-access model authority

The user explicitly approved **Approve scoped modeled data-access policy addition**
in direct response to the bounded proposal. The reviewed care-link-prod proposal is
`docs/p4-data-policy-proposal.md` at commit
`fa62d1d179ae77a319389987dfe2871fc7a7fa00`, SHA-256
`685ffe6bb4fcaac80563a20e581737c8d56f3d318172ba3c7fc49cf9b0c6239d`.
The reference predicate is `src/care_link/p4/authorization.py`, SHA-256
`867916efbfecc519c09f66947c3481e5a0c862952f6c50869d77977e553d3bc5`.
This records human permission for the scoped model work, not a cryptographic policy
artifact approval, independent governance attestation or deployment authorization.

## Decision and implementation boundary

Add only PL-DATA-ACCESS, deterministic executable bindings and tests. HLD §8.2–§8.6
and the reviewed existing predicate determine the operation and role scope. The
existing policy meta-schema already permits a rule string. That string contains
closed, versioned decision-table data with typed Boolean, equality and membership
operators, not executable code. No schema extension, arbitrary expression evaluation,
source requirement, invariant, existing policy, element, consumes edge, authority
class, regenerability flag or concrete engine binding is changed.

Inputs name derived, trusted evaluation facts, not new public contract fields. Their
provenance notes are mandatory review context. The compiler rejects unknown facts,
operators, values, unconsumed inputs, duplicate keys and malformed/promotion scopes.
The generator and gate execute the exact modeled predicates. An explicit optional
cross-repository campaign compares them with the unchanged typed product predicate.
The data is unsigned; the existing policy engine binding remains unbound.

Ordered rules preserve multi-role precedence: blocked content roles deny first;
auditor cannot gain ordinary content scope through a second role; exposure and
audit paths retain their current JIT checks. Assignment is required for ordinary
worker/supervisor reads; do not invent a different assignment rule for aggregate
exposure/audit or simplify these paths into unconditional permits. Actual grants
remain denied without trusted different-person authorization evidence. No grant,
credential, timing value, retention value, youth/legal basis or assurance proof is
created by this policy.

## Enforcement and traceability

The intended layer is a deterministic EL-PDP service with separately admitted signed
policy data, not a prompt. This change supplies only the model predicate and unsigned
candidate. PERMIT advances to unchanged consent, disclosure and data-plane checks;
it cannot execute or provide a store credential. Current policy/identity/assignment/
proof resolution, exact request/result correlation, revocation checks and acknowledged
canonical audit before results remain separate required implementation bindings.

Trace FR-H2/H3, FR-G5 and FR-I2 through the generated candidate to INV-7/15/16 and
the predicate tests. The policy's enforces_invariants claims only the INV-16 default
disclosure denial at its existing EL-PDP participation point. INV-7 proof acquisition
and linking are not implemented here; INV-15's existing participating element is
EL-CONSOLE. Do not edit those invariants or invent reciprocal evaluator entries just
to make a validator pass. The generated trace records these as partial predicates,
not full invariant/environment evidence. Youth-tag accuracy and discreet-help
availability remain unverified residuals; no youth detection stub is promoted.

## Verification and retained gaps

Tests were observed failing before the compiler existed. Predicate conformance covers
assurance, ownership/assignment, all role unions, denied operations, field/binding
scope, per-individual exposure, contacting-adult youth denial, JIT and malformed
inputs. Existing request/response surface tests remain unchanged. Regeneration,
drift, all model gates and tooling tests must pass before handoff. The optional
cross-repository parity campaign uses synthetic in-memory values only.

An offline generator emits no runtime event or result: audit-before-result and
schema-conformant runtime events are not assessed by these tests. No signed-artifact
admission, current proof/authority binding, actual live edge enforcement, environment
assurance, real users/data, production eligibility or P4 closure is established.
No new signing authority, keys, credentials, network access, Z2/fallback change or
control toggle is authorized. Existing findings and DEMO_MODEL_ONLY remain.
