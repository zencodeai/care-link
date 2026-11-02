#!/usr/bin/env python3
"""Render P4 normative field surfaces, not policy or deployment authorization.

Types in the authoritative contracts are indicative. These schemas deliberately
only check field names, required fields, primitive shapes and explicit enum values.
Nested objects, operation-dependent constraints, trusted proofs, correlation,
authorization, audit-before-result, durability and transport require separately
bound implementation tests. A surface-schema pass is never full conformance.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTRACTS = tuple(
    f"{area}_{direction}.v1"
    for area in ("session", "access", "assertion", "rights")
    for direction in ("request", "response")
)
PASSIVE = ("EL-EDGE-BFF", "EL-EDGE-SGW", "EL-STORES", "EL-LEDGER")
INTERNAL_CONTRACTS = ("continuation_lookup_request.v1", "continuation_lookup_response.v1")
PREPARATION_REVISION = "0de4f78a42c4610ef5dbf019bf288c03d909c77a"
PREPARATION_HASHES = {
    "EL-BROKER": "28ca597e354562723fb8b1df20e62fa1584ebe486f12700281a3ca7ca2883c98",
    "EL-CONT": "7ae33a73b0176a831667f6e9d496a93b7f141b77015aea0c29695ea7c1997954",
}


def preparation_node(root: pathlib.Path, element_id: str) -> dict:
    """Read an immutable reviewed predecessor, never the current working tree."""
    if element_id not in PREPARATION_HASHES:
        raise ValueError("unreviewed predecessor element")
    try:
        raw = subprocess.check_output(
            ["git", "-C", str(root), "cat-file", "blob",
             f"{PREPARATION_REVISION}:model/elements/{element_id}.json"],
            stderr=subprocess.PIPE,
        )
    except (OSError, subprocess.CalledProcessError) as error:
        raise ValueError("reviewed predecessor unavailable; full Git history required") from error
    if hashlib.sha256(raw).hexdigest() != PREPARATION_HASHES[element_id]:
        raise ValueError("reviewed predecessor hash mismatch")
    return json.loads(raw)


def validate_continuation_edge(root: pathlib.Path, nodes: dict) -> None:
    """Guard ADR-16's exact model delta; this does not authorize transport."""
    expected = preparation_node(root, "EL-BROKER")
    expected["consumes"].append("EL-CONT")
    if nodes.get("EL-BROKER") != expected:
        raise ValueError("broker differs from the exact approved edge delta")
    if nodes.get("EL-CONT") != preparation_node(root, "EL-CONT"):
        raise ValueError("continuation authority or observer edge changed")
    if nodes.get("EL-AUDIT", {}).get("authority_class") != "observer":
        raise ValueError("audit must remain an observer")
    z2 = {key for key, node in nodes.items() if node.get("zone") == "Z2"}
    if z2 != {"EL-ASM", "EL-PRE", "EL-RT"} or any(
        nodes[key].get("authority_class") != "proposer"
        or nodes[key].get("consumes") != ["EL-BROKER"] for key in z2
    ):
        raise ValueError("Z2 remains broker-only proposers")
    fallbacks = {key for key, node in nodes.items()
                 if node.get("authority_class") == "fallback"}
    if fallbacks != {"EL-STATIC"} or any(nodes[key].get("consumes") for key in fallbacks):
        raise ValueError("fallback remains independent")
    if any(fallbacks.intersection(node.get("consumes", [])) for node in nodes.values()
           if node.get("authority_class") == "control"):
        raise ValueError("control cannot reach fallback")
PRIMITIVES = {
    "uuid": {"type": "string", "pattern": "^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"},
    "opaque-string": {"type": "string", "minLength": 1},
    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
    "iso8601": {"type": "string", "format": "date-time"},
    "array<string>": {"type": "array", "items": {"type": "string", "minLength": 1}},
    "array<object>": {"type": "array", "items": {"type": "object"}},
    "object": {"type": "object"},
}


