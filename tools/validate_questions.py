#!/usr/bin/env python3
"""Validate the Open Questions register: schema + cross-reference integrity.

Checks:
 - every AQ-*.json validates against model/meta/question.schema.json (draft 2020-12)
 - relates_to targets resolve within the register and are reciprocal
 - affects targets resolve to existing model nodes (elements/invariants/requirements)
 - param_ref.requirement resolves to an existing requirement
 - closed nodes carry closed_by/closed; every derived_parameter carries param_ref
 - source coverage: all Q-1..17, SAD AQ-1..14, P1Q-1..12 are represented exactly once
"""
import json, glob, pathlib, sys, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
META = ROOT / "model" / "meta"
QDIR = ROOT / "model" / "questions"

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit(
        "ERROR: missing dependency 'jsonschema' (>=4.18).\n"
        "  Install it for this python3:  pip3 install --user -r tools/requirements.txt\n"
        "  (or: pip3 install --user 'jsonschema>=4.18')"
    )

def load(p): return json.loads(pathlib.Path(p).read_text())

schema = load(META / "question.schema.json")
V = Draft202012Validator(schema)

nodes = {load(p)["id"]: load(p) for p in glob.glob(str(QDIR / "AQ-*.json"))}
elements = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/elements/EL-*.json"))}
invariants = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/invariants/INV-*.json"))}
requirements = {pathlib.Path(p).stem for p in glob.glob(str(ROOT / "model/requirements/*.json"))}
model_nodes = elements | invariants | requirements

errors = []

for nid, n in nodes.items():
    for e in V.iter_errors(n):
        errors.append(f"[schema] {nid}: {e.message}")
    for r in n.get("relates_to", []):
        if r not in nodes:
            errors.append(f"[relates_to] {nid} -> unknown {r}")
        elif nid not in nodes[r].get("relates_to", []):
            errors.append(f"[relates_to] {nid} <-> {r} not reciprocal")
    for a in n.get("affects", []):
        if a not in model_nodes:
            errors.append(f"[affects] {nid} -> unresolved model node {a}")
    if n.get("kind") == "derived_parameter":
        req = n.get("param_ref", {}).get("requirement")
        if req and req not in requirements:
            errors.append(f"[param_ref] {nid} -> unknown requirement {req}")

# source coverage
seen = collections.Counter(n["source"]["source_ref"] for n in nodes.values())
expected = ([f"Q-{i}" for i in range(1, 18)] +
            [f"AQ-{i}" for i in range(1, 15)] +
            [f"P1Q-{i}" for i in range(1, 13)])
for s in expected:
    if seen.get(s, 0) != 1:
        errors.append(f"[coverage] source {s} represented {seen.get(s,0)} times (expected 1)")

# report
print("=" * 66)
print("CARE-Link Open Questions register validation")
print("=" * 66)
by_layer = collections.Counter(n["layer"] for n in nodes.values())
print(f"nodes: {len(nodes)}  by layer: {dict(by_layer)}")
print(f"named source items covered: {sum(seen[s] for s in expected)}/43")
deferred = sorted([nid for nid, n in nodes.items() if n.get("phase_scope")],
                  key=lambda x: int(x.split('-')[1]))
print("phase-scoped (deferred) nodes:")
for nid in deferred:
    print(f"  {nid} [{nodes[nid]['phase_scope']}] <- {nodes[nid]['source']['source_ref']}: {nodes[nid]['question'][:52]}...")
print("=" * 66)
if errors:
    print(f"FAILED with {len(errors)} issue(s):")
    for e in errors: print("  " + e)
    sys.exit(1)
print("PASSED: schema valid, relates_to reciprocal, affects/param_ref resolve, all 43 source items covered once.")
