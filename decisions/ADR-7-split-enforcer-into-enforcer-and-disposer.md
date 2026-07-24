---
id: ADR-7
title: Split §3 authority class `enforcer` into `enforcer` (PEP) and `disposer` (decision point)
status: accepted
date: 2026-07-24
authors:
  - Michel
change_class: C3            # amends §3's closed authority set — the load-bearing safety typecheck
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - CLAUDE.md               # §3 class table + legal edge graph
  - model/meta/element.schema.json
  - tools/build_registry.py
  - tools/validate_authority.py
approvals: []
rollback_trigger: null
exemption: null
owner: Michel
needed_by: n/a (accepted)
---

# ADR-7 — Split `enforcer` into `enforcer` (PEP) and `disposer` (decision point)

**Status:** ACCEPTED (2026-07-24). Resolves ADR-5 Finding B.

## Context

The authority typecheck (ADR-5) surfaced 5 `enforcer -> enforcer` edges that §3's
legal graph did not permit: `EL-BROKER -> {EL-PDP, EL-GUARD, EL-CAPTOK}` and
`EL-YOUTH -> {EL-PDP, EL-PDP-CONSENT}`. These are the standard PEP/PDP pattern — an
enforcement point consulting decision points — and INV-1 (broker→guard), INV-2
(broker→consent), and INV-4 (broker→capability) depend on them. §3 had collapsed both
roles into one `enforcer` class with no intra-domain edge.

## Decision

Split the single `enforcer` class into two, aligning with the propose/dispose framing
(AP-1): a **proposer** proposes, an **enforcer** (PEP) mediates and executes, a
**disposer** decides.

- **`enforcer`** — the sole enforcement choke point between a `proposer` and the
  authority domain; routes proposals to `disposer`s and executes permitted actions
  with its own credentials. May never originate a decision or be bypassed by a
  proposer. Elements: `EL-BROKER`, `EL-EGRESS`, `EL-MESH`, `EL-YOUTH`.
- **`disposer`** — holds final authority over a decision; returns
  PERMIT / DENY / REQUIRE_HUMAN. May never delegate to a proposer or execute/route.
  Elements: `EL-GUARD`, `EL-PDP`, `EL-PDP-CONSENT`, `EL-CAPTOK`, `EL-CONT`.

Legal edges gained an intra-authority edge and a disposer row:

```
proposer  -> enforcer                                    (only)
enforcer  -> disposer, sourced_truth, human_authority, observer
disposer  -> sourced_truth, observer
control   -> proposer, enforcer, disposer, sourced_truth, human_authority   (never fallback)
```

`proposer -> enforcer` is unchanged, so a proposer still reaches only the PEP, never a
disposer directly — the choke point is preserved. The new edges stay inside the
trusted Z3 authority domain and create no path to proposer/control/fallback.

## Applied

- `CLAUDE.md` §3: class table split; legal edge graph updated. Closed set is now 8.
- `model/meta/element.schema.json`: `disposer` added to the `authority_class` enum.
- `tools/build_registry.py`: 5 decision-point elements re-typed `enforcer -> disposer`.
- `tools/validate_authority.py`: `LEGAL` graph updated.

Result: `tools/validate_authority.py` reports **46 legal edges, 0 edge findings, 0
hard errors**. ADR-5 Finding B is resolved.

## Consequences

- The closed authority set grew from 7 to 8 — a governed §3 amendment (C3), made by
  the agreement owner. This is the sanctioned way to extend the set (§3: "do not
  invent new values"); it is now a reviewed, recorded change, not an invention.
- Finding A (8 unclassed passive nodes) is unaffected and remains as recorded in ADR-5.

## Related

- ADR-5 (authority type system; Finding B)
- `CLAUDE.md` §3; `generated/traceability/authority-graph.md`
