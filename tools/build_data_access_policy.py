#!/usr/bin/env python3
"""Compile restricted policy data; never admit artifacts, issue grants or execute actions.

The existing policy schema's rule string holds a closed, versioned decision table.
Only typed equality, membership and Boolean combinators exist. No eval, imports,
attributes, calls or arbitrary paths are interpreted. Inputs are already-resolved
trusted facts, NOT the public access request. Runtime proof/admission/audit remain
separate obligations and are explicitly not established by this model fixture.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass

from jsonschema import Draft202012Validator

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROLES = (
    "participant",
    "worker",
    "supervisor",
    "operator",
    "governance",
    "auditor",
    "security",
    "hr",
    "management",
)
OPERATIONS = (
    "session.read",
    "session.write",
    "plan.read",
    "plan.write",
    "consent.grant",
    "data.export",
    "data.delete",
    "audit.read",
    "exposure.read",
)
BOOLEANS = (
    "actor_matches",
    "binding_matches",
    "fields_scoped",
    "youth_to_contacting_adult",
    "own_resource",
    "assigned",
    "jit_valid",
)
DOMAINS = {
    **{name: (False, True) for name in BOOLEANS},
    "roles": ROLES,
    "operation": OPERATIONS,
    "granularity": ("aggregate", "individual"),
    "assurance": ("AL0", "AL1", "AL2", "AL3"),
}
FACT_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": sorted(DOMAINS),
    "properties": {
        **{name: {"type": "boolean"} for name in BOOLEANS},
        **{
            name: {"type": "string", "enum": list(DOMAINS[name])}
            for name in ("operation", "granularity", "assurance")
        },
        "roles": {
            "type": "array",
            "uniqueItems": True,
            "maxItems": len(ROLES),
            "items": {"type": "string", "enum": list(ROLES)},
        },
    },
}
FACT_VALIDATOR = Draft202012Validator(FACT_SCHEMA)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate policy key")
        result[key] = value
    return result


def _decision(value):
    if (
        not isinstance(value, list)
        or len(value) != 2
        or value[0] not in ("DENY", "PERMIT")
        or not isinstance(value[1], str)
        or not re.fullmatch(r"access\.[a-z_]+", value[1])
        or (value[0] == "PERMIT" and value[1] != "access.permitted")
    ):
        raise ValueError("invalid decision")
    return tuple(value)


def _expression(value, consumed, depth=0):
    if depth > 16 or not isinstance(value, dict) or len(value) != 1:
        raise ValueError("invalid predicate")
    operator, arguments = next(iter(value.items()))
    if operator in ("all", "any"):
        if not isinstance(arguments, list) or not 1 <= len(arguments) <= 32:
            raise ValueError("invalid Boolean operands")
        return operator, tuple(
            _expression(item, consumed, depth + 1) for item in arguments
        )
    if operator == "not":
        return operator, _expression(arguments, consumed, depth + 1)
    if (
        operator not in ("eq", "in", "intersects")
        or not isinstance(arguments, list)
        or len(arguments) != 2
    ):
        raise ValueError("unknown predicate")
    name, expected = arguments
    if not isinstance(name, str) or name not in DOMAINS:
        raise ValueError("unknown fact")
    if (name == "roles") != (operator == "intersects"):
        raise ValueError("predicate type mismatch")
    values = expected if operator in ("in", "intersects") else [expected]
    if not isinstance(values, list) or not values:
        raise ValueError("empty or invalid predicate values")
    for item in values:
        if not any(
            type(item) is type(allowed) and item == allowed for allowed in DOMAINS[name]
        ):
            raise ValueError("invalid typed value")
    consumed.add(name)
    return operator, name, tuple(values)


@dataclass(frozen=True)
class Program:
    rules: tuple
    otherwise: tuple


def compile_policy(node: dict) -> Program:
    if (
        node.get("id") != "PL-DATA-ACCESS"
        or node.get("content_class") != "stub"
        or node.get("fail_mode") != "fail_closed"
        or node.get("status") != "active"
        or node.get("decision_values") != ["PERMIT", "DENY"]
    ):
        raise ValueError("policy scope is not the approved stub")
    try:
        raw = node["rule"]
        if not isinstance(raw, str) or len(raw.encode()) > 65536:
            raise ValueError("invalid bounded rule")
        source = json.loads(raw, object_pairs_hook=_unique_object)
        if (
            set(source) != {"language", "rules", "otherwise"}
            or source["language"] != "ordered-predicates.v1"
            or not isinstance(source["rules"], list)
            or not 1 <= len(source["rules"]) <= 64
            or source["otherwise"] != ["DENY", "access.denied"]
        ):
            raise ValueError("invalid program")
        consumed, rules = set(), []
        for rule in source["rules"]:
            if not isinstance(rule, dict) or set(rule) != {"when", "decision"}:
                raise ValueError("invalid decision rule")
            rules.append(
                (_expression(rule["when"], consumed), _decision(rule["decision"]))
            )
        names = [item["name"] for item in node["inputs"]]
        if (
            len(names) != len(set(names))
            or set(names) != set(DOMAINS)
            or consumed != set(names)
        ):
            raise ValueError("missing, unknown or unconsumed inputs")
        return Program(tuple(rules), _decision(source["otherwise"]))
    except (KeyError, TypeError, RecursionError, json.JSONDecodeError) as error:
        raise ValueError("malformed policy") from error


def _matches(expression, facts):
    operator = expression[0]
    if operator == "all":
        return all(_matches(item, facts) for item in expression[1])
    if operator == "any":
        return any(_matches(item, facts) for item in expression[1])
    if operator == "not":
        return not _matches(expression[1], facts)
    _, name, values = expression
    if operator == "intersects":
        return bool(set(facts[name]) & set(values))
    return facts[name] in values


def evaluate(program: Program, facts: dict) -> tuple[str, str]:
    if not FACT_VALIDATOR.is_valid(facts):
        return "DENY", "access.invalid_inputs"
    for expression, decision in program.rules:
        if _matches(expression, facts):
            return decision
    return program.otherwise


def inventory(root: pathlib.Path) -> dict:
    path = "model/policies/PL-DATA-ACCESS.json"
    node = json.loads((root / path).read_text())
    compile_policy(node)
    inputs = [
        path,
        "tools/build_data_access_policy.py",
        "tools/tests/test_data_access_policy.py",
        "model/contracts/access_request.v1.json",
        "model/contracts/access_response.v1.json",
        "model/elements/EL-PDP.json",
        "docs/source/HLD-P1-v0.1.md",
    ]
    invariants = ["INV-7", "INV-15", "INV-16"]
    requirements = ["FR-H2", "FR-H3", "FR-G5", "FR-I2"]
    inputs += [f"model/invariants/{name}.json" for name in invariants]
    inputs += [f"model/requirements/{name}.json" for name in requirements]
    return {
        "schema_version": "1.0.0",
        "policy_id": node["id"],
        "content_class": "stub",
        "environment": "demo",
        "population": "synthetic",
        "release_ceiling": "DEMO_MODEL_ONLY",
        "evidence_level": "model_predicate",
        "runtime_activation_authorized": False,
        "implementation_conformance": "not_assessed",
        "environment_assurance": "not_assessed",
        "signed_artifact_admission": "not_assessed",
        "request_contract": node["contract_ref"],
        "response_contract": "access_response.v1",
        "inputs": node["inputs"],
        "fact_schema": FACT_SCHEMA,
        "program": json.loads(node["rule"]),
        "input_hashes": {
            name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            for name in sorted(inputs)
        },
        "traceability": {
            "requirements": requirements,
            "invariants": invariants,
            "test_binding": "tools/tests/test_data_access_policy.py",
            "scope": "Partial access predicates only; no whole-invariant assurance upgrade.",
        },
        "unverified": [
            "Signed approved policy admission, current identity/assignment/assurance and different-person JIT evidence",
            "Acknowledged canonical audit before any runtime result; no event is emitted by this offline generator",
            "Separate unchanged consent/disclosure/data-plane gates, request/result correlation and revalidation",
            "INV-7 explicit linking and proof acquisition; INV-15 downstream audited enforcement",
            "INV-16 youth tagging accuracy and discreet-help availability; legal/disclosure basis remains unbound",
            "No credentials, new signing authority, live activation, new authority edge or P4 closure",
        ],
    }


def render(value: dict) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode()


def main() -> int:
    output = ROOT / "generated/policies"
    value = inventory(ROOT)
    output.mkdir(parents=True, exist_ok=True)
    (output / "PL-DATA-ACCESS.candidate.json").write_bytes(render(value))
    print(
        "PL-DATA-ACCESS: deterministic stub candidate; unsigned, no activation or runtime assurance"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
