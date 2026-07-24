---
id: ADR-5
title: CLAUDE.md §3 authority_class / consumes type system does not exist in the model
status: proposed            # OPEN finding — records the gap, decides nothing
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

**Status:** OPEN — pending decision. Not resolved by this record. (Re-establishes a
prior finding whose record was removed from `decisions/`; ID not reused.)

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

## Related

- `CLAUDE.md` §3 (type system), §5 (governed changes)
- `model/meta/element.schema.json` (`plane` / `enforcement_class` / `zone`)
