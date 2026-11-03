---
id: ADR-13
title: Propose structural model completion and retain unresolved source conflicts
status: proposed
date: 2026-11-03
authors:
  - Codex — implementation agent
change_class: C3
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/meta
  - model/elements/EL-YOUTH.json
  - model/invariants/INV-5.json
  - model/questions
approvals: []
rollback_trigger: Any accepted successor weakens the safety floor, adds an unreviewed feature or Z2 route, or mislabels unassessed evidence as passing.
owner: Solution Architect
needed_by: Before consuming the model for implementation
exemption: null
---

# ADR-13 — Proposed structural model completion

## Status

Proposed, not applied to `model/meta/`. AGENTS.md §2 explicitly says structural
meta-schema changes are "propose, don't apply." Concrete proposed schemas are in
`decisions/proposals/ADR-13/`; they are not live model schemas and do not establish
runtime or production approval. No existing ADR is rewritten or question closed.

## Structural proposal

1. **Elements:** add required `regenerable`, plus conditional named owner/reason for
   a false value, and an explicit `data_dependencies` field for passive nodes.
   Do not guess flags for the 37 existing nodes. Each assignment needs a reviewed
   deletion/rebuild/conformance case or named human-maintained ownership.
2. **Contracts:** add required `minor_version` and an embedded normative
   `payload_schema`. Preserve major-version ids and old contract files; reference
   exact versions at each consumer. Any tightening that rejects previously valid
   payloads gets a new major contract. Populate complete nested schemas in new
   versions, not by silently reinterpreting existing indicative strings.
3. **Data:** add explicit `contract_mapping` from domain attribute names to wire
   fields. Candidate mappings include audit `timestamp -> occurred_at` and
   `session_reference -> session_ref`; consent `subject -> subject_ref`,
   `actor -> granted_by`, `timestamp -> granted_at`, `expiry -> expires_at`, and
   `revocation -> revoked_at`. Validate both ends and required-field coverage.
4. **Artifact inventory:** a closed manifest records artifact identity, digest,
   content class, population, and kind. Every deployment artifact must be listed;
   missing/unknown classifications deny promotion. Static crisis content is
   explicitly distinguished, never stubbed, and never made dependent on runtime
   validation or a control-plane kill. Keep all current policy content stub.

Each proposed field needs a live consumer before adoption (AGENTS.md §8): registry
validation and rebuild evidence for regenerability; graph/network generation for
passive dependencies; schema/client/conformance generation for payloads; mapping
conformance for data; manifest completeness and promotion validation for artifacts.
The proposal schemas alone do not satisfy that adoption condition.

## Conflicting-sources: inference egress (INV-5)

- HLD §5.2 and §14.1: Z2 can call only the broker.
- HLD §7.6: model inference has a dedicated, separately audited exception path.
- INV-5's current formal string contains both statements, while its executable
  graph core permits only the broker.
- AGENTS.md §3 and §5 prohibit adding a Z2 capability without a governed decision.

State: **conflicting-sources**. No winner is silently selected. The currently
enforced graph remains broker-only. Candidate: broker-mediated inference, subject
to an explicit architecture decision covering prompt handling, taint, identity,
audit, and Canadian processing. Direct Z2 inference must not be enabled by a
binding alone. Any adoption requires C3 review and a source-owner disposition.

## Youth entry and safe mode

EL-YOUTH is an enforcer with no declared runtime caller. Adding broker -> youth
would create a forbidden enforcer -> enforcer edge. Proposed alternatives are
flattening the youth mediation into the broker or specifying a reviewed decision
boundary; neither a new authority class nor a new Z2 route is invented here.

HLD §12.7 requires ungated human requests to survive safe mode, while the current
request path traverses components controlled by the kill switch. A versioned
safe-mode operation contract must specify which operations remain available and
prove them with kill/availability exercises. Do not infer that a control edge
necessarily means process shutdown, or remove a safety control to make it work.

## Question namespaces and accountable decisions

Keep model AQ ids stable. Resolve source references with document-qualified aliases
(`FRS:Q-3`, `SAD:AQ-3`, `HLD:P1Q-4`), never bare-model/source namespace guessing.
The generated question-reference view provides these aliases without renumbering.

AQ-44 through AQ-53 have no owner or deadline in their sources. Candidate review
roles are Product/Evaluation (AQ-44), Clinical Safety (AQ-45/46/48/50), Equity +
Clinical Safety (AQ-47), Operations (AQ-49), Privacy (AQ-51), Clinical Safety +
Operations (AQ-52), and Architecture + Operations (AQ-53). These are proposals,
not assignments. The approving owner must set the needed-by phase; no dates,
clinical thresholds, retention periods, or capacity values are invented.

## Verification and adoption

The current model gate must remain green while these proposals are unadopted.
Proposed schemas get schema-validity checks and negative fixture tests. Adoption
requires a separate recorded decision, data migration, live validators/generators,
negative conformance cases, deterministic regeneration, and downstream consumers
updated by version. All deployment-specific choices remain in care-link-prod.
