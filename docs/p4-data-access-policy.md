# P4 data-access policy: reproducible model candidate

PL-DATA-ACCESS is a governed, synthetic/demo/stub-only addition approved in ADR-15.
It preserves the reviewed existing predicate's outcomes. It does not select a policy
engine or change BND-POLICY-ENGINE's unbound state. No runtime policy is activated.

## Reproduce

From the authoritative model checkout, use an isolated interpreter with the locked
dependencies in `tools/requirements.txt` installed:

```bash
python3 tools/tests/test_data_access_policy.py
python3 tools/regenerate.py
python3 tools/gate.py
python3 -m unittest discover -s tools/tests
python3 tools/check_generated.py
```

The generator creates `generated/policies/PL-DATA-ACCESS.candidate.json`. Never edit
it. It contains the source decision table, closed fact schema, source hashes,
traceability, unsigned/not-assessed markers and explicit residuals. Changed source
rules require their governed disposition before regeneration. The existing policy
meta-schema is unchanged: the normative rule string contains versioned, restricted
decision-table data, not executable code.

Optional cross-repository translation campaign, using the product's existing
isolated interpreter and explicit product root:

```bash
/Users/main/Workspace/projects/care-link-prod/services/p4/.venv/bin/python \
  tools/check_data_access_parity.py \
  --product-root /Users/main/Workspace/projects/care-link-prod
```

This imports only the existing typed product predicate and creates synthetic
in-memory values. It does not start a service, access secrets/stores or change any
host/VM configuration. The output reports case count and exact input hashes. Match
the reference predicate hash against ADR-15 before treating the campaign as evidence
for the reviewed translation. It is optional because model CI must not depend on an
unreviewed sibling checkout or the product interpreter.

## Meaning and remaining obligations

The table consumes normalized facts from trusted resolvers. Neither client roles,
an `AL3` string nor a caller-supplied `jit_valid: true` constitutes evidence. Missing,
unknown or ill-typed facts deny; the public access contracts are unchanged. The
kernel is deliberately not a public request processor or admitted live PDP.

PERMIT is only an intermediate access disposition. Current signed-policy admission,
identity, assignment, proof and different-person JIT evidence, canonical acknowledged
audit, authenticated request/result correlation, current expiry/revocation, separate
consent/disclosure and data-plane filtering remain mandatory downstream bindings.
The contacting-adult youth disclosure basis stays unbound/deny. No actual different-
person human approval is inferred from synthetic fixture actors.

The tests cover the access portions of INV-7/15/16 and deterministic replay. They do
not prove full linking/assurance acquisition, youth-tag accuracy, discreet-help
availability, runtime audit ordering or deployed network/IAM enforcement. The model's
existing invariant participation and assurance statuses remain unchanged. The C3
permission is model-work scope, not signing authority, credential issuance, live
activation, independent governance attestation or P4 closure. All P4 findings and
DEMO_MODEL_ONLY remain.
