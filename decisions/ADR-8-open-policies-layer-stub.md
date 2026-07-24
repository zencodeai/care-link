---
id: ADR-8
title: Open model/policies/ with stub content (governed, C3)
status: accepted
date: 2026-07-24
authors:
  - Michel
change_class: C3            # policies are governed (§5); triage/consent/disclosure/tool-permissions are C3 (§10.1)
supersedes: []
superseded_by: null
closes_aq: []
affected_artifacts:
  - model/meta/policy.schema.json
  - model/policies/
  - tools/validate_policies.py
  - tools/gate.py
approvals: []
rollback_trigger: null
exemption: null
owner: Michel
needed_by: n/a (accepted)
---

# ADR-8 — Open `model/policies/` with stub content (governed, C3)

**Status:** ACCEPTED (2026-07-24). Authorised by the owner. This is a governed change
(§5); it is recorded here as required.

## Context

`model/policies/` was empty. The PDP sub-modules (HLD §6.3) — triage commitment,
confidence/escalation, consent, disclosure, tool authorization — existed only as
element behaviour with no policy nodes. Opening the layer is a §5 stop-and-ask change.

## Decision

Add a `policy` meta-schema and five stub policy nodes that **document the decision
shape** of each PDP sub-module without changing any decision outcome:

- `PL-TRIAGE` (C3, Clinical Safety Lead) — enforces INV-10; tierset-stub-0.1.
- `PL-ESCALATION` (C3, Clinical Safety Committee) — FR-F2 triggers; thresholds open.
- `PL-CONSENT` (C3, Privacy Officer) — enforces INV-2; the specified exact-match rule.
- `PL-DISCLOSURE` (C3, Legal + Privacy) — enforces INV-16; legal-stub-0.1.
- `PL-TOOL-AUTH` (C3, Security + Architect) — enforces INV-4; the specified allow-list rule.

## Safety constraints honoured

- **All stub (§1.4).** Every policy carries `content_class: stub` with a `stub_note`.
  `validate_policies.py` hard-fails any non-stub policy, and INV-12 keeps stub artefacts
  out of production — so opening this layer cannot promote anything above `demo`.
- **No invented values (§12).** Triage tiers, the confidence threshold, complexity/
  duration limits, and jurisdiction/youth disclosure rules stay open, each citing the
  question that would close it (Q-3, Q-5, Q-6, Q-12).
- **No decision-outcome change (§5).** The specified deterministic rules (consent,
  tool authorization) are documented as-is from the HLD; nothing is re-decided.

## Verification

`tools/validate_policies.py` (wired into the gate) checks schema, cross-references, and
a **reciprocity** rule: each invariant a policy enforces must have at least one of the
policy's evaluating elements among the invariant's participants. This caught a real
error on first run — `PL-TRIAGE` claimed INV-10 via `EL-PDP`, but INV-10 is enforced by
the triage feature-schema contract (`EL-TRIAGE-SCHEMA`); corrected. Gate green.

## Related

- `CLAUDE.md` §5 (governed), §1.4 (stub principle), §12 (no invented values); HLD §6.3, §10.1
- INV-2, INV-4, INV-10, INV-12, INV-16; `model/meta/policy.schema.json`
