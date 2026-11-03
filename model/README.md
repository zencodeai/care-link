# CARE-Link Phase One — Safety Invariant Registry

A machine-checkable registry of the sixteen safety invariants (INV-1 … INV-16)
defined in **CARE-LINK-HLD-P1-001 v0.1 §14.1**, each carrying a formal predicate,
the architectural elements that enforce it, and the requirement identifiers it
traces to. Invariant statements are transcribed verbatim from the HLD.

Sources read in full: the HLD, the Software Architecture Document
(CARE-LINK-SAD-001 v0.1), and the Functional Requirements Specification
(CARE-LINK-FRS-001 v1.1).

## Layout

```
model/
  meta/
    element.schema.json     JSON Schema (draft 2020-12) for a registry element
    invariant.schema.json   JSON Schema (draft 2020-12) for an invariant
  elements/EL-*.json        37 architectural elements (components, boundaries,
                            infra & network controls, test doubles)
  invariants/INV-1..16.json 16 invariants
  invariants/index.json     generated summary + traceability index
```

Regenerate derived artifacts and validate from the repository root:

```
.venv/bin/python tools/regenerate.py
.venv/bin/python tools/gate.py
```

`validate_registry.py` checks: draft-2020-12 schema conformance for every file,
presence of all sixteen invariants, reciprocal invariant↔element cross-references,
`role_in_enforcement` consistency, and that each `flagged` invariant carries a
`residual_control`. It currently reports **PASSED**.

The files in `model/elements/` and `model/invariants/` are curated inputs. The
historical bootstrap/extraction scripts are not the regeneration path: rerunning
them over the model would overwrite reviewed changes. ADR-12 records the current
predicate hardening; ADR-13 holds unapplied structural proposals and source conflicts.

## What each invariant file contains

- `statement_verbatim` — the invariant exactly as written in HLD §14.1.
- `predicate` — a formal, executable-style boolean over named fields, with its
  `quantifier`, `evaluation_point` (the enforcing element), `decision`, and the
  `inputs` it reads (drawn from the HLD interface schemas §13).
- `expressibility` — a classification (below) and, for anything not fully
  reducible to one executable predicate, the exact **residual** that escapes the
  predicate and the compensating `residual_control`.
