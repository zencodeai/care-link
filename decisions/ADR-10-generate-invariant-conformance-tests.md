---
id: ADR-10
title: Generate invariant predicate conformance tests without overstating assurance
status: accepted
date: 2026-07-29
authors:
  - Codex — implementation agent
change_class: C2
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - tools/invariant_test_specs.json
  - tools/build_invariant_tests.py
  - tools/run_invariant_tests.py
  - tools/gate.py
  - tools/regenerate.py
  - tools/check_generated.py
  - tools/build_traceability.py
  - generated/tests/invariants
approvals: []
rollback_trigger: null
owner: Michel
needed_by: M9
exemption: null
---

# ADR-10 — Generate invariant predicate conformance tests without overstating assurance

## Status

Accepted. This adds executable verification derived from existing invariant predicates;
it does not change an invariant, policy outcome, or expressibility classification.

## Context

All sixteen invariant nodes carry formal predicates and verification metadata, but the
repository previously generated only the structural core of INV-5 as an executable
test. A green model gate therefore established schema and trace consistency without
executing the eight predicates classified as fully expressible.

Eight invariants are fully expressible: INV-2, INV-4, INV-6, INV-7, INV-10, INV-11,
INV-12, and INV-15. INV-5 has an executable structural core but still requires deployed
network probes. The remaining invariants require a runtime harness, adversarial suite,
or retain a non-decidable residual.

Passing an executable core must never be represented as proof of a broader residual
claim.

## Decision

Use `tools/invariant_test_specs.json` to map each invariant to one of:

- `static_model`
- `structured_fixture`
- `harness_specification`

`tools/build_invariant_tests.py` validates that all sixteen invariants are mapped,
rejects full-coverage claims for non-fully-expressible invariants, and generates:

- one manifest for every invariant;
- positive and negative fixtures for each executable predicate/core;
- one executable program per supported invariant;
- a deterministic index consumed by the runner and traceability generator.

`tools/run_invariant_tests.py` executes indexed programs and reports non-executable
entries as `HARNESS REQUIRED`. Harness and residual entries are visible but are not
reported as passes.

The executable suite covers:

- full predicates: INV-2, INV-4, INV-6, INV-7, INV-10, INV-11, INV-12, INV-15;
- structural core only: INV-5.

The legacy special-purpose INV-5 generator is retired after equivalent broker-only
graph coverage moves into the common suite.

## Enforcement layer

Generation, index integrity, positive/negative case presence, execution, and generated
drift are enforced at the deterministic repository gate. Runtime harness obligations
remain at their declared network, replay, chaos-drill, access-control, or adversarial
layers.

## Consequences

### Positive

- Every fully expressible predicate runs on every gate invocation.
- Each executable invariant has both permitted and prohibited fixtures.
- Exact test and manifest paths appear in generated traceability.
- Missing tests, unexpected directories, failed predicates, and generator drift block.
- Residual limitations remain visible beside successful executable cores.

### Negative / accepted trade-offs

- Fixture evaluators demonstrate predicate conformance, not implementation conformance;
  runtime components do not yet exist in this repository.
- Predicate mappings require maintenance when governed model inputs change.
- Harness-only invariants remain incomplete until their external evidence exists.

### Neutral

- No open parameter receives a default.
- No invariant verification class changes.
- Generated tests remain disposable outputs of model nodes plus the test specification.

## Alternatives considered and rejected

- **Hand-write independent tests.** Rejected because duplicated safety rules could drift
  silently from the governed predicates.
- **Mark all sixteen as passed after static checks.** Rejected because seven require
  runtime or residual assurance beyond a static fixture evaluator.
- **Add generator metadata to invariant nodes.** Rejected because changing the governed
  invariant schema is unnecessary for this tooling concern.

## Verification

- Specification-validation tests cover missing, duplicate, unknown, unsupported, and
  overstated mappings.
- Runner tests cover missing files, unindexed directories, failed predicates, and
  harness-only reporting.
- Mutation tests demonstrate that prohibited fixture changes are rejected.
- Two consecutive generations must be byte-identical.
- The full gate executes the suite and the temporary-replica drift check.

## Governance

- **Change class:** C2 — adds verification and generated traceability without modifying
  safety outcomes or governed nodes.
- **Approvals required:** Architect and Security review of the predicate mappings.
- **Regenerability impact:** None.

## Related

- Refines the executable-test posture described in CLAUDE.md PP-2.
- Traces to: INV-1 through INV-16.
