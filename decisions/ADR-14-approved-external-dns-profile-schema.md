---
id: ADR-14
title: Approved demo external-VM and exact DNS candidate schema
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
  - tools/passive_external.py
  - tools/passive_profiles.py
  - tools/passive_profile_render.py
  - tools/tests/test_external_profiles.py
  - tools/gate.py
approvals:
  - actor: product/repository owner
    date: 2026-11-01
    exact_statement: Approve scoped external-VM/DNS schema work
owner: Michel
needed_by: P4 candidate generation for accepted external dependencies
rollback_trigger: Any live activation claim, new authority edge, unreviewed default, Z2/fallback grant or weakened invariant
exemption: null
---

# ADR-14 — approved external dependency and DNS schema scope

## Authority and boundary

Exact user disposition: **Approve scoped external-VM/DNS schema work**.
The reviewed proposal is in care-link-prod commit
43e1de1, `docs/p4-external-binding-schema-proposal.md`, SHA-256
`2e4c18f6a380d92741c3e0086b77be4dd10e6332c28c3951dace877b345aca53`.
BD-P4-7 records that disposition with a separate hashed receipt. This satisfies
AGENTS.md §2 for this additive scope, not a standing schema-change exemption.
ADR-13 and all prior evidence/decisions remain unchanged.

No element, consumes edge, authority class, invariant, policy, data/contract schema,
source requirement, general open parameter, regenerability flag or concrete
deployment binding is changed. There are still zero selected profiles. No
broker→CONT edge is added speculatively. No live service, identity, credentials,
key/root token, network access, retention, Z2 or fallback change is authorized.

## Implemented field consumers and restrictions

The closed endpoint union preserves the original cluster shape and adds only
`placement: external_vm` key-service/audit-sink dependencies. It requires an owned
element, canonical RFC1918 IPv4 host (not URL/CIDR/public/loopback/link-local), exact
TCP port, explicit TLS identity and content-addressed reviewed binding reference.
TLS IP identities equal the pinned address; DNS/SPIFFE identities are exact,
bounded and in the cluster's declared trust domain. Native SPIFFE paths cannot
masquerade as namespace/service-account registrations. References are metadata,
not proof that another repository's binding or human approval is true.

All prior authority/passive-transit checks still apply. External dependencies
cannot originate paths, be Z2/proposer/fallback, be relabelled as authorities or
serve as forwarding proxies. Observer endpoints remain receive-only. Duplicate
coordinates/identities and cross-profile VM identity/address or DNS-query
collisions are rejected, not silently merged into competing native allow-lists.

Optional closed DNS inputs explicitly name the existing resolver namespace/labels,
cluster domain, exact query, destination endpoint and clients. There is no
inherited cluster-domain default. Every client already needs its declared path
to that cluster service. Wildcards, external/unknown targets, undeclared clients,
arbitrary resolver selectors, duplicate names and configuration injection fail.
DNS permission does not authorize the resolved destination.

Validators consume every field. Cluster rendering emits exact workload-to-private
VM /32+TCP egress and exact UDP/TCP53 DNS inspection rules to the named resolver.
VMs receive no fake ServiceAccount, Service, Istio or ClusterSPIFFEID pod resource.
Native TLS/caller-identity requirements and a candidate exact DNS rewrite fragment
are separate generated controls, with explicit not_assessed qualification gaps.
No existing resolver ConfigMap or VM service is replaced. No bootstrap, token,
credential, image, SVID lifetime or grant is invented. Candidate graph/resource/
external/DNS diffs include before/after and retirements, not live reconciliation.

The native receive-side requirement is mutual verified TLS, not an assertion that
an IP allow-list or current OpenBao token already implements workload identity.
Existing services must be read back and any needed frontend/authorization changes
qualified in the exact activation packet. Unbound VM/TLS/resolver inputs block
activation rather than being treated as passing deployment evidence.

## Verification and retained gaps

Tests were observed failing before implementation. The new conformance suite covers
closed fields, private addresses, TLS identity/owner substitution, VM sink behavior,
DNS scope/injection, passive KMS ownership, catalog collisions, exact manifests,
deterministic rendering and explicit external/DNS additions/removals. Existing
cluster tests run unchanged; generated inventory/drift and the model gate consume
the new module/tests. Model/generator conformance is not runtime audit proof.

Actual TLS/node/workload registration, caller allow-lists, key policy, resolver
configuration and additive pre-existing policy readback remain Architecture/
Security/operator qualification gaps, needed before the P4 environment campaign.
No runtime event/result is introduced by a pure generator. Existing runtime
audit-before-result, human JIT, disclosure/youth/consent controls, source residuals,
artifact admission, exact activation review and phase review are not waived.

Primary implementation references:
[Cilium DNS policy](https://docs.cilium.io/en/stable/security/dns/),
[CoreDNS exact rewrite](https://coredns.io/plugins/rewrite/).
DEMO_MODEL_ONLY remains the release ceiling.
