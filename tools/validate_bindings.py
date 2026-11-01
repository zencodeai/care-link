#!/usr/bin/env python3
"""Validate the bindings layer + enforce AGENTS.md §4 ("technology stays in bindings").

Two jobs:
  1. Validate every model/bindings/*.json against model/meta/binding.schema.json, and
     check `binds` resolve to model nodes and `decision_ref` resolve to open questions.
  2. THE §4 GUARD: scan the technology-free design layers (requirements, invariants,
     elements, contracts, data, policies) for framework/cloud/library/product names and
     FAIL if any appear. `model/bindings/`, `model/questions/` (records tech decisions),
     and `model/meta/` are out of scope.

Generic protocols/standards/formats (mtls, tls, http, json, oidc, kms, worm, cdn, sbom)
are NOT technology names in the §4 sense and are allowed.
"""
import json, glob, pathlib, sys, re

from passive_profiles import ProfileError, inventory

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

# ---- 1. binding nodes ----
schema = load(ROOT / "model/meta/binding.schema.json")
V = Draft202012Validator(schema)
bindings = {load(p)["id"]: load(p) for p in glob.glob(str(ROOT / "model/bindings/*.json"))}

model_ids = set()
for layer in ("requirements", "invariants", "elements", "data", "policies"):
    for p in glob.glob(str(ROOT / f"model/{layer}/*.json")):
        d = load(p)
        if "id" in d:                       # skip index.json and any non-node file
            model_ids.add(d["id"])
q_src = {load(p)["source"]["source_ref"] for p in glob.glob(str(ROOT / "model/questions/AQ-*.json"))}

errors = []
for bid, b in bindings.items():
    for e in V.iter_errors(b):
        errors.append(f"[schema] {bid}: {e.message}")
    for ref in b["binds"]:
        if ref not in model_ids:
            errors.append(f"[xref] {bid}.binds -> unknown model node {ref}")
    for qr in b["decision_ref"]:
        if qr not in q_src:
            errors.append(f"[xref] {bid}.decision_ref -> unknown question {qr}")

# Optional demo profiles are transport bindings, not permission to invent an
# authority edge. Validate semantic ownership, identities, paths and rendering.
try:
    inventory(ROOT)
except (ProfileError, ValueError) as error:
    errors.append(f"[deployment_profiles] {error}")

# ---- 2. §4 guard: no technology names in the design layers ----
DENY = [
    "kubernetes", "k8s", "spiffe", "spire", "istio", "linkerd", "envoy", "consul",
    "opa", "rego", "cedar", "postgres", "postgresql", "mysql", "mariadb", "sqlite",
    "redis", "mongodb", "cassandra", "kafka", "rabbitmq", "nginx", "terraform",
    "pulumi", "ansible", "docker", "podman", "aws", "gcp", "azure", "dynamodb",
    "bigquery", "snowflake", "golang",
]
DENY_RE = re.compile(r"\b(" + "|".join(map(re.escape, DENY)) + r")\b", re.IGNORECASE)
leaks = []
for layer in ("requirements", "invariants", "elements", "contracts", "data", "policies"):
    for p in sorted(glob.glob(str(ROOT / f"model/{layer}/*.json"))):
        for term in set(m.group(1).lower() for m in DENY_RE.finditer(pathlib.Path(p).read_text())):
            leaks.append(f"{pathlib.Path(p).relative_to(ROOT)}: '{term}'")
for lk in leaks:
    errors.append(f"[§4] technology name outside model/bindings/: {lk}")

# ---- report ----
unbound = sorted(b for b in bindings if bindings[b]["binding_state"] == "unbound")
print("=" * 60)
print("BINDINGS + §4 GUARD")
print("=" * 60)
print(f"bindings: {len(bindings)} ({len(unbound)} unbound, gated on their P1Q decisions)")
print(f"§4 guard: scanned design layers; {len(leaks)} technology-name leak(s)")
if errors:
    print(f"FAILED with {len(errors)} issue(s):")
    for e in errors:
        print("  " + e)
    sys.exit(1)
print("PASSED: bindings valid + refs resolve; design layers are technology-free (§4).")
