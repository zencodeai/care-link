#!/usr/bin/env python3
"""Validate the CARE-Link registry: schema conformance + cross-reference integrity."""
import json, glob, pathlib, sys, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
META = ROOT / "model" / "meta"
ELEM = ROOT / "model" / "elements"
INV = ROOT / "model" / "invariants"

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit(
        "ERROR: missing dependency 'jsonschema' (>=4.18).\n"
        "  Install it for this python3:  pip3 install --user -r tools/requirements.txt\n"
        "  (or: pip3 install --user 'jsonschema>=4.18')"
    )

def load(p): return json.loads(pathlib.Path(p).read_text())

elem_schema = load(META / "element.schema.json")
inv_schema = load(META / "invariant.schema.json")
elements = {load(p)["id"]: load(p) for p in glob.glob(str(ELEM / "*.json"))}
invariants = {load(p)["id"]: load(p) for p in glob.glob(str(INV / "INV-*.json"))}

errors = []

# 1. schema validation
ev = Draft202012Validator(elem_schema)
iv = Draft202012Validator(inv_schema)
for eid, e in elements.items():
    for err in ev.iter_errors(e):
        errors.append(f"[schema] element {eid}: {err.message}")
for iid, i in invariants.items():
    for err in iv.iter_errors(i):
        errors.append(f"[schema] invariant {iid}: {err.message}")

# 2. all 16 invariants present
expected = {f"INV-{n}" for n in range(1, 17)}
missing = expected - set(invariants)
if missing:
    errors.append(f"[coverage] missing invariants: {sorted(missing)}")

# 3. invariant -> element references resolve, and are reciprocal
for iid, i in invariants.items():
    for el in i["participating_elements"]:
        if el not in elements:
            errors.append(f"[xref] {iid} references unknown element {el}")
        elif iid not in elements[el].get("enforces", []):
            errors.append(f"[reciprocity] {iid} lists {el} but {el}.enforces omits {iid}")

# 4. element -> invariant references resolve reciprocally
for eid, e in elements.items():
    for iid in e.get("enforces", []):
        if iid not in invariants:
            errors.append(f"[xref] element {eid} enforces unknown invariant {iid}")
        elif eid not in invariants[iid]["participating_elements"]:
            errors.append(f"[reciprocity] {eid} enforces {iid} but {iid} omits {eid}")

# 5. every element referenced by role_in_enforcement key is in enforces
for eid, e in elements.items():
    for iid in e.get("role_in_enforcement", {}):
        if iid not in e.get("enforces", []):
            errors.append(f"[consistency] {eid} has role_in_enforcement[{iid}] but does not list it in enforces")

# 6. flagged flag consistent with class
for iid, i in invariants.items():
    ex = i["expressibility"]
    flagged_expected = ex["class"] != "fully_expressible"
    if ex["flagged"] != flagged_expected:
        errors.append(f"[flag] {iid} class={ex['class']} but flagged={ex['flagged']}")
    if ex["flagged"] and not ex.get("residual_control"):
        errors.append(f"[flag] {iid} is flagged but has no residual_control")

# ---- report ----
print("=" * 70)
print("CARE-Link registry validation")
print("=" * 70)
print(f"elements:   {len(elements)}")
print(f"invariants: {len(invariants)} (expected {len(expected)})")
flagged = sorted([iid for iid, i in invariants.items() if i['expressibility']['flagged']],
                 key=lambda x: int(x.split('-')[1]))
print(f"\nExpressibility summary:")
by_class = collections.Counter(i['expressibility']['class'] for i in invariants.values())
for c, n in by_class.items():
    print(f"  {c}: {n}")
print(f"\nFLAGGED (not a single executable predicate): {flagged}")
for iid in flagged:
    print(f"  {iid}: {invariants[iid]['expressibility']['class']}")

# orphan elements (enforce nothing) -- informational, not an error
orphans = [eid for eid, e in elements.items() if not e.get("enforces")]
print(f"\nSupporting elements enforcing no invariant (informational): {sorted(orphans)}")

print("\n" + "=" * 70)
if errors:
    print(f"FAILED with {len(errors)} issue(s):")
    for e in errors:
        print("  " + e)
    sys.exit(1)
else:
    print(f"PASSED: schema valid, all {len(expected)} invariants present, all cross-references reciprocal.")
