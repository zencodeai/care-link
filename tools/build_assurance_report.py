#!/usr/bin/env python3
"""Build explicit model/predicate/implementation/environment assurance status."""
from __future__ import annotations

import collections
import json
import hashlib
import pathlib
import subprocess
import sys

from jsonschema import Draft202012Validator

import run_invariant_tests

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "generated" / "assurance"
MODEL_VALIDATORS = (
    ("validate_registry.py",),
    ("validate_questions.py",),
    ("validate_authority.py", "--no-write"),
    ("validate_contracts.py",),
    ("validate_data.py",),
    ("validate_policies.py",),
    ("validate_bindings.py",),
    ("validate_dispositions.py",),
    ("coverage_report.py", "--no-write"),
)
IMPLEMENTATION_CATEGORIES = {
    "contract_conformance",
    "prohibition_test",
    "audit_order",
    "authority_dependencies",
}
ENVIRONMENT_CATEGORIES = {
    "network_policy_probe",
    "fallback_independence",
    "kill_switch_timing",
    "replay",
}


def load(path: pathlib.Path) -> dict:
    return json.loads(path.read_text())


def model_digest(root: pathlib.Path) -> str:
    """Bind evidence to the complete authored model and its normative sources."""
    digest = hashlib.sha256()
    paths = list((root / "model").rglob("*.json")) + list((root / "docs" / "source").glob("*.md"))
    for path in sorted(paths, key=lambda p: p.relative_to(root).as_posix()):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(path.read_bytes() + b"\0")
    return digest.hexdigest()


def invariant_layer_status(invariant: dict, registry: dict) -> str:
    """A passing registry never automatically establishes every invariant."""
    status = registry.get("status", "evidence_missing")
    if status != "pass":
        return status
    items = [item for item in registry.get("evidence", [])
             if item.get("result") == "pass" and invariant["id"] in item.get("invariant_ids", [])]
    methods = {method for item in items for method in item.get("verification_methods", [])}
    if not set(invariant["verification"]["method"]) <= methods:
        return "evidence_missing"
    if registry["layer"] == "implementation_conformance":
        for participant in invariant["participating_elements"]:
            categories = {item["category"] for item in items if item["subject"] == participant}
            if not IMPLEMENTATION_CATEGORIES <= categories:
                return "evidence_missing"
    return "pass" if items else "evidence_missing"


