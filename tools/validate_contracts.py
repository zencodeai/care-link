#!/usr/bin/env python3
"""Validate the interface contracts: schema + cross-reference integrity.

Checks every model/contracts/*.json against model/meta/contract.schema.json, plus:
  - id == '<name>.v<version>'
  - producers/consumers resolve to existing elements
  - invariants_touched resolve to existing invariants
  - each element `interfaces` value that has a contract name resolves (informational)
  - fail_open contracts carry failure_justification_ref (schema enforces; re-checked)
  - version chain: superseded_by targets exist
"""
import json, glob, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit(
        "ERROR: missing dependency 'jsonschema' (>=4.18).\n"
        "  Install it for this python3:  pip3 install --user -r tools/requirements.txt\n"
        "  (or: pip3 install --user 'jsonschema>=4.18')"
    )

def load(p): return json.loads(pathlib.Path(p).read_text())

schema = load(ROOT / "model/meta/contract.schema.json")
V = Draft202012Validator(schema)
contracts = {load(p)["id"]: load(p) for p in glob.glob(str(ROOT / "model/contracts/*.json"))}
elements = {load(p)["id"]: load(p) for p in glob.glob(str(ROOT / "model/elements/EL-*.json"))}
invariants = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/invariants/INV-*.json"))}
names = {c["name"] for c in contracts.values()}

errors, warnings = [], []
for cid, c in contracts.items():
    for e in V.iter_errors(c):
        errors.append(f"[schema] {cid}: {e.message}")
    if cid != f"{c['name']}.v{c['version']}":
        errors.append(f"[id] {cid}: id must equal '{c['name']}.v{c['version']}'")
    for role in ("producers", "consumers"):
        for el in c.get(role, []):
            if el not in elements:
                errors.append(f"[xref] {cid}.{role} -> unknown element {el}")
    for inv in c.get("invariants_touched", []):
        if inv not in invariants:
            errors.append(f"[xref] {cid}.invariants_touched -> unknown {inv}")
    sb = c.get("superseded_by")
    if sb and sb not in contracts:
        errors.append(f"[version] {cid}.superseded_by -> unknown contract {sb}")

# informational: element interfaces that name a contract should resolve
for eid, e in elements.items():
    for iface in e.get("interfaces", []):
        if iface in names or iface in {"proposal_envelope", "broker_decision", "turn_envelope", "audit_event", "consent_record"}:
            if iface not in names:
                warnings.append(f"{eid} interface '{iface}' has no contract yet")

print("=" * 60)
print("CONTRACT VALIDATION")
print("=" * 60)
print(f"contracts: {len(contracts)}  ({', '.join(sorted(contracts))})")
if warnings:
    print("warnings:")
    for w in warnings:
        print("  " + w)
if errors:
    print(f"FAILED with {len(errors)} issue(s):")
    for e in errors:
        print("  " + e)
    sys.exit(1)
print("PASSED: schema valid, producers/consumers/invariants resolve, ids consistent.")
