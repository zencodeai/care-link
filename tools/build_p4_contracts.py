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

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTRACTS = tuple(
    f"{area}_{direction}.v1"
    for area in ("session", "access", "assertion", "rights")
    for direction in ("request", "response")
)
PASSIVE = ("EL-EDGE-BFF", "EL-EDGE-SGW", "EL-STORES", "EL-LEDGER")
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

    inputs = [f"model/contracts/{cid}.json" for cid in CONTRACTS]
    inputs += ["model/bindings/BND-P4-LOCAL.json"]
    inputs += [f"model/elements/{eid}.json" for eid in (*PASSIVE, "EL-BROKER")]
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
        "binding": load("model/bindings/BND-P4-LOCAL.json"),
        "passive_elements": [load(f"model/elements/{eid}.json") for eid in PASSIVE],
        "broker_consumes": load("model/elements/EL-BROKER.json")["consumes"],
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
    for cid, contract in value["contracts"].items():
        (output / f"{cid}.surface.schema.json").write_bytes(render(surface_schema(contract)))
    print("P4: 8 contract field surfaces + binding prerequisite inventory; no activation or conformance claim")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
