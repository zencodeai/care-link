---
id: ADR-12
title: P4 versioned interfaces and unbound local integration preparation
status: accepted
date: 2026-11-01
authors:
  - Codex — implementation agent
change_class: C2
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/contracts/session_request.v1.json
  - model/contracts/session_response.v1.json
  - model/contracts/access_request.v1.json
  - model/contracts/access_response.v1.json
  - model/contracts/assertion_request.v1.json
  - model/contracts/assertion_response.v1.json
  - model/contracts/rights_request.v1.json
  - model/contracts/rights_response.v1.json
  - model/bindings/BND-P4-LOCAL.json
  - tools/build_p4_contracts.py
  - tools/tests/test_p4_contracts.py
approvals:
  - actor: product owner
    date: 2026-11-01
    exact_statement: Authorize model-side work and profile preparation
owner: Michel
needed_by: P4 integration review
rollback_trigger: Any changed invariant, policy outcome, authority edge, Z2 grant or unsupported activation claim
exemption: null
---

# ADR-12 — P4 contracts and local binding preparation

## Authority and scope

The user authorized model-side work and profile preparation in response to:

> To finish P4 beyond the approved component scope, may I work in the authoritative
> care-link repo on the new P4 contracts/bindings (preserving ADR-5, all invariants
> and Z2 restrictions), then prepare one exact local integration profile for review?
> D1–D4 explicitly excluded those model changes and live activation; unselected
> lifetime/retention values will not become defaults.

Exact answer: **Authorize model-side work and profile preparation**.

This accepts preparation, not deployment, generated grants, model-question closure,
production use, clinical validity or P4 acceptance. The originating product baseline
is `ccae20c0a5898a4c8514b99f21d3aa73b0c6d68a`; authoritative base is
`e86ac2ece8d6270acb06effc1ec0607fdb7ac80f`.

## Decision

Add eight new v1 contracts: session, access, assertion and rights request/response
pairs. Keep consent_record.v1 and audit_event.v1 byte-identical. Names are normative;
types remain indicative under the existing contract meta-schema. No meta-schema,
data-class, invariant, policy, element authority or consumes change is included.
No node is relabelled regenerable or non-regenerable.

Session proof and access assignment references are trusted-server lookup references,
not client assertions of authority. Token material never belongs in logs or plaintext
storage. The AL matrix is the existing HLD §8.4 rule, not a new policy outcome.
Audit references do not themselves prove writer acknowledgement. Consent, disclosure,
field/population filters and current signed disposition remain independent gates.

Assertion envelopes preserve the existing data-class names and consent provenance;
they do not add triage features or manufacture verified facts. Conflicting sources
remain attributed. Rights jobs do not imply completed erasure; audit retention,
holds, backup obligations and governance profiles are not bypassed.

BND-P4-LOCAL remains **unbound** with null target. Technology candidates live only
in bindings. The generator emits contract field surfaces and prerequisite inventory,
not policies or deployment manifests. Its schemas enforce top-level field names,
required presence, primitive shapes and declared enums **only**. Nested objects,
operation-dependent constraints, temporal/identity/correlation semantics, audit
ordering and actual transport are explicitly unverified. The schema fixtures are
model-structure tests, not component or environment evidence. No claim is promoted
in either evidence registry; release ceiling stays DEMO_MODEL_ONLY.

ADR-5 passive nodes remain unclassed. A producer/consumer declaration is a contract
relationship, not an authority consumes edge or network allow-list. Responses on an
existing authenticated request are not new outbound authority. No speculative
EL-BROKER→EL-CONT edge is added. A selected composition that needs that call must
declare the actual legal edge before generation and activation. Passive transport,
repository access and their disposition dependencies require explicit reviewed
binding input and a generator extension; they are not yet generated here.

## Traceability and open findings

| Interface | Nodes | Source | Invariants read by later conformance |
|---|---|---|---|
| session | EL-EDGE-SGW, EL-CONT | HLD §6.1/§8.1/§8.4; FR-A1/A8/L7 | INV-7/8/9/14 |
| access | EL-BROKER, EL-PDP | HLD §8.1–§8.6 | INV-2/7/13/15/16 |
| assertion | EL-BROKER, EL-PLAN | HLD §6.4; FRS §8.1/§8.2, FR-D4, R-13 | INV-2/3/7/16 |
| rights | EL-EDGE-BFF, EL-STORES | FR-H5/L7; HLD §8.4/§11.2/§11.4 | INV-2/7/16 |

Owners: Michel (model/architecture and implementation binding), Security/Privacy
roles (operational profile and access review), community governance partner (actual
classification). Needed by: before P4 live integration or any whole-task completion.

AQ-15/AQ-24 assurance profile, AQ-10/AQ-27/AQ-37 retention, AQ-51 deletion SLA and
AQ-28/AQ-40 governance remain open. Historical source aliases AQ-7/AQ-3/AQ-11 are
not canonical model question IDs. No question record is rewritten. Product D1–D4
approval covers the already-scoped synthetic component choices, not these source
question closures. One exact local-demo proposal is to be reviewed separately.

The HLD Canadian-cloud realization is not silently reconciled with the user's
approved local deployment: this remains a synthetic local-demo binding exception,
not a universal region requirement or assurance of regional compliance. The model
source remains read-only and any conflict remains attributed.

## Verification and non-claims

Tests were added and observed failing before the generator existed. The model gate
runs request/response field-surface mutations, literal demo/stub/synthetic checks,
consumer inventory, no invented passive class/edge, and deterministic rendering.
Regeneration and exact drift cover the new outputs. Existing invariant predicate
tests still run unchanged. These tests do not establish the runtime definition of
done: all nested/semantic adapters, audit ordering, encrypted/durable storage,
different-person live JIT, field filters, backup erasure and enforcement probes
still require version-bound implementation/environment evidence. No safety test
is weakened or skipped, and no P4 task or phase is marked complete by this record.
