#!/usr/bin/env python3
"""Run every indexed generated invariant test and report residual harness status."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TEST_ROOT = ROOT / "generated" / "tests" / "invariants"


def validate_index(root: pathlib.Path = ROOT) -> tuple[list[dict], list[str]]:
    test_root = root / "generated" / "tests" / "invariants"
    index_path = test_root / "index.json"
    if not index_path.is_file():
        return [], ["generated invariant index is missing"]
    index = json.loads(index_path.read_text())
    entries = index.get("invariants", [])
    errors: list[str] = []
    model_ids = {
        json.loads(path.read_text())["id"]
        for path in (root / "model" / "invariants").glob("INV-*.json")
    }
    entry_ids = [entry.get("invariant") for entry in entries]
    if len(entry_ids) != len(set(entry_ids)):
        errors.append("generated invariant index contains duplicate entries")
    if set(entry_ids) != model_ids:
        errors.append(
            f"generated invariant index mismatch: missing={sorted(model_ids - set(entry_ids))}, "
            f"extra={sorted(set(entry_ids) - model_ids)}"
        )
    expected_dirs = set(entry_ids)
    actual_dirs = {path.name for path in test_root.glob("INV-*") if path.is_dir()}
    if actual_dirs != expected_dirs:
        errors.append(
            f"generated invariant directories mismatch: "
            f"missing={sorted(expected_dirs - actual_dirs)}, "
            f"unexpected={sorted(actual_dirs - expected_dirs)}"
        )
    for entry in entries:
        iid = entry["invariant"]
        manifest_path = test_root / iid / "manifest.json"
        if not manifest_path.is_file():
            errors.append(f"{iid}: manifest is missing")
            continue
        manifest = json.loads(manifest_path.read_text())
        if manifest != entry:
            errors.append(f"{iid}: manifest differs from index entry")
        executable = entry.get("test_program") is not None
        if entry.get("expressibility") == "fully_expressible" and not executable:
            errors.append(f"{iid}: fully expressible invariant has no executable test")
        if executable:
            test_path = root / entry["test_program"]
            fixture_path = root / entry["fixtures"]
            if not test_path.is_file():
                errors.append(f"{iid}: test program is missing: {entry['test_program']}")
            if not fixture_path.is_file():
                errors.append(f"{iid}: fixture file is missing: {entry['fixtures']}")
            if entry.get("positive_cases", 0) < 1 or entry.get("negative_cases", 0) < 1:
                errors.append(f"{iid}: executable coverage requires positive and negative cases")
        elif not entry.get("residual_claim"):
            errors.append(f"{iid}: harness-only entry must state the unproven residual")
    return entries, errors


def run(root: pathlib.Path = ROOT) -> tuple[list[str], list[str]]:
    entries, errors = validate_index(root)
    output: list[str] = []
    if errors:
        return output, errors
    for entry in entries:
        iid = entry["invariant"]
        if entry["test_program"] is None:
            parameters = ", ".join(entry["open_parameters"]) or "none"
            output.append(
                f"[HARNESS REQUIRED] {iid} — {entry['coverage']}; "
                f"open parameters: {parameters}"
            )
            continue
        environment = os.environ.copy()
        environment["PYTHONDONTWRITEBYTECODE"] = "1"
        result = subprocess.run(
            [sys.executable, str(root / entry["test_program"])],
            cwd=root,
            capture_output=True,
            text=True,
            env=environment,
        )
        if result.returncode:
            errors.append(f"{iid}: generated test failed\n{result.stdout}{result.stderr}")
        else:
            output.append(f"[PASS] {result.stdout.strip()}")
        if entry.get("coverage") != "full_executable_predicate":
            output.append(f"[HARNESS REQUIRED] {iid} — executable core only; residual remains unproven")
    return output, errors


def main() -> int:
    output, errors = run()
    for line in output:
        print(line)
    if errors:
        print(f"INVARIANT TESTS FAILED — {len(errors)} issue(s):")
        for error in errors:
            print(f"  {error}")
        return 1
    passed = sum(line.startswith("[PASS]") for line in output)
    harness = sum(line.startswith("[HARNESS REQUIRED]") for line in output)
    print(f"INVARIANT TESTS PASSED — {passed} executable; {harness} harness/residual")
    return 0


if __name__ == "__main__":
    sys.exit(main())
