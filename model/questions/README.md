# CARE-Link — Open Questions register

A unified, schema-validated register of every open question and unresolved value
carried by the source documents. It consolidates three upstream namespaces plus
the bracketed `[TBD]` parameters into one model `AQ-*` series. Nodes validate
against `model/meta/question.schema.json`; regenerate with
`tools/build_questions.py` and check with `tools/validate_questions.py`.

- **53 nodes** — 17 product (FRS §13.3 `Q-*`), 14 architecture (SAD §16 `AQ-*`),
  12 Phase One (HLD §18 `P1Q-*`), 10 derived parameters (bracketed `[TBD]` values).
- Every node records `source.source_ref`, so the renumbering is fully reversible.
- `relates_to` links the same underlying question across layers (e.g. the product
  Q, its architecture AQ, and its Phase One P1Q). `affects` links to the model
  nodes (INV-*, EL-*, FR-*, NFR-*) that reference or are blocked by the question.

## Governance flag — namespace collision

This register mints a **model `AQ-*` series that is distinct from SAD §16's own
`AQ-1…14`**. That is the same collision ADR-1 raised for the `ADR-*` namespace
(the model's `decisions/` log vs the SAD document's internal ADR-1…7). It was an
explicit build choice, but minting an ID series that overlaps a read-only upstream
one is a governed naming decision (AGENTS.md §5/§13). **Recommendation:** ratify it
with an ADR before anything downstream cites a model `AQ-*` id, and keep
`source.source_ref` as the authoritative back-reference in the meantime. To read a
node against its source, always use `source.source_ref` — never assume model `AQ-7`
means SAD `AQ-7` (it does not: model AQ-7 ← Q-7).

## Two `needed_by` vocabularies

Product/architecture questions use lifecycle phases (`Before build`,
`Before pilot`, `Post-pilot only`); Phase One questions use milestones (`M0…M9`);
parameters are `TBD` where the source states no timing. `needed_by_scale` records
which vocabulary applies, so the scales are preserved rather than flattened.

## Deferred scope (HLD §19.2)

Four nodes are scoped beyond Phase One via `phase_scope`:

- **AQ-25 ← SAD AQ-8** (MCRT referral schema) and **AQ-26 ← SAD AQ-9** (police
  de-escalation brief) — `phase_two_plus`; Phase One produces only a *candidate*
  against the test double, explicitly marked unnegotiated.
- **AQ-31 ← SAD AQ-14** and **AQ-17 ← Q-17** (future autonomous emergency contact)
  — `indefinite`; bounded by the AGENTS.md §0 safety floor (no machine-initiated
  emergency contact exists — not disabled, absent).

## Mapping — product layer (FRS §13.3 Q-*)

| Model | Source | Needed by | Owner | Affects |
|---|---|---|---|---|
| AQ-1 | Q-1 (FRS §13.3) | Before pilot | Sponsor | — |
| AQ-2 | Q-2 (FRS §13.3) | Before pilot | Product Owner | — |
| AQ-3 | Q-3 (FRS §13.3) | Before build | Clinical Safety Lead | FR-B2 |
| AQ-4 | Q-4 (FRS §13.3) | Before pilot | Clinical Safety Committee | FR-K3 |
| AQ-5 | Q-5 (FRS §13.3) | Before build | Clinical Safety Committee | FR-B7, FR-F2 |
| AQ-6 | Q-6 (FRS §13.3) | Before pilot | Legal counsel | FR-H4 |
| AQ-7 | Q-7 (FRS §13.3) | Before build | Regulatory lead | NFR-14 |
| AQ-8 | Q-8 (FRS §13.3) | Before pilot | Partnerships lead | FR-C4 |
| AQ-9 | Q-9 (FRS §13.3) | Before pilot | Partnerships lead | FR-C6 |
| AQ-10 | Q-10 (FRS §13.3) | Before build | Privacy Officer | FR-H7 |
| AQ-11 | Q-11 (FRS §13.3) | Before build | Sponsor | — |
| AQ-12 | Q-12 (FRS §13.3) | Before pilot | Legal and Clinical Safety Leads | FR-I3 |
| AQ-13 | Q-13 (FRS §13.3) | Before build | Product and Operations Leads | FR-C2a |
| AQ-14 | Q-14 (FRS §13.3) | Before pilot | Operations lead | FR-F8 |
| AQ-15 | Q-15 (FRS §13.3) | Before build | Security and Privacy Leads | FR-L7 |
| AQ-16 | Q-16 (FRS §13.3) | Before build | Governance bodies | FR-L8 |
| AQ-17 | Q-17 (FRS §13.3) | Post-pilot only | Sponsor, Clinical Safety, Equity Council and Legal | FR-F4 |

## Mapping — architecture layer (SAD §16 AQ-*)

_SAD §16 has no owner column; owners here are derived from the linked Q (or the
role named in the HLD) and flagged in each node's `derivation_note`._

