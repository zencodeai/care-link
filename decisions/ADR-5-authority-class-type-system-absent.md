---
id: ADR-5
title: CLAUDE.md §3 authority_class / consumes type system does not exist in the model
status: accepted            # decided: build the type system (§3-faithful); see Decision & outcome
date: 2026-07-24
authors:
  - Michel
change_class: C3            # changes what CLAUDE.md calls load-bearing for the safety typecheck (§5)
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - CLAUDE.md              # §3
  - model/meta/element.schema.json
approvals: []
rollback_trigger: null
exemption: null
owner: Michel
needed_by: before any generator is written against the edge graph, and before any claim that INV-5 / capability tokens / mesh policy is "generated from the model"
---

# ADR-5 — CLAUDE.md §3 `authority_class` / `consumes` type system does not exist in the model

**Status:** ACCEPTED (2026-07-24). Decision: **build the type system, §3-faithful**
(option 1, "keep the set pure"). The type + typecheck are built; the downstream
artefact generators are a defined next phase. See "Decision & outcome". The original
finding body is retained below as the rationale of record.

## Context

`CLAUDE.md` §3 declares `authority_class` "the load-bearing type of this
architecture": a closed set (`proposer`, `enforcer`, `sourced_truth`,
`human_authority`, `fallback`, `control`, `observer`) with a legal edge graph
between classes, populated per node via a `consumes` field, from which "network
policy, mesh authorization, and capability-token manifests are all generated… and so
is the test asserting INV-5."

## Finding

Neither `authority_class` nor `consumes` appears anywhere in the model.
`model/meta/element.schema.json` has no such properties; a repo-wide search finds
both terms only in `CLAUDE.md`. The schema instead carries `plane` (where a component
sits) and `enforcement_class` (how strongly it enforces) and `zone` — which encode a
*different* axis than `authority_class` (what authority role a component holds).
`plane: safety_core` does not tell you whether `EL-BROKER` is a `proposer` or an
`enforcer`; nothing in the model currently does.

Consequence: the legal-edge typecheck §3 describes ("every declared edge must appear
in a node's `consumes`… undeclared edges do not exist") has no field to validate
against, and nothing generates network/mesh/capability artefacts from the graph.

## What this does *not* mean

No invariant is unenforced. INV-5 and the others are carried today by
`enforcement_class` (`network_iam` / `absent_capability`) on the elements
(`EL-BROKER`, `EL-EGRESS`, `EL-MESH`, `EL-RT`), consistent with HLD §7.6/§12.2. The
gap is specifically the *type* and the *generation path* CLAUDE.md asserts — so any
future claim that those artefacts trace to the model would currently be false.

## Options (not a decision)

1. **Add `authority_class` + `consumes` to `element.schema.json`**, backfill all 37
   elements, and build the generator §3 assumes (edge graph → network/mesh/capability
   manifests + the INV-5 test). Editing `model/meta/` is itself propose-don't-apply
   (§2).
2. **Retire the `authority_class` framing from CLAUDE.md** and describe the authority
   model in terms of `plane` + `enforcement_class` + `zone` as actually built, if those
   three are judged sufficient to carry the same guarantee.
3. **Keep both**, declaring `plane` (structural layer) and `authority_class`
   (behavioural role) explicitly orthogonal, not aliases.

## Recommendation

None binding. This changes what CLAUDE.md asserts is "load-bearing" for the safety
typecheck — a governed decision (§5), not an implementation detail.

## Decision & outcome (2026-07-24)

Chosen: **build the type system**, `§3`-faithful (do not invent values). Applied:

1. **Schema** — `authority_class` (optional, closed 7-value enum) and `consumes`
   (directed authority edges) added to `model/meta/element.schema.json`.
2. **Backfill** — 29 of 37 elements carry an `authority_class` and their authority
   `consumes` edges (via `tools/build_registry.py`): proposer 3, enforcer 9,
   sourced_truth 4, human_authority 4, fallback 1, control 4, observer 4.
3. **Typecheck** — `tools/validate_authority.py` encodes §3's legal edge graph,
   validates every edge, hard-blocks the forbidden `control -> fallback` edge and any
   `fallback` node that consumes anything, and is wired into `tools/gate.py`. Result:
   41 legal edges, 0 hard errors. Report: `generated/traceability/authority-graph.md`.

### Design findings raised (per §3 "if a node does not fit, raise it")

- **Finding A — 8 unclassed passive nodes.** `EL-EDGE-BFF`, `EL-EDGE-SGW`,
  `EL-EDGE-CH`, `EL-STORES`, `EL-LEDGER`, `EL-TRIAGE-SCHEMA`, `EL-EMS-SIM`,
  `EL-DIRFEED-SIM` hold no §3 authority role and are intentionally unclassed (edge/
  channel, data stores, schema contract, test doubles). They sit outside the authority
  edge graph. No values invented.
- **Finding B — 5 `enforcer -> enforcer` edges §3's graph does not permit.**
  `EL-BROKER -> {EL-PDP, EL-GUARD, EL-CAPTOK}` and `EL-YOUTH -> {EL-PDP,
  EL-PDP-CONSENT}`. §3 allows `enforcer -> sourced_truth, human_authority, observer`
  only, so the PEP/PDP (and youth-policy) composition is not expressible.
  **RESOLVED by ADR-7 (2026-07-24):** the owner split `enforcer` into `enforcer` (PEP)
  and `disposer` (decision point); the typecheck now reports 0 edge findings.

### Remaining phase — DEFERRED to bindings (2026-07-24)

The generators §3 promises — network policy / mesh authorization / capability-token
manifests emitted from the edge graph — are **technology-specific**, so per §4 they
belong to `model/bindings/` and depend on binding decisions that are **open**
(P1Q-1 cloud/regions, P1Q-2 policy engine + mesh). Decision: **defer them until those
bindings are set**, to keep the model technology-free. A *generated INV-5 test* (the
"proposer/Z2 reaches only the broker" assertion) is derivable from the graph without
bindings and may be built ahead of the concrete IaC when desired. INV-5 remains
enforced today via `enforcement_class` on the elements, as before.

## Related

- `CLAUDE.md` §3 (type system), §5 (governed changes)
- `model/meta/element.schema.json` (`authority_class` / `consumes` / `plane` / `enforcement_class` / `zone`)
- `tools/validate_authority.py`, `generated/traceability/authority-graph.md`
