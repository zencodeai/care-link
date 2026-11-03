#!/usr/bin/env python3
"""Validate the data layer: schema + cross-reference integrity.

Checks every model/data/*.json against model/meta/data_class.schema.json, plus:
  - invariants_touched resolve to existing invariants
  - contract_ref resolves to an existing contract
  - retention.open == True implies a duration of null and at least one question_ref
  - the INV-10 prohibited-field floor is present on the triage-feature class
"""
import json, glob, pathlib, sys
from contract_schemas import type_schema, closed_shape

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

schema = load(ROOT / "model/meta/data_class.schema.json")
V = Draft202012Validator(schema)
data = {load(p)["id"]: load(p) for p in glob.glob(str(ROOT / "model/data/*.json"))}
invariants = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/invariants/INV-*.json"))}
contracts = {load(p)["id"] for p in glob.glob(str(ROOT / "model/contracts/*.json"))}
question_sources = {load(p)["source"]["source_ref"]
                    for p in glob.glob(str(ROOT / "model/questions/AQ-*.json"))}

INV10_FLOOR = {"criminal_history", "immigration_status", "police_contact_history"}
errors = []

for did, d in data.items():
    for e in V.iter_errors(d):
        errors.append(f"[schema] {did}: {e.message}")
    for inv in d.get("invariants_touched", []):
        if inv not in invariants:
            errors.append(f"[xref] {did}.invariants_touched -> unknown {inv}")
    cr = d.get("contract_ref")
    if cr and cr not in contracts:
        errors.append(f"[xref] {did}.contract_ref -> unknown contract {cr}")
    r = d["retention"]
    if r["open"] and r.get("duration") is not None:
        errors.append(f"[retention] {did}: open==true but a duration is set ({r['duration']!r})")
    if r["open"] and not r.get("question_refs"):
        errors.append(f"[retention] {did}: open retention must cite the question(s) that would close it (§12)")
    for ref in r.get("question_refs", []):
        if ref not in question_sources:
            errors.append(f"[retention] {did}: unresolved source question {ref}")
    if did != "DC-DIRECTORY-RECORD" and d.get("population") != "synthetic":
        errors.append(f"[phase-one] {did}: person data must be synthetic")
    elif did == "DC-DIRECTORY-RECORD" and d.get("population") not in {"synthetic", "n/a"}:
        errors.append(f"[phase-one] {did}: reference data must be synthetic or n/a")
    names = [attribute["name"] for attribute in d.get("attributes", [])]
    if len(names) != len(set(names)):
        errors.append(f"[attributes] {did}: duplicate attribute names")
    forbidden = set(names) & set(d.get("prohibited_fields", []))
    if forbidden:
        errors.append(f"[prohibited] {did}: prohibited attributes {sorted(forbidden)}")

# INV-10 floor: the triage-feature class must carry the prohibited set (a floor, not a ceiling)
tf = data.get("DC-TRIAGE-FEATURES")
if tf is None:
    errors.append("[INV-10] no data class carries INV-10 (triage prohibited-field floor missing)")
elif not INV10_FLOOR.issubset(set(tf.get("prohibited_fields", []))):
    missing = INV10_FLOOR - set(tf.get("prohibited_fields", []))
    errors.append(f"[INV-10] {tf['id']} prohibited_fields missing the floor: {sorted(missing)}")
if tf is not None:
    for attribute in tf.get("attributes", []):
        try:
            shape = type_schema(attribute.get("type", "any"))
        except ValueError as error:
            errors.append(f"[INV-10] {error}")
            continue
        if not closed_shape(shape):
            errors.append(f"[INV-10] {attribute['name']}: open or untyped nested features cannot prove exclusion")

print("=" * 60)
print("DATA LAYER VALIDATION")
print("=" * 60)
print(f"data classes: {len(data)}  ({', '.join(sorted(data))})")
if errors:
    print(f"FAILED with {len(errors)} issue(s):")
    for e in errors:
        print("  " + e)
    sys.exit(1)
print("PASSED: schema valid, invariants/contracts resolve, open retention cited, INV-10 floor present.")
