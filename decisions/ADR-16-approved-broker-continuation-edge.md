---
id: ADR-16
title: Approved exact broker-to-continuation model edge
status: accepted
date: 2026-11-02
authors:
  - Codex — implementation agent
change_class: C2
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/elements/EL-BROKER.json
  - tools/build_p4_contracts.py
  - tools/tests/test_broker_continuation_edge.py
approvals:
  - actor: product/repository owner
    date: 2026-11-02
    exact_statement: Approve scoped model edge and tests
owner: Michel
needed_by: P4 trusted broker-side assurance lookup
rollback_trigger: Any authority, contract, proposer capability or live grant beyond the exact reviewed edge
exemption: null
---

# ADR-16 — one approved model edge, not live authority

The user answered **Approve scoped model edge and tests** to the explicit request
for the model-only EL-BROKER → EL-CONT edge and version-bound generator/tests.
The reviewed proposal is care-link-prod `docs/p4-continuation-edge-proposal.md`
at commit `297023252552f9c88fd4ca237323d2e95064a2ca`, SHA-256
`6375d94be62d0e82c5d974027092442270ae68cf9c12f74e1ee4fe528a526a29`.
The accepted integration packet had explicitly reserved this edge for separate
disposition. This decision supplies that disposition only.

## Exact delta and predecessor

Append EL-CONT to EL-BROKER's consumes list, preserving every prior entry and every
other field. EL-BROKER remains enforcer; EL-CONT remains disposer and consumes only
EL-AUDIT, an observer. The legal enforcer-to-disposer graph permits this lookup.
FR-A1/A8/L7, HLD §6.3/§7.6/§8.2–§8.6 and SAD §5.1/§10.2 motivate broker-side
trusted assurance acquisition; a caller cannot choose or elevate its assurance.

Predecessor `0de4f78a42c4610ef5dbf019bf288c03d909c77a` remains immutable. Its broker
blob SHA-256 is `28ca597e354562723fb8b1df20e62fa1584ebe486f12700281a3ca7ca2883c98`;
continuation blob SHA-256 is
`7ae33a73b0176a831667f6e9d496a93b7f141b77015aea0c29695ea7c1997954`.
Earlier preparation assertions still check this exact no-edge predecessor, not
the current approved graph. Missing history or mismatched bytes fails closed;
there is no working-tree fallback. Full Git history is a generation prerequisite.

## Executable scope and retained gaps

`tools/tests/test_broker_continuation_edge.py` requires the exact broker delta and
unchanged target. It rejects missing, duplicate, additional, reversed or retyped
edges, observer changes, Z2 escape, fallback dependency and control-to-fallback
reachability. The generator invokes the same guard before rendering its input-hash
and review inventory. Existing authority, contract-surface, invariant, regeneration
and drift gates remain required. Tests were observed failing before implementation.
Generated diagrams and traceability are regenerated, never hand-edited.

This partially binds INV-5's declared graph, INV-7's disposition separation,
INV-6's observer separation and INV-13's deterministic rendering. It does not prove
their full runtime predicates. Broker INV-1/2/3/4/6/13 and target INV-7 participation
remain unchanged. Existing request/response surface checks remain required; their
passing does not establish semantic or bidirectional live contract conformance.
An offline generator returns no runtime result and emits no runtime audit event;
audit-before-result, actual proof acquisition and live enforcement are not assessed.

No public contract changes, broker producer grant, implementation transport or
credential follow from this edge. In particular session_request.v1's existing
producer remains unchanged. Its internal wire composition is still unbound. No
policy, invariant, schema, technology binding, authority class, regenerability,
Z2 tool/destination, fallback dependency, signing authority, credential, retention,
network grant, activation or P4-close waiver is authorized. DEMO_MODEL_ONLY and
all open findings remain. Reversal uses a new reviewed commit, never history rewrite.
