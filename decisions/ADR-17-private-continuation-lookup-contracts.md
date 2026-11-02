# ADR-17 — Approved private continuation lookup contracts

Date: 2026-11-02. Change class: C2. Status: accepted for model and conformance
implementation only. Owner: product owner / authoritative-model architect.

The product owner explicitly answered **“Approve scoped private lookup contracts”**
to the scoped request for two private broker/continuation contracts, generators
and conformance implementation. The reviewed proposal is
`care-link-prod/docs/p4-internal-continuation-contract-proposal.md`, SHA-256
`a247f700b8ebd86aff069958f1f6ba06de87fa835d5c814d2675aad517b7b1be`.

ADR-16 approved EL-BROKER consuming EL-CONT but explicitly did not extend the
public session producer grant. Add continuation_lookup_request.v1 and
continuation_lookup_response.v1 instead: broker-originated, trusted current
actor/session/deployment-bound assurance resolution, strictly correlated and
audited before any consequential result. RESOLVED is not PERMIT or a lease.
All success fields are absent on failure. Existing session/proof bounds apply;
no new timing default is selected. The snapshot does not establish distributed
revocation fencing. Public contracts, nodes and their consumes lists stay intact.

The return value does not create a reverse authority edge. No model schema,
invariant, policy, authority class, proposer/Z2 capability, public producer grant,
credential, signing authority, live network binding, retention or fallback
change is approved. No activation or P4-close waiver is included.

Tests bind both field surfaces, required/scope/unknown-field rejection, exact
producers, deterministic generation and the preserved graph. Nested semantics,
trusted producer/proof verification, correlation, clock bounds and audit ordering
require the separately bound product implementation suite. Model surface tests
alone cannot establish implementation or environment conformance.
