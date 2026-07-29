---
id: ADR-11
title: Separate model validation from implementation and environment assurance
status: accepted
date: 2026-07-29
authors:
  - Codex — implementation agent
change_class: C2
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - evidence/implementation/index.json
  - evidence/environment/index.json
  - tools/evidence_registry.schema.json
  - tools/assurance_status.schema.json
  - tools/build_assurance_report.py
  - tools/gate.py
  - tools/build_traceability.py
  - generated/assurance
approvals: []
rollback_trigger: null
owner: Michel
needed_by: M9
exemption: null
---

# ADR-11 — Separate model validation from implementation and environment assurance

## Status

Accepted. This changes assurance reporting and evidence classification only. It does
not change a safety invariant, policy outcome, authority edge, or release approval.

## Context

The repository is an authoritative system model, not a runtime implementation. Its gate
validates source fidelity, schemas, authority types, traceability, generated drift, and
formal predicate fixtures. A single undifferentiated “gate passed” message could be
misread as evidence that components or deployed environments satisfy the model.

Generated predicate fixtures demonstrate that encoded predicates accept and reject the
expected structured cases. They do not demonstrate that an implementation calls the
predicate, enforces its decision, emits audit events in order, or obeys declared
network and authority boundaries.

Implementation and environment assurance require separately attributable,
version-bound evidence.

## Decision

Report five assurance layers independently:

1. `model_validation`
2. `predicate_conformance`
3. `implementation_conformance`
4. `environment_assurance`
5. `release_eligibility`

Use the closed statuses `pass`, `fail`, `not_assessed`, `evidence_missing`,
`not_applicable`, and `blocked`. `not_assessed` is neither pass nor fail: it states that
no sufficient evidence has been supplied.

Evidence strength is ordered and labeled:

- `model_structure`
- `predicate_fixture`
- `component_test`
- `runtime_harness`
- `environment_drill`
- `human_approval`

A lower evidence level never implies a higher one.

Implementation and environment evidence live in explicit registries under `evidence/`.
A passing implementation entry requires a versioned component inventory and
machine-readable component-test results for contracts, prohibitions, audit ordering,
and authority dependencies. A passing environment entry requires a deployment identity
and machine-readable network, fallback, kill-switch, and replay evidence.

Prose and ADR existence are not conformance evidence. Generated predicate fixtures
cannot be relabeled as component tests.

The generated assurance report records explicit unsupported claims. Unsupported means
that the claim has not been established; it does not assert an observed operational
failure.

The mechanically calculated release ceiling cannot exceed `demo_implementation` in
this version of the assurance model. Pilot and production criteria require separately
governed definitions and approvals and cannot be inferred.

The current result is:

- model validation: `pass`
- predicate conformance: `pass`
- implementation conformance: `not_assessed`
- environment assurance: `not_assessed`
- release ceiling: `demo_model_only`

## Enforcement layer

Evidence schemas, cross-evidence rules, release-ceiling calculation, generated report
schema, traceability labels, generated drift, and gate output are deterministic tooling
controls. They do not replace component tests, runtime harnesses, environment drills,
or human approvals.

## Consequences

### Positive

- A green model gate can no longer reasonably be read as production approval.
- Missing implementation and environment evidence is visible rather than silently
  treated as pass.
- Every invariant reports its strongest demonstrated evidence.
- Unsupported claims require attributable evidence before they can be removed.
- Stub policies, unbound bindings, and open invariant parameters remain visible.

### Negative / accepted trade-offs

- Future implementations and deployments must publish structured result artifacts.
- The assurance report executes model validators and predicate tests during generation,
  increasing regeneration time.
- Pilot and production remain mechanically unreachable until their approval criteria
  are separately governed.

### Neutral

- `not_assessed` does not block internal model validity.
- A failed registered component or environment test remains distinct from absent
  evidence.
- The Phase One safety restrictions remain unchanged.

## Alternatives considered and rejected

- **Keep one green/red gate status.** Rejected because it collapses materially different
  evidence levels.
- **Treat missing implementation evidence as failure.** Rejected because no runtime is
  in scope; absence is accurately represented as `not_assessed`.
- **Treat predicate fixtures as implementation tests.** Rejected because fixture
  evaluators do not exercise runtime components.
- **Infer approvals from accepted ADRs.** Rejected because an accepted rationale is not
  an attributable approval or conformance result.

## Verification

- Schemas validate evidence registries and generated assurance output.
- Mutation tests attempt unsupported implementation/environment passes and must fail.
- Tests prove prose and predicate fixtures cannot become component evidence.
- JSON and Markdown layer statuses must agree.
- Two generations must be byte-identical.
- Generated drift covers both assurance outputs.
- The gate prints all five layers and an explicit non-approval statement.

## Governance

- **Change class:** C2 — changes governance evidence and release reporting without
  changing safety decisions.
- **Approvals required:** Architect and Security review of evidence sufficiency rules.
- **Regenerability impact:** None.

## Related

- Refines: ADR-10
- Traces to: CLAUDE.md §0, §5, §6, §11; INV-1 through INV-16.