| Model | Source | Needed by | Owner | Affects |
|---|---|---|---|---|
| AQ-18 | AQ-1 (SAD §16) | Before build | Clinical Safety Lead | FR-B2, EL-ASM |
| AQ-19 | AQ-2 (SAD §16) | Before build | Clinical Safety Committee | FR-B0, EL-PRE |
| AQ-20 | AQ-3 (SAD §16) | Before build | Privacy Officer | INV-2, EL-LEDGER, FR-L3 |
| AQ-21 | AQ-4 (SAD §16) | Before build | Product and Operations Leads | FR-C2a, EL-SDIR |
| AQ-22 | AQ-5 (SAD §16) | Before pilot | Fallback content owner | FR-F6, EL-STATIC |
| AQ-23 | AQ-6 (SAD §16) | Before pilot | Operations lead | FR-F8, EL-QUEUE |
| AQ-24 | AQ-7 (SAD §16) | Before build | Security and Privacy Leads | INV-7, EL-CONT, FR-L7 |
| AQ-25 | AQ-8 (SAD §16) | Before pilot | Partnerships lead | FR-C4, EL-REFER |
| AQ-26 | AQ-9 (SAD §16) | Before pilot | Partnerships lead | FR-C6, EL-REFER |
| AQ-27 | AQ-10 (SAD §16) | Before build | Privacy Officer | FR-H7 |
| AQ-28 | AQ-11 (SAD §16) | Before build | Indigenous data governance partner | FR-E2 |
| AQ-29 | AQ-12 (SAD §16) | Before build | Regulatory lead | NFR-14 |
| AQ-30 | AQ-13 (SAD §16) | Before build | Governance bodies | FR-L8, EL-GATE |
| AQ-31 | AQ-14 (SAD §16) | Post-pilot only | Sponsor, Clinical Safety, Equity Council and Legal | FR-F4, INV-1 |

## Mapping — Phase One layer (HLD §18 P1Q-*)

| Model | Source | Needed by | Owner | Affects |
|---|---|---|---|---|
| AQ-32 | P1Q-1 (HLD §18) | M0 | Architect + Security | — |
| AQ-33 | P1Q-2 (HLD §18) | M1 | Architect + Security | EL-PDP |
| AQ-34 | P1Q-3 (HLD §18) | M2 | Procurement + Security | EL-RT |
| AQ-35 | P1Q-4 (HLD §18) | M5 | Operations + Security | INV-9, FR-L6, EL-KILL |
| AQ-36 | P1Q-5 (HLD §18) | M4 | Product + Operations | EL-SDIR |
| AQ-37 | P1Q-6 (HLD §18) | M3 | Privacy Officer | — |
| AQ-38 | P1Q-7 (HLD §18) | M9 | Security | — |
| AQ-39 | P1Q-8 (HLD §18) | M2 | Product + Equity Council | — |
| AQ-40 | P1Q-9 (HLD §18) | M3 | Indigenous data governance partner | FR-E2 |
| AQ-41 | P1Q-10 (HLD §18) | M4 | Product + Legal | EL-JCFG |
| AQ-42 | P1Q-11 (HLD §18) | M8 | Security + Governance | EL-AUDIT |
| AQ-43 | P1Q-12 (HLD §18) | M1 | Security + Clinical Safety | INV-1, EL-GATE |

## Mapping — derived parameters (bracketed `[TBD]` values)

_These centralize unresolved values that also remain in the owning requirement's
`open_parameters`. `owner`/`needed_by` are `TBD` because the source states none._

| Model | Source | Needed by | Owner | Affects |
|---|---|---|---|---|
| AQ-44 | FR-C7[param] (FRS §6.3) | TBD | TBD | FR-C7 |
| AQ-45 | FR-D1[param] (FRS §6.4) | TBD | TBD | FR-D1 |
| AQ-46 | FR-D2[param] (FRS §6.4) | TBD | TBD | FR-D2 |
| AQ-47 | FR-E5[param] (FRS §13.2) | TBD | TBD | FR-E5 |
| AQ-48 | FR-F2[param] (FRS §6.6) | TBD | TBD | FR-F2 |
| AQ-49 | FR-F5[param] (FRS §6.6) | TBD | TBD | FR-F5 |
| AQ-50 | FR-G2[param] (FRS §6.7) | TBD | TBD | FR-G2 |
| AQ-51 | FR-H5[param] (FRS §6.8) | TBD | TBD | FR-H5 |
| AQ-52 | FR-K4[param] (FRS §6.11) | TBD | TBD | FR-K4 |
| AQ-53 | NFR-9[param] (FRS §7.2) | TBD | TBD | NFR-9 |

## Notes

- Closing a question requires a decision record: author an ADR, then set
  `status: closed` + `closed_by` on the node (AGENTS.md §5). Do not edit the
  question text — it is the historical record.
- `index.json` holds the machine-readable `source_ref → model_id` mapping.
- `generated/traceability/question-references.json` provides document-qualified
  aliases such as `FRS:Q-3` and `SAD:AQ-3`, preserving all existing model ids.
  ADR-13 retains formal namespace ratification as a proposed decision.
- Three bracketed values are *folded* into their named question rather than given
  a separate node (to avoid literal twins): FR-C2a → AQ-21 (SAD AQ-4),
  FR-L6 → AQ-35 (P1Q-4), FR-K3/§2.3 targets → AQ-4 (Q-4); see each node's
  `param_ref` / `derivation_note`.
