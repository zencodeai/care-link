"""Reference payload shapes derived from existing contracts' indicative types.

These are model-fixture validators, not implementation conformance evidence.
Untyped nested values remain untyped; their missing semantics are not invented.
"""
from __future__ import annotations

import json
import pathlib

from jsonschema import Draft202012Validator, FormatChecker


def type_schema(expression: str) -> dict:
    if expression.endswith("|null"):
        return {"anyOf": [type_schema(expression[:-5]), {"type": "null"}]}
    if expression.startswith("enum(") and expression.endswith(")"):
        return {"enum": expression[5:-1].split("|")}
    if expression.startswith("array<") and expression.endswith(">"):
        return {"type": "array", "items": type_schema(expression[6:-1])}
    if expression.startswith("object{") or expression.startswith("{"):
        fields = expression[expression.index("{") + 1:-1].split(",")
        properties, required, alternatives = {}, [], []
        for field in filter(None, fields):
            choices = field.split("|")
            properties.update({name: {} for name in choices})
            if len(choices) == 1:
                required.append(field)
            else:
                alternatives.append({"oneOf": [{"required": [name]} for name in choices]})
        result = {"type": "object", "properties": properties,
                  "required": required, "additionalProperties": False}
        if alternatives:
            result["allOf"] = alternatives
        # HLD §13.1's context examples attach provenance to sourced facts,
        # whereas system/user items may omit it. Do not require a provenance
        # record on every item merely because the indicative shorthand lists it.
        if "content|content_ref" in fields and "provenance" in required:
            required.remove("provenance")
            result.setdefault("allOf", []).append({
                "if": {"properties": {"label": {"const": "sourced"}}, "required": ["label"]},
                "then": {"required": ["provenance"]}})
        return result
    if expression == "uuid":
        return {"type": "string", "format": "uuid"}
    if expression == "iso8601":
        return {"type": "string", "format": "date-time"}
    if expression == "sha256":
        return {"type": "string", "pattern": "^(sha256:)?[a-f0-9]{64}$"}
    if expression in {"string", "opaque-string", "opaque-id", "ref"}:
        return {"type": "string"}
    if expression in {"object", "integer", "number", "array"}:
        return {"type": expression}
    if expression == "bool":
        return {"type": "boolean"}
    if expression == "any":
        return {}
    raise ValueError(f"unsupported indicative contract type: {expression}")


def payload_schema(contract: dict) -> dict:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$comment": "Reference fixture shape only. Unspecified nested types remain unconstrained; complete normative contracts are proposed in ADR-13.",
        "title": contract["id"] + " reference payload shape",
        "type": "object",
        "properties": {field["name"]: type_schema(field["type"])
                       for field in contract["fields"]},
        "required": [field["name"] for field in contract["fields"] if field["required"]],
        "additionalProperties": False,
    }


def closed_shape(schema: dict) -> bool:
    """A triage shape cannot hide feature names in arbitrary objects or values."""
    if not schema:
        return False
    if "anyOf" in schema:
        return all(closed_shape(branch) for branch in schema["anyOf"])
    if schema.get("type") == "object":
        return (schema.get("additionalProperties") is False
                and all(closed_shape(value) for value in schema.get("properties", {}).values()))
    if schema.get("type") == "array":
        return closed_shape(schema.get("items", {}))
    return schema.get("type") in {"string", "integer", "number", "boolean", "null"} or "enum" in schema


def validate_payload(contract: dict, payload: dict) -> list[str]:
    return [f"{error.json_path}: {error.message}"
            for error in Draft202012Validator(
                payload_schema(contract), format_checker=FormatChecker()).iter_errors(payload)]


def generate(root: pathlib.Path, out: pathlib.Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for path in sorted((root / "model" / "contracts").glob("*.json")):
        contract = json.loads(path.read_text())
        schema = payload_schema(contract)
        (out / f"{contract['id']}.schema.json").write_text(json.dumps(schema, indent=2) + "\n")


if __name__ == "__main__":
    root = pathlib.Path(__file__).resolve().parent.parent
    generate(root, root / "generated" / "contracts")
