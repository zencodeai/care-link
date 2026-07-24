---
id: ADR-3
title: Coverage review — FR-L1 modality, FR-B3 emphasis, and 50 requirements unrealized by the model
status: accepted            # findings dispositioned by ADR-4 (see Disposition below)
date: 2026-07-24
authors:
  - Coverage & consistency review (tools/coverage_report.py)
change_class: null          # spans several sub-findings of differing class; each closing decision sets its own floor
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - generated/traceability/coverage-report.md
  - model/requirements/FR-L1.json
  - model/requirements/FR-B3.json
  - model/elements/            # missing youth-safeguarding-path element (HLD §19.1)
  - model/invariants/
approvals: []
rollback_trigger: null
exemption: null
owner: Solution Architect (per CLAUDE.md footer, TBD)
needed_by: before the coverage report is cited as evidence, and before FR-L1 / FR-B3 are relied on downstream
---

# ADR-3 — Coverage review: FR-L1 modality, FR-B3 emphasis, and 50 requirements unrealized by the model

**Status:** DISPOSITIONED by ADR-4 (2026-07-24). The finding body below is retained
verbatim as the historical record; see the Disposition section at the end for outcomes.

## Context

`tools/coverage_report.py` audits `model/requirements/`, `model/invariants/` and
`model/questions/` against the authoritative `docs/source/` documents and writes
`generated/traceability/coverage-report.md` (deterministic, regenerable). Eight
checks run; six PASS. This record captures the two REVIEW flags and the one
material coverage gap so they are visible and dispositioned, rather than living
only in a regenerable artefact.

Passing, for the record: requirement completeness (92 FR + 22 NFR, no missing/extra),
FR priority fidelity, invariant completeness and verbatim fidelity (INV-1…15 match
HLD §14.1 exactly), trace resolution (all `traces_to` resolve — 120 requirement,
14 risk, 8 hazard, 2 principle references; zero dangling), and question source
coverage (43/43 named items once each).

## Findings

**F1 — FR-L1 encoded as `modality: MAY`.** The node keys off the leading verb
("The language model MAY propose…"), but the binding force of FR-L1 (a P0
requirement) is the prohibition that follows: "…but SHALL NOT have final authority
over triage policy, consent validity, lawful disclosure, emergency contact,
identity linking, or referral transmission." Encoding the requirement's modality as
`MAY` understates its normative weight. FR-L1 is the source of the entire
propose/dispose trust boundary (AP-1, INV-1…INV-6); its modality should not read as
optional.

**F2 — FR-B3 statement drops source emphasis.** The only statement-fidelity
divergence across 114 requirement nodes: the source renders
"**medical emergency**" and "**psychiatric distress**" in bold; the node stores
them as plain text. Content is otherwise identical. Cosmetic, but it means the node
is not a byte-for-byte lift of the source cell.

**F3 — 50 requirements are traced by neither an invariant nor an element.** Most are
expected out-of-scope for a Phase One control-plane (experience-layer FR-D/FR-E
items, several NFR targets). Two sub-groups are not obviously intentional:

- **Youth safeguarding path (FR-I1…FR-I5).** HLD §19.1 lists "Youth safeguarding
  path → FR-I1–FR-I5" as a Phase One deliverable, and adversary A4 (coercive
  carer/guardian, HLD §7.1) depends on it — yet no `EL-*` element represents it and
  no invariant asserts it. This is a deliverable-vs-model gap, not merely a scoping
  choice.
- **Prohibitions FR-J.** FR-J6 (involuntary-committal influence) is realized by the
  broker/guard and INV-1; FR-J1–J5, J7, J8 have no modelled enforcement point. These
  are P0 prohibitions; whether they are enforced structurally or deferred to a later
  layer should be an explicit decision (cf. CLAUDE.md §6 enforcement-layer preference).

The full grouped list of all 50 is in the generated report (§X1).

## Options (not a decision)

- **F1:** (a) change FR-L1 `modality` to `SHALL` with a `derivation_note` explaining
  the leading-`MAY`/binding-`SHALL NOT` split; or (b) keep `MAY` and record that
  requirement modality tracks the leading verb by convention. F1 touches a P0 safety
  requirement, so the edit is governed (must trace to source — the source text is
  unchanged, so this is a curation-fidelity fix, not a requirement change).
- **F2:** (a) restore the `**bold**` emphasis to match source byte-for-byte; or
  (b) adopt "strip markdown emphasis" as house style and note it once.
- **F3:** (a) add the missing elements/invariants (starting with a youth-safeguarding
  element and explicit FR-J enforcement points); (b) record the uncovered set as a
  scoped-for-later exemption per CLAUDE.md §12 (dated, owned, expiring); or (c) split:
  treat the HLD §19.1 deliverables (youth path) as in-scope gaps to close now and the
  rest as documented deferrals.

## Recommendation

None binding here. F1 and F2 are low-cost curation fixes an owner can approve
directly; F3 (specifically the youth-path deliverable gap) is the one that warrants
a deliberate scoping decision, because it is promised by the HLD and touches a named
adversary path.

**Owner:** Solution Architect (per CLAUDE.md footer, TBD).
**Needed by:** before the coverage report is cited as evidence in any gate or review,
and before FR-L1/FR-B3 are relied on by a generator or downstream consumer.

## Disposition (2026-07-24, by ADR-4)

- **F1 — applied.** FR-L1 `modality` MAY → SHALL with a `derivation_note`.
- **F2 — applied.** FR-B3 emphasis restored; house rule adopted (statements preserve
  source markdown verbatim); enforced by the gate's R4 check.
- **F3 — split.** Youth safeguarding path added as `EL-YOUTH` (traces FR-I1–FR-I5;
  coverage gap closed, 50 → 45 uncovered). Prohibitions FR-J1–J5/J7/J8 and the
  remaining ~38 uncovered requirements **deferred with rationale**, owned by Michel,
  reviewed at Phase One exit (M9). A youth-safeguarding invariant is left as a
  separate governed proposal.

See ADR-4 for the full decision, rationale, and deferral terms.

## Related

- Evidence: `generated/traceability/coverage-report.md` (regenerate via `tools/coverage_report.py`)
- Traces to: FR-L1, FR-B3, FR-I1–FR-I5, FR-J1–FR-J8; HLD §19.1, §7.1 (adversary A4)
- Prior findings: ADR-1 (authority_class type system), ADR-2 (empty requirements layer)