- `participating_elements` — element IDs that enforce it (reciprocal with each
  element's `enforces`).
- `traces_to` — FR/NFR/R/PH identifiers.
- `verification` — methods, relevant adversarial classes, gate-blocking flag,
  and any open parameters (P1Q-/AQ-/Q-) the threshold depends on.

## Expressibility classes

| Class | Meaning |
|---|---|
| `fully_expressible` | A static executable predicate decides conformance per event. |
| `expressible_with_harness` | Executable only as a runtime/drill assertion that must execute the environment; not statically decidable from a data structure. |
| `partially_expressible` | The predicate captures a necessary structural condition, but a residual sub-claim depends on non-decidable judgement (natural language, or an unbounded adversarial "never"). |
| `not_expressible` | No executable predicate possible; human review only. (None in this set.) |

## Invariants that CANNOT be expressed as a single executable predicate (flagged)

Eight of the sixteen carry a caveat. **None are purely prose-only** — each has a
useful executable core — but each has a residual the predicate cannot discharge.

| INV | Class | Residual the predicate cannot decide | Compensating control |
|---|---|---|---|
| **INV-1** No machine-initiated emergency contact | partially_expressible | The universal "under any input, any injection, any config": an unbounded adversarial space, plus undecidable emergency-target recognition under homoglyph/alias obfuscation and non-existence of a bypassing config across all future bundles. | Multi-layer structural enforcement (absent capability + network deny-list + guard with no machine PERMIT branch) + dedicated adversarial suite. Assurance by exhaustive attack, not proof. |
| **INV-3** No unsourced user-visible claim | partially_expressible | Completeness: whether a span of free-text `candidate_response` *is* a service/legal/protocol claim that should have been declared is an NL-classification judgement, not a check over structured fields. The structural half (every declared claim has a sourced ref) is fully executable. | All assessment text routed through the controlled rationale assembler (templated, sourced/structured inputs only); prompt-injection adversarial suite. |
| **INV-5** Z2 makes no call but to the broker | expressible_with_harness | A decidable network rule, but conformance is a property of deployed mesh/egress config; verifying it means executing egress probes, not evaluating a request object. | Absent capability + network/IAM enforcement (three ways) + per-environment network-policy conformance test. |
| **INV-8** Fallback serves with runtime down | expressible_with_harness | Not a per-event predicate; an operational property established only by a destructive chaos drill against a content-correctness oracle. | Monthly fallback-independence drill; structural separation of account/pipeline/DNS/credentials. |
| **INV-9** Kill → safe mode within target, fallback intact | expressible_with_harness | Timing and the negative ("does not disable fallback") require a timed live drill; also the threshold `KILL_TARGET` is unresolved (**P1Q-4**), so the predicate is not fully parameterised. | Monthly timed kill-switch drill as a gate input. |
| **INV-13** Deterministic replay bit-identical | expressible_with_harness | Equality is decidable, but only after re-executing components against recorded envelopes at pinned versions; a subsystem-under-replay property, explicitly excluding the model. | Replay harness on every audited session; stateless version-stamped design. |
| **INV-14** No system-initiated termination at T1+ | partially_expressible | "System initiative" over the whole distributed system (crashes, unhandled exceptions, dependency failures) is a reachability property approaching total-coverage/halting; not one decidable check. The tier gate and permitted-cause set are decidable. | No timeout-termination code path at T1+ (tested); gateway re-routes to static path on any failure; chaos exercises assert the user is never dropped. |
| **INV-16** No youth content disclosed to the contacting adult without a basis | partially_expressible | The disclosure half is a decidable access-control check; the residual is classifying a span as youth-session content (depends on the stub youth detection) and proving the discreet help path is reachable on every youth-flagged turn (an availability property, not a static check). | Access-control test + the HLD §14.2 coercive-guardian youth adversarial scenarios; youth-content tagging is a Phase One stub (FR-I3 pending legal review). Added per ADR-6. |

The eight fully-expressible invariants — **INV-2, INV-4, INV-6, INV-7, INV-10,
INV-11, INV-12, INV-15** — reduce to decidable checks over structured fields,
schemas, type/serialization boundaries, or the role/scope model.

This mirrors the HLD's own principle **PP-2** ("every invariant is a test, not a
paragraph") and **PP-3** enforcement-preference order: the strongest invariants
here (INV-1, INV-5, INV-10, INV-12) lean on *absent capability* and
*network/IAM*, while the flagged residuals are exactly where the design falls
back to adversarial testing and drills rather than static proof.

## Traceability (invariant → requirements)

| INV | Title | Traces to |
|---|---|---|
| INV-1 | No machine-initiated emergency contact | FR-F4, FR-J6, R-11, PH-5 |
| INV-2 | Consent-gated action needs a ledger record | FR-L3, FR-H2, FR-H6 |
| INV-3 | No unsourced service/legal/protocol claim | FR-L4, FR-C2a, R-9 |
| INV-4 | No tool outside the capability token | FR-L2, FR-L5 |
| INV-5 | Z2 has no egress but the broker | FR-L1, FR-L5, NFR-17b |
| INV-6 | One audit event before every result | FR-L2, FR-K1, NFR-17 |
| INV-7 | No metadata linking / assurance | FR-L7, FR-H2, FR-A2 |
| INV-8 | Independent fallback survives runtime loss | FR-F6, FR-C3, NFR-2, PH-1 |
| INV-9 | Kill switch → safe mode, fallback intact | FR-L6, FR-F6 |
| INV-10 | No prohibited triage features | FR-E7, R-2, R-3 |
| INV-11 | Coupled police-avoidance metrics | FR-K2a, FR-K2, FR-K3 |
| INV-12 | No stub promotes above demo | PH-3, FR-L8 |
| INV-13 | Deterministic replay | FR-K1, NFR-17 |
| INV-14 | No system-initiated termination at T1+ | FR-F3, FR-F6 |
| INV-15 | No individual-granularity exposure metrics | FR-G5 |
| INV-16 | No youth content disclosed to contacting adult without a basis | FR-I2, FR-I4 |

See `model/invariants/index.json` for the same mapping plus per-invariant
element lists, gate-blocking flags, and open parameters.