def run_model_checks(root: pathlib.Path) -> tuple[bool, list[str]]:
    failures = []
    for command in MODEL_VALIDATORS:
        result = subprocess.run(
            [sys.executable, str(root / "tools" / command[0]), *command[1:]],
            cwd=root,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            failures.append(command[0])

    requirement_schema = load(root / "model" / "meta" / "requirement.schema.json")
    validator = Draft202012Validator(requirement_schema)
    invalid = [
        path.name
        for path in (root / "model" / "requirements").glob("*.json")
        if list(validator.iter_errors(load(path)))
    ]
    if invalid:
        failures.append(f"requirements schema: {invalid}")
    return not failures, failures


def validate_evidence_registry(root: pathlib.Path, registry: dict) -> list[str]:
    schema = load(root / "tools" / "evidence_registry.schema.json")
    errors = [
        f"{error.json_path}: {error.message}"
        for error in Draft202012Validator(schema).iter_errors(registry)
    ]
    evidence = registry.get("evidence", [])
    known_elements = {load(path)["id"] for path in (root / "model" / "elements").glob("*.json")}
    known_invariants = {load(path)["id"] for path in (root / "model" / "invariants").glob("INV-*.json")}
    ids = [item.get("evidence_id") for item in evidence]
    duplicates = sorted(eid for eid, count in collections.Counter(ids).items() if count > 1)
    if duplicates:
        errors.append(f"duplicate evidence ids: {duplicates}")

    status = registry.get("status")
    layer = registry.get("layer")
    if status == "not_assessed":
        if evidence:
            errors.append("not_assessed registry must not contain evidence")
        if registry.get("implementation_inventory"):
            errors.append("not_assessed implementation registry must have an empty inventory")
        if registry.get("deployment_identity"):
            errors.append("not_assessed environment registry must not name a deployment")

    if status == "pass":
        expected_digest = model_digest(root)
        if registry.get("model_digest") != expected_digest:
            errors.append("registry model digest does not match the current core model")
        if any(item.get("result") != "pass" for item in evidence):
            errors.append("pass registry cannot contain failed evidence")
        categories = {item.get("category") for item in evidence if item.get("result") == "pass"}
        if layer == "implementation_conformance":
            inventory = registry.get("implementation_inventory", [])
            if not inventory:
                errors.append("implementation pass requires a versioned component inventory")
            missing = sorted(IMPLEMENTATION_CATEGORIES - categories)
            if missing:
                errors.append(f"implementation pass missing evidence categories: {missing}")
            if any(item.get("evidence_level") != "component_test" for item in evidence):
                errors.append("implementation pass accepts only component_test evidence")
            inventory_pairs = {
                (item["component_id"], item["component_version"])
                for item in inventory
            }
            for component_id, _ in inventory_pairs:
                if component_id not in known_elements:
                    errors.append(f"unknown implementation component {component_id}")
            for item in evidence:
                if (item.get("subject"), item.get("subject_version")) not in inventory_pairs:
                    errors.append(
                        f"{item.get('evidence_id')}: evidence subject/version is not in "
                        "the implementation inventory"
                    )
            for component_id, component_version in inventory_pairs:
                component_categories = {
                    item.get("category")
                    for item in evidence
                    if item.get("subject") == component_id
                    and item.get("subject_version") == component_version
                    and item.get("result") == "pass"
                }
                missing_component = sorted(IMPLEMENTATION_CATEGORIES - component_categories)
                if missing_component:
                    errors.append(
                        f"{component_id}@{component_version}: missing evidence categories "
                        f"{missing_component}"
                    )
        elif layer == "environment_assurance":
            deployment = registry.get("deployment_identity")
            if not deployment:
                errors.append("environment pass requires deployment_identity")
            missing = sorted(ENVIRONMENT_CATEGORIES - categories)
            if missing:
                errors.append(f"environment pass missing evidence categories: {missing}")
            allowed = {"runtime_harness", "environment_drill"}
            if any(item.get("evidence_level") not in allowed for item in evidence):
                errors.append("environment pass accepts only runtime_harness/environment_drill evidence")
            if deployment:
                expected = (deployment["environment_id"], deployment["deployment_version"])
                for item in evidence:
                    if (item.get("subject"), item.get("subject_version")) != expected:
                        errors.append(
                            f"{item.get('evidence_id')}: evidence does not match the "
                            "registered deployment identity"
                        )

        for item in evidence:
            artifact = root / item.get("artifact", "")
            if artifact.suffix != ".json":
                errors.append(f"{item.get('evidence_id')}: evidence artifact must be machine-readable JSON")
                continue
            directory = root / "evidence" / ("implementation" if layer == "implementation_conformance" else "environment")
            if not artifact.resolve().is_relative_to(directory.resolve()):
                errors.append(f"{item.get('evidence_id')}: artifact must remain inside its evidence directory")
                continue
            if not artifact.is_file():
                errors.append(f"{item.get('evidence_id')}: evidence artifact does not exist")
                continue
            try:
                raw = artifact.read_bytes()
                result = json.loads(raw)
            except (json.JSONDecodeError, OSError):
                errors.append(f"{item.get('evidence_id')}: evidence artifact is not valid JSON")
                continue
            if hashlib.sha256(raw).hexdigest() != item.get("artifact_sha256"):
                errors.append(f"{item.get('evidence_id')}: artifact digest does not match registry")
            result_schema = load(root / "tools" / "evidence_result.schema.json")
            result_errors = list(Draft202012Validator(result_schema).iter_errors(result))
            errors.extend(f"{item.get('evidence_id')}: result {error.json_path}: {error.message}"
                          for error in result_errors)
            if result_errors:
                continue
            for key in ("result", "subject", "subject_version", "category", "producer", "evidence_level",
                        "invariant_ids", "verification_methods"):
                if result.get(key) != item.get(key):
                    errors.append(f"{item.get('evidence_id')}: artifact {key} does not match registry")
            if result["model_digest"] != expected_digest:
                errors.append(f"{item.get('evidence_id')}: artifact model digest is stale")
            if set(result["invariant_ids"]) - known_invariants:
                errors.append(f"{item.get('evidence_id')}: unknown invariant in evidence")
            if result["result"] == "pass" and any(test["result"] != "pass" for test in result["tests"]):
                errors.append(f"{item.get('evidence_id')}: passing summary contains a failed test")
    return errors


def release_ceiling(model_pass: bool, predicate_pass: bool, implementation_status: str) -> str:
    if not model_pass or not predicate_pass:
        return "model_only"
    if implementation_status == "pass":
        # Pilot/production criteria and approvals are intentionally not defined here.
        return "demo_implementation"
    return "demo_model_only"


def layer(status: str, evidence_level: str, evidence: list[str],
          proves: str, does_not_prove: str) -> dict:
    return {
        "status": status,
        "evidence_level": evidence_level,
        "evidence": evidence,
        "proves": proves,
        "does_not_prove": does_not_prove,
    }


def build_report(root: pathlib.Path = ROOT) -> tuple[dict, list[str]]:
    errors: list[str] = []
    implementation = load(root / "evidence" / "implementation" / "index.json")
    environment = load(root / "evidence" / "environment" / "index.json")
    for name, registry in (("implementation", implementation), ("environment", environment)):
        errors.extend(f"{name}: {error}" for error in validate_evidence_registry(root, registry))

    model_pass, model_failures = run_model_checks(root)
    predicate_output, predicate_errors = run_invariant_tests.run(root)
    predicate_pass = not predicate_errors
    if predicate_errors:
        errors.extend(f"predicate: {error}" for error in predicate_errors)

    test_index = load(root / "generated" / "tests" / "invariants" / "index.json")
    policies = {
        node["id"]: node
        for path in (root / "model" / "policies").glob("*.json")
        if (node := load(path)).get("id")
    }
    bindings = {
        node["id"]: node
        for path in (root / "model" / "bindings").glob("*.json")
        if (node := load(path)).get("id")
    }
    stub_policies = sorted(pid for pid, node in policies.items()
                           if node.get("content_class") == "stub")
    unbound_bindings = sorted(bid for bid, node in bindings.items()
                              if node.get("binding_state") == "unbound")
    open_parameters = sorted({
        parameter
        for entry in test_index["invariants"]
        for parameter in entry["open_parameters"]
    })

    implementation_status = implementation.get("status", "evidence_missing")
    environment_status = environment.get("status", "evidence_missing")
    invariant_evidence = {}
    for entry in test_index["invariants"]:
        executable = entry["test_program"] is not None
        residual = (
            "residual_not_proven"
            if entry["coverage"] == "residual_not_proven" or entry["expressibility"] == "partially_expressible"
            else "harness_required"
            if entry["coverage"] in {"harness_required", "executable_core_harness_required"}
            else "none"
        )
        invariant = load(root / "model" / "invariants" / f"{entry['invariant']}.json")
        implementation_evidence = invariant_layer_status(invariant, implementation)
        environment_evidence = invariant_layer_status(invariant, environment)
        invariant_evidence[entry["invariant"]] = {
            "strongest_evidence": ("environment_drill" if environment_evidence == "pass" else
                                   "component_test" if implementation_evidence == "pass" else
                                   "predicate_fixture" if executable else "model_structure"),
            "predicate_status": "pass" if executable and predicate_pass else "not_executable",
            "implementation_status": implementation_evidence,
            "environment_status": environment_evidence,
            "test_program": entry["test_program"],
            "residual_status": residual,
        }

    implementation_complete = (implementation_status == "pass" and all(
        item["implementation_status"] == "pass" for item in invariant_evidence.values()))
    ceiling = release_ceiling(model_pass, predicate_pass,
                              "pass" if implementation_complete else "evidence_missing")

    non_claims = []
    if not implementation_complete:
        non_claims.extend([
            {"claim": "implementation_conformant", "status": "unsupported",
             "reason": "Complete version-bound component-test obligations are not established for every invariant participant."},
            {"claim": "contracts_enforced_by_implementation", "status": "unsupported",
             "reason": "Complete participant-bound implementation contract evidence has not been established."},
            {"claim": "all_prohibitions_enforced_by_implementation", "status": "unsupported",
             "reason": "Complete participant-bound prohibition evidence has not been established."},
        ])
    environment_claims = {
        "INV-5": ("deployed_network_satisfies_INV-5", "Deployed network-probe obligations are not established."),
        "INV-8": ("fallback_independence_demonstrated", "Fallback independence obligations are not established."),
        "INV-9": ("kill_switch_timing_demonstrated", "Timed kill-switch obligations are not established."),
        "INV-13": ("deterministic_replay_demonstrated", "Runtime replay obligations are not established."),
    }
    for iid, (claim, reason) in environment_claims.items():
        if invariant_evidence[iid]["environment_status"] != "pass":
            non_claims.append({"claim": claim, "status": "unsupported", "reason": reason})
    non_claims.extend([
        {"claim": "pilot_ready", "status": "unsupported",
         "reason": "Pilot eligibility criteria and required approvals are not satisfied."},
        {"claim": "production_ready", "status": "unsupported",
         "reason": "Production eligibility criteria and required approvals are not satisfied."},
        {"claim": "approved_for_real_users", "status": "unsupported",
         "reason": "Phase One is explicitly restricted to a synthetic demo model."},
        {"claim": "approved_for_real_crisis_data", "status": "unsupported",
         "reason": "Person-related data is restricted to synthetic data in Phase One."},
        {"claim": "emergency_integration_approved", "status": "unsupported",
         "reason": "Machine-initiated emergency contact is absent by design."},
    ])

    report = {
        "schema_version": "1.0.0",
        "overall_status": (
            "model_and_predicate_checks_passed"
            if model_pass and predicate_pass and not errors
            else "checks_failed"
        ),
        "release_ceiling": ceiling,
        "layers": {
            "model_validation": layer(
                "pass" if model_pass else "fail",
                "model_structure",
                [command[0] for command in MODEL_VALIDATORS] + ["requirements schema"],
                "The authored model is source-faithful, schema-valid, type-consistent, and trace-consistent.",
                "It does not prove that any runtime component or deployment implements the model.",
            ),
            "predicate_conformance": layer(
                "pass" if predicate_pass else "fail",
                "predicate_fixture",
                [line for line in predicate_output if line.startswith("[PASS]")],
                "Generated fixtures conform to the encoded formal predicate evaluators.",
                "Fixture conformance is not component, integration, runtime, or environment conformance.",
            ),
            "implementation_conformance": layer(
                implementation_status,
                "component_test" if implementation_status == "pass" else "none",
                [item["artifact"] for item in implementation.get("evidence", [])],
                ("Registered versioned components passed required conformance evidence."
                 if implementation_status == "pass"
                 else "No implementation-conformance result has been established."),
                "It does not establish deployed-environment behavior or release approval.",
            ),
            "environment_assurance": layer(
                environment_status,
                "environment_drill" if environment_status == "pass" else "none",
                [item["artifact"] for item in environment.get("evidence", [])],
                ("The named deployment passed required harness and drill evidence."
                 if environment_status == "pass"
                 else "No environment-assurance result has been established."),
                "It does not establish pilot or production approval.",
            ),
            "release_eligibility": layer(
                "blocked" if ceiling in {"model_only", "demo_model_only"} else "not_assessed",
                "model_structure",
                ["AGENTS.md §0", "model policy content classes", "model binding states"],
                f"The strongest mechanically supported ceiling is {ceiling}.",
                "It does not authorize pilot, production, real users, or real crisis data.",
            ),
        },
        "invariant_evidence": invariant_evidence,
        "constraints": {
            "stub_policies": stub_policies,
            "unbound_bindings": unbound_bindings,
            "open_invariant_parameters": open_parameters,
            "person_data": "synthetic_only",
            "real_user_use": "prohibited",
            "machine_emergency_contact": "absent",
        },
        "non_claims": non_claims,
    }
    schema = load(root / "tools" / "assurance_status.schema.json")
    errors.extend(
        f"report {error.json_path}: {error.message}"
        for error in Draft202012Validator(schema).iter_errors(report)
    )
    if model_failures:
        errors.append(f"model checks failed: {model_failures}")
    return report, errors


def render_markdown(report: dict) -> str:
    lines = [
        "# CARE-Link — Assurance status",
        "",
        "_Generated by `tools/build_assurance_report.py`. This report separates model "
        "validity from implementation and environment assurance._",
        "",
        f"- Overall: **{report['overall_status']}**",
        f"- Release ceiling: **{report['release_ceiling']}**",
        "",
        "## Assurance layers",
        "",
        "| Layer | Status | Strongest evidence | What it proves | What it does not prove |",
        "|---|---|---|---|---|",
    ]
    for name, value in report["layers"].items():
        lines.append(
            f"| {name} | **{value['status']}** | {value['evidence_level']} "
            f"| {value['proves']} | {value['does_not_prove']} |"
        )
    lines += [
        "",
        "## Invariant evidence",
        "",
        "| Invariant | Strongest evidence | Predicate | Implementation | Environment | Residual |",
        "|---|---|---|---|---|---|",
    ]
    for iid, value in sorted(
        report["invariant_evidence"].items(),
        key=lambda item: int(item[0].split("-")[1]),
    ):
        lines.append(
            f"| {iid} | {value['strongest_evidence']} | {value['predicate_status']} "
            f"| {value['implementation_status']} | {value['environment_status']} "
            f"| {value['residual_status']} |"
        )
    constraints = report["constraints"]
    lines += [
        "",
        "## Current constraints",
        "",
        f"- Stub policies: {', '.join(constraints['stub_policies']) or 'none'}",
        f"- Unbound bindings: {', '.join(constraints['unbound_bindings']) or 'none'}",
        f"- Open invariant parameters: {', '.join(constraints['open_invariant_parameters']) or 'none'}",
        f"- Person-related data: {constraints['person_data']}",
        f"- Real-user use: {constraints['real_user_use']}",
        f"- Machine emergency contact: {constraints['machine_emergency_contact']}",
        "",
        "## Explicit non-claims",
        "",
    ]
    lines.extend(
        f"- **{item['claim']} — {item['status']}**: {item['reason']}"
        for item in report["non_claims"]
    )
    lines += [
        "",
        "---",
        "_A passing model or predicate layer is not implementation, deployment, pilot, "
        "production, or real-user approval._",
    ]
    return "\n".join(lines) + "\n"


def generate(root: pathlib.Path = ROOT, out: pathlib.Path = OUT) -> dict:
    report, errors = build_report(root)
    if errors:
        raise ValueError("\n".join(errors))
    out.mkdir(parents=True, exist_ok=True)
    (out / "assurance-status.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    )
    (out / "README.md").write_text(render_markdown(report))
    return report


def main() -> int:
    try:
        report = generate()
    except (ValueError, KeyError, TypeError, FileNotFoundError) as error:
        print(f"ASSURANCE REPORT GENERATION FAILED:\n{error}", file=sys.stderr)
        return 1
    print(
        "assurance: "
        f"model={report['layers']['model_validation']['status']} | "
        f"predicates={report['layers']['predicate_conformance']['status']} | "
        f"implementation={report['layers']['implementation_conformance']['status']} | "
        f"environment={report['layers']['environment_assurance']['status']} | "
        f"ceiling={report['release_ceiling']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
