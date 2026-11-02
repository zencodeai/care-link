#!/usr/bin/env python3
import json
import pathlib
import tempfile
import unittest

import sys

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_assurance_report  # noqa: E402


class AssuranceReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report, cls.errors = build_assurance_report.build_report(ROOT)

    def test_current_assurance_layers_are_explicit(self):
        self.assertEqual(self.errors, [])
        layers = self.report["layers"]
        self.assertEqual(layers["model_validation"]["status"], "pass")
        self.assertEqual(layers["predicate_conformance"]["status"], "pass")
        self.assertEqual(layers["implementation_conformance"]["status"], "not_assessed")
        self.assertEqual(layers["environment_assurance"]["status"], "not_assessed")
        self.assertEqual(self.report["release_ceiling"], "demo_model_only")

    def test_all_stub_policies_and_unbound_bindings_are_visible(self):
        constraints = self.report["constraints"]
        self.assertEqual(set(constraints["stub_policies"]), {
            "PL-CONSENT", "PL-DISCLOSURE", "PL-ESCALATION", "PL-TRIAGE",
            "PL-TOOL-AUTH", "PL-DATA-ACCESS",
        })
        self.assertEqual(len(constraints["unbound_bindings"]), 9)
        self.assertIn("BND-P4-LOCAL", constraints["unbound_bindings"])
        self.assertIn("P1Q-4", constraints["open_invariant_parameters"])

    def test_fixture_evidence_is_not_component_evidence(self):
        inv2 = self.report["invariant_evidence"]["INV-2"]
        self.assertEqual(inv2["strongest_evidence"], "predicate_fixture")
        self.assertEqual(inv2["implementation_status"], "not_assessed")
        claims = {item["claim"]: item for item in self.report["non_claims"]}
        self.assertEqual(claims["contracts_enforced_by_implementation"]["status"],
                         "unsupported")

    def test_harness_obligations_remain_visible(self):
        self.assertEqual(
            self.report["invariant_evidence"]["INV-5"]["residual_status"],
            "harness_required",
        )
        self.assertEqual(
            self.report["invariant_evidence"]["INV-16"]["residual_status"],
            "residual_not_proven",
        )

    def test_markdown_and_json_agree_on_layer_statuses(self):
        markdown = build_assurance_report.render_markdown(self.report)
        self.assertIn(f"Release ceiling: **{self.report['release_ceiling']}**", markdown)
        for name, value in self.report["layers"].items():
            self.assertIn(f"| {name} | **{value['status']}** |", markdown)

    def test_generation_is_byte_deterministic(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            build_assurance_report.generate(ROOT, pathlib.Path(first))
            build_assurance_report.generate(ROOT, pathlib.Path(second))
            first_files = {
                path.name: path.read_bytes()
                for path in pathlib.Path(first).iterdir()
            }
            second_files = {
                path.name: path.read_bytes()
                for path in pathlib.Path(second).iterdir()
            }
        self.assertEqual(first_files, second_files)

    def test_release_ceiling_cannot_reach_pilot_from_machine_evidence(self):
        self.assertEqual(
            build_assurance_report.release_ceiling(True, True, "pass"),
            "demo_implementation",
        )
        self.assertNotIn(
            build_assurance_report.release_ceiling(True, True, "pass"),
            {"pilot", "production"},
        )


class EvidenceRegistryTests(unittest.TestCase):
    def implementation_registry(self):
        return {
            "schema_version": "1.0.0",
            "layer": "implementation_conformance",
            "status": "not_assessed",
            "reason": "No runtime implementation has been assessed in this test registry.",
            "implementation_inventory": [],
            "evidence": [],
        }

    def environment_registry(self):
        return {
            "schema_version": "1.0.0",
            "layer": "environment_assurance",
            "status": "not_assessed",
            "reason": "No deployed environment has been assessed in this test registry.",
            "deployment_identity": None,
            "evidence": [],
        }

    def test_not_assessed_cannot_contain_passing_evidence(self):
        registry = self.implementation_registry()
        registry["evidence"] = [{
            "evidence_id": "E-1",
            "evidence_level": "component_test",
            "category": "contract_conformance",
            "subject": "EL-BROKER",
            "subject_version": "v1",
            "result": "pass",
            "artifact": "evidence/result.json",
            "producer": "test runner",
        }]
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("must not contain evidence" in error for error in errors))

    def test_implementation_pass_requires_all_component_categories(self):
        registry = self.implementation_registry()
        registry.update({
            "status": "pass",
            "implementation_inventory": [
                {"component_id": "EL-BROKER", "component_version": "v1"}
            ],
        })
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("missing evidence categories" in error for error in errors))

    def test_predicate_fixture_cannot_be_relabelled_as_component_evidence(self):
        registry = self.implementation_registry()
        registry["status"] = "pass"
        registry["implementation_inventory"] = [
            {"component_id": "EL-BROKER", "component_version": "v1"}
        ]
        registry["evidence"] = [{
            "evidence_id": "E-1",
            "evidence_level": "predicate_fixture",
            "category": "contract_conformance",
            "subject": "EL-BROKER",
            "subject_version": "v1",
            "result": "pass",
            "artifact": "generated/tests/invariants/index.json",
            "producer": "fixture runner",
        }]
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("predicate_fixture" in error or "component_test" in error
                            for error in errors))

    def test_environment_pass_requires_deployment_and_drills(self):
        registry = self.environment_registry()
        registry["status"] = "pass"
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("requires deployment_identity" in error for error in errors))
        self.assertTrue(any("missing evidence categories" in error for error in errors))

    def test_prose_artifact_cannot_support_a_pass(self):
        registry = self.implementation_registry()
        registry.update({
            "status": "pass",
            "implementation_inventory": [
                {"component_id": "EL-BROKER", "component_version": "v1"}
            ],
            "evidence": [
                {
                    "evidence_id": f"E-{index}",
                    "evidence_level": "component_test",
                    "category": category,
                    "subject": "EL-BROKER",
                    "subject_version": "v1",
                    "result": "pass",
                    "artifact": "decisions/ADR-10-generate-invariant-conformance-tests.md",
                    "producer": "human prose",
                }
                for index, category in enumerate(
                    sorted(build_assurance_report.IMPLEMENTATION_CATEGORIES), 1
                )
            ],
        })
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("machine-readable JSON" in error for error in errors))

    def test_pass_cannot_hide_failed_evidence(self):
        registry = self.implementation_registry()
        registry.update({
            "status": "pass",
            "implementation_inventory": [
                {"component_id": "EL-BROKER", "component_version": "v1"}
            ],
            "evidence": [{
                "evidence_id": "E-FAIL",
                "evidence_level": "component_test",
                "category": "contract_conformance",
                "subject": "EL-BROKER",
                "subject_version": "v1",
                "result": "fail",
                "artifact": "missing.json",
                "producer": "component runner",
            }],
        })
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("cannot contain failed evidence" in error for error in errors))

    def test_component_evidence_must_match_inventory_version(self):
        registry = self.implementation_registry()
        registry.update({
            "status": "pass",
            "implementation_inventory": [
                {"component_id": "EL-BROKER", "component_version": "v2"}
            ],
            "evidence": [{
                "evidence_id": f"E-OLD-{category}",
                "evidence_level": "component_test",
                "category": category,
                "subject": "EL-BROKER",
                "subject_version": "v1",
                "result": "pass",
                "artifact": "missing.json",
                "producer": "component runner",
            } for category in sorted(build_assurance_report.IMPLEMENTATION_CATEGORIES)],
        })
        errors = build_assurance_report.validate_evidence_registry(ROOT, registry)
        self.assertTrue(any("not in the implementation inventory" in error
                            for error in errors))


if __name__ == "__main__":
    unittest.main()
