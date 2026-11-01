---
id: ADR-13
title: Approved additive demo passive-profile schema and candidate generators
status: accepted
date: 2026-11-01
authors:
  - Codex — implementation agent
change_class: C2
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/meta/binding.schema.json
  - tools/passive_profiles.py
  - tools/passive_profile_render.py
  - tools/build_passive_profiles.py
  - tools/tests/test_passive_profiles.py
  - tools/validate_bindings.py
  - tools/regenerate.py
  - tools/check_generated.py
  - tools/gate.py
approvals:
  - actor: product/repository owner
    date: 2026-11-01
    exact_statement: Approve the scoped schema extension
owner: Michel
needed_by: P4 candidate transport generation
rollback_trigger: Any invariant or policy change, inferred authority edge, Z2/fallback grant, or live activation claim
exemption: null
---

# ADR-13 — approved passive-profile schema extension

## Authority

The user explicitly approved the proposal in product commit
`ead32c43811a9f7e1164cedaff7a9e08ab31d73d`,
`docs/p4-passive-binding-schema-proposal.md`, SHA-256
`5c9a92928e7cc8baf901e6f4c3ccd39a3c90a556f82e3923afd37045467d5b5f`.
The question identified the structural rule in AGENTS.md §2 and expressly excluded
live activation. Exact answer: **Approve the scoped schema extension**.

This is the required disposition for this additive meta-schema change, not a
blanket exception to the working agreement. ADR-12 and all earlier immutable
decisions/evidence remain unchanged. No AQ, policy, invariant, source document,
authority class, element, consumes edge, data class or regenerability flag changes.

## Decision and implemented consumers

Add optional `deployment_profiles` to the existing binding schema. Existing nine
bindings remain valid and byte-identical; none selects a concrete profile here.
Each profile is closed, literal demo/stub/synthetic, and supplies a stable ID,
content-addressed approval reference, owned endpoints and exact directed paths.
The approval reference is validated metadata, **not proof of approval or a grant**;
the generator neither fetches it nor changes an external system.

`passive_profiles.py` consumes every field, validates owners against `binds` and
the model, checks identity/listener/scope consistency and graph legality, including
authority reachability through passive transit services. A passive hop cannot
launder a missing consumes edge. ADR-5 passive owners remain unclassed. Database,
key-service and audit-sink binding kinds are not new authority classes.

Reject unknown/duplicate/ambiguous or unused endpoints, duplicate paths, missing
listeners, mismatched ports, arbitrary addresses, wildcard identities, mixed trust
domains, Z2/proposer/fallback owners, observer-originating paths and undeclared or
illegal authority edges. Pre-existing canonical identities cannot be relabelled as
another owner. Sink components cannot become forwarding proxies. Profiles cannot
own overlapping new namespaces. No configurable safety outcome or bypass exists.

`passive_profile_render.py` emits deterministic **candidate** namespace/service/
account, Cilium ingress+egress default-deny/exact-path controls, strict Istio mTLS
and peer-principal authorization, and namespace+account+pod-bound SPIRE controller
entries. Existing canonical endpoints retain their accounts/services/registration;
additional policies are endpoint-scoped there, not a replacement P3 namespace.
An explicit candidate-to-candidate diff exposes exact resource retirements; merely
adding a new allow-list cannot be called removal of old grants.

`build_passive_profiles.py` writes the derived inventory, including candidate
manifests and graph views. It joins regeneration, drift, binding validation and
the model gate. Tests exercise all closed surfaces and prohibitions, exact output
principals/ports/attestors, deterministic ordering and resource/graph changes.
This records model/generator conformance, not runtime audit or enforcement proof.
No runtime service/result is introduced, so runtime audit-before-result remains an
implementation obligation rather than a fabricated event from a code generator.

## Bounded first renderer and named gaps

- The cluster renderer accepts the documented
  `spiffe://<trust>/ns/<namespace>/sa/<account>` identity form, with explicit binding
  values. Istio peer principals omit the `spiffe://` scheme. Namespace and account
  selectors are bound in the controller entry; no label-only identity claim.
  [Istio SPIRE integration](https://istio.io/latest/docs/ops/integrations/spire/),
  [authorization API](https://istio.io/latest/docs/reference/config/security/authorization-policy/),
  [SPIRE controller API](https://github.com/spiffe/spire-controller-manager/blob/main/api/v1alpha1/clusterspiffeid_types.go).
- The reviewed product profile's `/p4/edge`-style identities are **not silently
  converted** into that form. Their compatibility/replacement mapping belongs in
  the eventual exact integration/activation diff. Owner: Architecture/Security.
- External audit/KMS VMs, DNS/control-plane infrastructure exceptions, images,
  TLS/bootstrap configuration, SVID lifetime/rotation qualification, SQL/KMS/audit
  grants and pod admission are not inferred by this initial cluster renderer.
  Missing bindings stay missing and block complete activation. No implicit DNS,
  external address, wildcard egress or default operational lifetime is added.
  Owner: Architecture/Security; needed before environment campaign.
- Additive policy semantics, existing cluster grants and actual proxy/attestor
  behavior must be checked against a pinned live inventory. A candidate delta is
  not live inventory or a deletion/apply command. Owner: deployment operator.

No selected profile is added in this change. No node calls CONT on behalf of the
broker yet, so no speculative broker→CONT edge is introduced. Once the actual
composition requires it, declare and verify that legal edge explicitly.

## Verification and traceability

Tests were added and observed failing before implementation. Bindings validation,
the full tooling suite, regeneration and exact generated drift run to completion.
`tools/tests/test_passive_profiles.py` binds INV-5 and AGENTS.md §3/§4/§5 transport
prohibitions; deterministic rendering binds the generator portion of INV-13.
Input hashes include the schema, binding declarations and authority elements.

Unchanged runtime audit, consent, disclosure, youth, human JIT, fallback and all
source/model residuals retain their existing predicates and findings. No runtime
invariant is declared proven by schema tests. DEMO_MODEL_ONLY remains the ceiling;
there are zero selected P4 deployment profiles and no live grants from this commit.