def surface_schema(contract: dict) -> dict:
    properties = {}
    for field in contract["fields"]:
        kind, name = field["type"], field["name"]
        if name in properties:
            raise ValueError(f"duplicate field: {name}")
        if kind.startswith("enum{") and kind.endswith("}"):
            values = kind[5:-1].split(",")
            if not all(values) or len(values) != len(set(values)):
                raise ValueError("invalid enum")
            value = {"type": "string", "enum": values}
        elif kind in PRIMITIVES:
            value = PRIMITIVES[kind]
        else:
            raise ValueError(f"unconsumed type: {kind}")
        properties[name] = value
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"https://care-link/contracts/surfaces/{contract['id']}",
        "description": "Field-surface check only; not complete contract or runtime conformance.",
        "type": "object",
        "additionalProperties": False,
        "properties": properties,
        "required": [field["name"] for field in contract["fields"] if field["required"]],
    }


def surface_fixture(contract: dict) -> dict:
    """Syntactic fixture only. Not an authorized request or valid semantic result."""
    samples = {
        "uuid": "00000000-0000-4000-8000-000000000001",
        "opaque-string": "synthetic-fixture",
        "sha256": "0" * 64,
        "iso8601": "2026-11-01T12:00:00Z",
        "array<string>": ["synthetic-field"],
        "array<object>": [],
        "object": {},
    }
    return {
        field["name"]: field["type"][5:-1].split(",")[0]
        if field["type"].startswith("enum{") else samples[field["type"]]
        for field in contract["fields"] if field["required"]
    }


def inventory(root: pathlib.Path) -> dict:
    def load(relative):
        return json.loads((root / relative).read_text())

    inputs = [f"model/contracts/{cid}.json" for cid in CONTRACTS + INTERNAL_CONTRACTS]
    inputs += ["model/bindings/BND-P4-LOCAL.json"]
    nodes = {value["id"]: value for value in (
        json.loads(path.read_bytes()) for path in sorted((root / "model/elements").glob("*.json"))
    )}
    validate_continuation_edge(root, nodes)
    inputs += [f"model/elements/{eid}.json" for eid in nodes]
    inputs += ["tools/build_p4_contracts.py", "tools/tests/test_broker_continuation_edge.py",
               "decisions/ADR-16-approved-broker-continuation-edge.md"]
    inputs += ["tools/tests/test_continuation_lookup_contracts.py",
               "decisions/ADR-17-private-continuation-lookup-contracts.md"]
    return {
        "schema_version": "1.0.0",
        "content_class": "stub",
        "environment": "demo",
        "population": "synthetic",
        "evidence_level": "model_structure",
        "runtime_activation_authorized": False,
        "implementation_conformance": "not_assessed",
        "environment_assurance": "not_assessed",
        "contracts": {cid: load(f"model/contracts/{cid}.json") for cid in CONTRACTS},
        "internal_contracts": {cid: load(f"model/contracts/{cid}.json") for cid in INTERNAL_CONTRACTS},
        "binding": load("model/bindings/BND-P4-LOCAL.json"),
        "passive_elements": [load(f"model/elements/{eid}.json") for eid in PASSIVE],
        "broker_consumes": load("model/elements/EL-BROKER.json")["consumes"],
        "authority_edge_review": {
            "scope": "approved_model_edge_only_not_live_transport",
            "edge": {"source": "EL-BROKER", "target": "EL-CONT"},
            "decision_ref": "decisions/ADR-16-approved-broker-continuation-edge.md",
            "predecessor_revision": PREPARATION_REVISION,
            "predecessor_broker_sha256": PREPARATION_HASHES["EL-BROKER"],
            "test_binding": "tools/tests/test_broker_continuation_edge.py",
        },
        "input_hashes": {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in sorted(inputs)},
        "unverified": [
            "Operation-specific and nested request/response validation and actual wire adapters",
            "Trusted admission, proof, role/assignment/JIT and correlation verification",
            "Audit acknowledgement ordering, store atomicity, encryption, restart and erasure evidence",
            "Explicit passive transport-path generation, disposition dependencies and live enforcement",
            "Exact artifact qualification and approved operational lifetime/retention/governance profile",
        ],
    }


def render(value: dict) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def main() -> int:
    value = inventory(ROOT)
    output = ROOT / "generated" / "contracts" / "p4"
    output.mkdir(parents=True, exist_ok=True)
    (output / "inventory.json").write_bytes(render(value))
    for cid, contract in {**value["contracts"], **value["internal_contracts"]}.items():
        (output / f"{cid}.surface.schema.json").write_bytes(render(surface_schema(contract)))
    print("P4: 8 public + 2 private contract field surfaces; no activation or conformance claim")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
