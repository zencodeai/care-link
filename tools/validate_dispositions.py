#!/usr/bin/env python3
"""Validate explicit dispositions for requirements not realized by the model."""
from __future__ import annotations

import collections
import json
import pathlib
import re
import sys

try:
    from jsonschema import Draft202012Validator
except ImportError:
    sys.exit(
        "ERROR: missing dependency 'jsonschema' (>=4.18).\n"
        "  Install it for this python3: pip3 install --user -r tools/requirements.txt"
    )

ROOT = pathlib.Path(__file__).resolve().parent.parent
UNREALIZED = {
    "deferred",
    "out_of_scope_phase_one",
    "process_control",
    "blocked_by_open_question",
    "missing_model_element",
    "source_conflict",
}

def validate(root: pathlib.Path = ROOT) -> tuple[list[str], dict[str, int]]:
    registry_path = root / "decisions" / "coverage-dispositions.json"
    schema_path = root / "decisions" / "coverage-dispositions.schema.json"
    registry = json.loads(registry_path.read_text())
    schema = json.loads(schema_path.read_text())
    errors = [
        f"[schema] {error.json_path}: {error.message}"
        for error in Draft202012Validator(schema).iter_errors(registry)
    ]
    decision_ref = registry.get("decision_ref")
    decision_matches = [
        path
        for path in (root / "decisions").glob(f"{decision_ref}-*.md")
        if re.search(rf"^id:\s*{re.escape(str(decision_ref))}\s*$",
                     path.read_text(), re.MULTILINE)
    ]
    if decision_ref and not decision_matches:
        errors.append(f"[decision] {decision_ref} does not resolve to an ADR file")

    def nodes(folder: str, pattern: str) -> dict[str, dict]:
        result = {}
        for path in (root / "model" / folder).glob(pattern):
            node = json.loads(path.read_text())
            if "id" in node:
                result[node["id"]] = node
        return result

    requirements = nodes("requirements", "*.json")
    elements = nodes("elements", "EL-*.json")
    invariants = nodes("invariants", "INV-*.json")
    questions = nodes("questions", "AQ-*.json")
    realized = {
        rid
        for rid in requirements
        if any(rid in node.get("traces_to", []) for node in elements.values())
        or any(rid in node.get("traces_to", []) for node in invariants.values())
    }
    records = registry.get("dispositions", [])
    ids = [record.get("requirement_id") for record in records]
    duplicates = sorted(rid for rid, count in collections.Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"[duplicate] requirements have multiple dispositions: {duplicates}")

    by_id = {record.get("requirement_id"): record for record in records}
    for rid, record in by_id.items():
        if rid not in requirements:
            errors.append(f"[requirement] unknown requirement: {rid}")
            continue
        disposition = record.get("disposition")
        question_refs = record.get("question_refs", [])
        if disposition == "realized_missing_trace" and rid not in realized:
            errors.append(f"[state] {rid}: realized_missing_trace but no model trace exists")
        if disposition in UNREALIZED and rid in realized:
            errors.append(f"[state] {rid}: {disposition} but the requirement is now realized")
        if disposition == "blocked_by_open_question" and not question_refs:
            errors.append(f"[question] {rid}: blocked disposition requires question_refs")
        for qid in question_refs:
            question = questions.get(qid)
            if question is None:
                errors.append(f"[question] {rid}: unknown question {qid}")
            elif question.get("status") != "open":
                errors.append(f"[question] {rid}: {qid} is not open")
            elif rid not in question.get("affects", []):
                errors.append(f"[question] {rid}: {qid} does not declare that it affects {rid}")

    unexplained = sorted(set(requirements) - realized - set(ids))
    if unexplained:
        errors.append(f"[coverage] unexplained unrealized requirements: {unexplained}")

    stale = sorted(set(ids) - set(requirements))
    if stale:
        errors.append(f"[coverage] dispositions reference missing requirements: {stale}")

    counts = collections.Counter(record.get("disposition", "invalid") for record in records)
    counts["realized"] = len(realized)
    counts["unexplained"] = len(unexplained)
    return errors, dict(counts)


def main() -> int:
    errors, counts = validate()
    print("=" * 60)
    print("REQUIREMENT COVERAGE DISPOSITIONS")
    print("=" * 60)
    print(" | ".join(f"{key}: {value}" for key, value in sorted(counts.items())))
    if errors:
        print(f"FAILED with {len(errors)} issue(s):")
        for error in errors:
            print(f"  {error}")
        return 1
    print("PASSED: every unrealized requirement has one valid, evidence-bearing disposition.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
