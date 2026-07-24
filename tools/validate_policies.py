#!/usr/bin/env python3
"""Validate the (governed) policy layer: schema + cross-reference + governance checks.

Checks every model/policies/*.json against model/meta/policy.schema.json, plus:
  - enforces_invariants / evaluated_by / data_classes / contract_ref resolve
  - open_parameters.question_refs resolve to open-question source ids
  - reciprocity: for each invariant a policy enforces, at least one of its evaluating
    elements participates in that invariant (policy is wired into the enforcement graph)
  - Phase One safety: every policy is content_class == stub (INV-12 keeps stubs out of
    production) — a non-stub policy is a hard failure here until a review gate exists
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

schema = load(ROOT / "model/meta/policy.schema.json")
V = Draft202012Validator(schema)
pol = {load(p)["id"]: load(p) for p in glob.glob(str(ROOT / "model/policies/*.json"))}
inv = {load(p)["id"]: load(p) for p in glob.glob(str(ROOT / "model/invariants/INV-*.json"))}
elements = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/elements/EL-*.json"))}
data = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/data/DC-*.json"))}
contracts = {load(p)["id"] for p in glob.glob(str(ROOT / "model/contracts/*.json"))}
q_src = {load(p)["source"]["source_ref"] for p in glob.glob(str(ROOT / "model/questions/AQ-*.json"))}

errors = []
for pid, p in pol.items():
    for e in V.iter_errors(p):
        errors.append(f"[schema] {pid}: {e.message}")
    for iid in p.get("enforces_invariants", []):
        if iid not in inv:
            errors.append(f"[xref] {pid}.enforces_invariants -> unknown {iid}")
    for el in p["evaluated_by"]:
        if el not in elements:
            errors.append(f"[xref] {pid}.evaluated_by -> unknown element {el}")
    for dc in p.get("data_classes", []):
        if dc not in data:
            errors.append(f"[xref] {pid}.data_classes -> unknown {dc}")
    cr = p.get("contract_ref")
    if cr and cr not in contracts:
        errors.append(f"[xref] {pid}.contract_ref -> unknown contract {cr}")
    for op in p.get("open_parameters", []):
        for qr in op.get("question_refs", []):
            if qr not in q_src:
                errors.append(f"[xref] {pid}.open_parameters -> unknown question {qr}")
    # reciprocity into the enforcement graph
    for iid in p.get("enforces_invariants", []):
        if iid in inv:
            parts = set(inv[iid]["participating_elements"])
            if not (set(p["evaluated_by"]) & parts):
                errors.append(f"[reciprocity] {pid} enforces {iid} but none of its "
                              f"evaluated_by {p['evaluated_by']} participate in {iid}")
    # Phase One: stub only
    if p["content_class"] != "stub":
        errors.append(f"[phase-one] {pid} content_class={p['content_class']!r}; Phase One "
                      f"policies must be stub until a review gate exists (INV-12)")

print("=" * 60)
print("POLICY LAYER VALIDATION  (governed, §5)")
print("=" * 60)
print(f"policies: {len(pol)}  ({', '.join(sorted(pol))})")
if errors:
    print(f"FAILED with {len(errors)} issue(s):")
    for e in errors:
        print("  " + e)
    sys.exit(1)
print("PASSED: schema valid, refs resolve, reciprocal with the enforcement graph, all stub.")
