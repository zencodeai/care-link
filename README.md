# CARE-Link — System Model

This repository holds the **authoritative system model** for CARE-Link, an agentic
mental-health crisis-response system (Phase One control-plane prototype). The model is
the product: code, infrastructure, tests and diagrams are *generated from* it, and if a
generated artefact disagrees with the model, the model is right and the artefact is
regenerated.

This README is the human onboarding guide. **`AGENTS.md` is the authoritative working
agreement** — read it before changing anything; where the two differ, `AGENTS.md` wins.

> **Status:** Draft. Phase One is a control-plane prototype — **not** approved for build
> against real users, real crisis data, or real emergency interfaces. All person-related
> data is synthetic. The single exception is the static crisis-path service, which
> carries real Canadian crisis-line contacts. No machine-initiated emergency contact
> exists — not disabled, absent. See `AGENTS.md` §0.

## Layout

| Path | Holds | Authored / Generated |
|---|---|---|
| `docs/source/` | Upstream FRS / SAD / HLD (precedence: FRS → SAD → HLD) | **Read-only source** |
| `model/meta/` | JSON Schemas for the model itself (element, invariant, requirement, question, contract, data_class, policy, binding) | Hand-authored (governed) |
| `model/requirements/` | 114 requirement nodes (92 FR + 22 NFR), traced to source | Derived + curated |
| `model/invariants/` | INV-1…INV-16 — the safety floor, each with a formal predicate + tests | Governed |
| `model/elements/` | 37 architectural elements, authority-typed with `consumes` edges | Hand-authored |
| `model/contracts/` | 6 interface contracts, including the closed Phase One triage placeholder | Hand-authored |
| `model/data/` | 10 data classes (FRS §8): sensitivity, purpose, retention, prohibited fields | Hand-authored |
| `model/questions/` | 53-node Open Questions register (Q / AQ / P1Q + parameters) | Hand-authored |
| `model/policies/` | 5 PDP policy nodes (triage, escalation, consent, disclosure, tool-auth) — governed, stub content (§1.4) | Hand-authored (governed) |
| `model/bindings/` | 8 technology bindings, unbound until P1Q-1/2/3 close (the only technology-aware layer, §4) | Hand-authored |
| `evidence/` | Version-bound implementation and environment evidence registries (currently `not_assessed`) | Hand-authored evidence index |
| `decisions/` | ADRs and change-class records (append-only) + templates | Append-only |
| `tools/` | Generators, validators, the gate | Hand-authored |
| `generated/` | Machine-only outputs (coverage, traceability, diagrams, invariant tests, operations log) | **Generated — never hand-edit** |

## The type system

Every element carries a **`plane`** (architectural layer, SAD §4), a **`zone`** (trust
zone Z0–Z6, HLD §5), an **`enforcement_class`** (how strongly it enforces, per the §6
preference order: absent capability > network/IAM > deterministic service > application
code > prompt), and — where it is authority-bearing — an **`authority_class`**.

`authority_class` is the load-bearing type (`AGENTS.md` §3): a closed set of 8 —
`proposer`, `enforcer` (enforcement point / PEP), `disposer` (decision point),
`sourced_truth`, `human_authority`, `fallback`, `control`, `observer`. Each element's
`consumes` list declares its directed authority edges, and the **legal edge graph is the
typecheck**: an architecture that violates it is an error, not a warning
(`tools/validate_authority.py`). See the rendered graph in
`generated/diagrams/README.md`.

## Invariants (the safety floor)

`model/invariants/INV-1…INV-16` encode the properties the system exists to hold — no
machine-initiated emergency contact (INV-1), consent-gated actions require a ledger
record (INV-2), Z2 reaches only the broker (INV-5), one audit event before every result
(INV-6), and so on. Each node carries a **formal predicate**, an **expressibility**
classification (fully expressible / with-harness / partially — the flagged ones note the
residual a predicate can't decide), its **participating elements**, its **requirement
trace**, and its **verification** method. INV-1…15 are verbatim from HLD §14.1; INV-16
(youth non-disclosure) was added by the source owner per `decisions/ADR-6`.

Invariants and policies are **governed** (`AGENTS.md` §5): adding, removing, weakening,
or narrowing one is a stop-and-ask change.

## Governance

Changes are classified **C0–C3** (HLD §10.2); C3 touches triage logic, thresholds,
consent, disclosure, emergency workflow, tool permissions, or triage features. Decisions
and findings live in `decisions/` as append-only ADRs (11 so far), using the templates in
that folder. Open questions stay visible in `model/questions/` with a "needed by" phase;
closing one requires a decision record, not an edit.

**Source authority:** requirements/invariants derive from `docs/source/`. The upstream
docs are read-only to everyone except their named owner; a source change (e.g. adding an
invariant) is an owner-authorised, recorded event.

## Tooling and the gate

A single command decides releasability: **`.venv/bin/python tools/gate.py`** runs every validator,
the coverage audit, all generated invariant predicate tests, and a side-effect-free
regeneration in a temporary replica. It exits non-zero on any hard failure or
generated-file drift.

The result is deliberately layered. A passing **model gate** establishes model validity
and generated predicate-fixture conformance only. It does not establish implementation
safety, deployed-environment assurance, pilot eligibility, production readiness, or
approval for real users. The current implementation and environment layers are
`not_assessed`, and the mechanically supported release ceiling is `demo_model_only`.

| Tool | Role |
|---|---|
| `validate_registry.py` | Element/invariant schema + reciprocal cross-references |
| `validate_questions.py` | Open-questions register |
| `validate_authority.py` | §3 authority-graph typecheck (legal edges) |
| `validate_contracts.py` | Interface contracts |
| `contract_schemas.py` | Generates reference payload shapes from indicative contract types; complete normative schemas remain proposed in ADR-13 |
| `validate_data.py` | Data classes (incl. the INV-10 prohibited-field floor) |
| `validate_policies.py` | Policy nodes (schema + policy↔invariant reciprocity) |
| `validate_bindings.py` | Bindings + the §4 technology-free guard (no tech names outside `model/bindings/`) |
| `validate_dispositions.py` | Requirement-disposition schema, references, and realization-state consistency |
| `build_invariant_tests.py` | Generates manifests for all 16 invariants and executable predicate/core tests where supported |
| `run_invariant_tests.py` | Runs the indexed generated suite and reports harness/residual obligations separately |
| `build_assurance_report.py` | Separates model, predicate, component, environment, and release evidence into explicit statuses |
| `coverage_report.py` | Source-vs-model consistency, realization coverage, and unexplained-requirement gate |
| `build_registry.py` / `build_questions.py` / `extract_nfr_requirements.py` | Historical extraction/bootstrap tools; do not run over curated model nodes |
| `build_question_map.py` | Document-qualified source-question aliases preserving stable model IDs |
| `build_diagrams.py` / `build_traceability.py` | Generated views (diagrams, traceability matrix) |
| `operations_digest.py` | Renders `git log` into `generated/traceability/operations-log.md` |
| `regenerate.py` | Explicitly refreshes every artifact under `generated/` |
| `check_generated.py` | Rebuilds in a temporary replica and reports missing, unexpected, or modified artifacts without changing the working tree |

A **pre-commit hook** (`.githooks/pre-commit`) runs the read-only gate and blocks the
commit on any hard failure, stale generated view, or failed tooling unit test. Bootstrap
the pinned local environment and enable the hook once per clone:

```bash
./tools/setup-local.sh
```

Continuous integration uses the same locked dependencies, model gate, and tooling unit
suite on supported Python versions; local hooks are a fast feedback layer, not the
sole enforcement mechanism.

## Generated views (regenerable, never hand-edited)

- `generated/traceability/coverage-report.md` — source-vs-model consistency + coverage.
- `generated/traceability/traceability-matrix.md` — requirement → invariant → element →
  contract → data → test, both directions.
- `generated/diagrams/README.md` — authority graph, zones, and planes as rendered mermaid
  with explanations.
- `generated/tests/invariants/` — per-invariant manifests, fixtures, and executable
  predicate/core tests. A passing core does not discharge a declared runtime harness
  or residual claim.
- `generated/assurance/` — machine-readable and human-readable assurance status,
  release ceiling, evidence levels, constraints, and explicit unsupported claims.
- `generated/contracts/` — reference payload shapes; indicative types are not a
  substitute for the complete normative contracts proposed in ADR-13.
- `generated/traceability/question-references.json` — document-qualified aliases
  and visibly unassigned parameter decisions.
- `generated/traceability/operations-log.md` — model change history (derived from git).

## The working loop (making a change)

1. **Read the source and the spec node** you're changing; changes to `model/` must trace
   to a source change.
2. **Edit the model** (or its generator) — never a file in `generated/`.
3. **Regenerate**: run `.venv/bin/python tools/regenerate.py` after changing model inputs or
   generators, and before every commit — the model is authoritative, artefacts are
   regenerated explicitly and the operations log remains one commit behind HEAD.
4. **Run the gate**: `.venv/bin/python tools/gate.py` must be green.
5. **Commit host-side.** The sandbox can't write git history, so commits are made on the
   host with the agent recorded as `Co-authored-by` (`AGENTS.md` §15). The pre-commit
   hook re-runs the side-effect-free gate.

Governed changes (C1–C3) additionally carry their rationale as an ADR in `decisions/`.

## Where to start

- `AGENTS.md` — the working agreement (safety position, prime directive, type system,
  governed changes, working loop). **Read this first.**
- `docs/source/` — the three source documents, in precedence order.
- `generated/diagrams/README.md` — the architecture at a glance.
- `generated/traceability/traceability-matrix.md` — what enforces what.

_This guide is a snapshot; for live counts and coverage see the generated views above._

The whole-model review remediation is recorded in ADR-12. Structural schema proposals,
the inference-egress source conflict, youth entry routing, safe-mode operation contracts,
and proposed parameter ownership remain visible in ADR-13. The core triage placeholder
accepts no situation-factor fields until a separately reviewed feature contract exists.
