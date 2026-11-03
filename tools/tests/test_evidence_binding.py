"""Evidence must describe the exact model, obligation, and artifact it proves."""
import hashlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest
from unittest import mock

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_assurance_report as assurance


class EvidenceBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="care-link-evidence-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = pathlib.Path(self.temporary.name)
        for name in ("model", "tools", "docs"):
            shutil.copytree(ROOT / name, self.root / name,
                            ignore=shutil.ignore_patterns("__pycache__"))

    def registry(self):
        directory = self.root / "evidence" / "implementation" / "results"
        directory.mkdir(parents=True)
        digest = assurance.model_digest(self.root)
        registry = {"schema_version": "1.1.0", "layer": "implementation_conformance",
                    "status": "pass", "reason": "Synthetic fixture of bound component-test evidence.",
                    "model_digest": digest,
                    "implementation_inventory": [{"component_id": "EL-BROKER", "component_version": "v1"}],
                    "evidence": []}
        for category in sorted(assurance.IMPLEMENTATION_CATEGORIES):
            artifact = directory / f"{category}.json"
            result = {"schema_version": "1.0.0", "result": "pass", "category": category,
                      "subject": "EL-BROKER", "subject_version": "v1", "model_digest": digest,
                      "producer": "synthetic component runner", "evidence_level": "component_test",
                      "invariant_ids": ["INV-2"], "verification_methods": ["static_predicate_test"],
                      "tests": [{"name": "synthetic positive and negative obligations", "result": "pass"}]}
            artifact.write_text(json.dumps(result))
            registry["evidence"].append({
                **{key: result[key] for key in ("result", "category", "subject", "subject_version",
                                                "producer", "evidence_level", "invariant_ids",
                                                "verification_methods")},
                "evidence_id": f"E-{category}", "artifact": artifact.relative_to(self.root).as_posix(),
                "artifact_sha256": hashlib.sha256(artifact.read_bytes()).hexdigest()})
        return registry

    def rewrite(self, entry, change):
        path = self.root / entry["artifact"]
        result = json.loads(path.read_text())
        change(result)
        path.write_text(json.dumps(result))
        entry["artifact_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()

    def test_bound_machine_results_are_accepted(self):
        self.assertEqual(assurance.validate_evidence_registry(self.root, self.registry()), [])

    def test_artifact_tampering_is_rejected(self):
        registry = self.registry()
        path = self.root / registry["evidence"][0]["artifact"]
        path.write_text(path.read_text() + "\n")
        self.assertTrue(any("digest" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))

    def test_result_cannot_be_relabelled_for_another_category(self):
        registry = self.registry()
        self.rewrite(registry["evidence"][0], lambda n: n.update(category="replay"))
        self.assertTrue(any("category" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))

    def test_result_cannot_be_relabelled_for_another_subject(self):
        registry = self.registry()
        self.rewrite(registry["evidence"][0], lambda n: n.update(subject="EL-PDP"))
        self.assertTrue(any("subject" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))

    def test_failed_test_cannot_hide_behind_passing_summary(self):
        registry = self.registry()
        self.rewrite(registry["evidence"][0],
                     lambda n: n["tests"][0].update(result="fail"))
        self.assertTrue(any("failed test" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))

    def test_changed_model_invalidates_evidence(self):
        registry = self.registry()
        path = self.root / "model" / "data" / "DC-CARER.json"
        path.write_text(path.read_text() + "\n")
        self.assertTrue(any("model digest" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))

    def test_result_is_not_invariant_evidence_without_all_participants(self):
        registry = self.registry()
        invariant = json.loads((self.root / "model" / "invariants" / "INV-2.json").read_text())
        self.assertEqual(assurance.invariant_layer_status(invariant, registry), "evidence_missing")

    def test_all_participants_and_verification_methods_are_required(self):
        registry = self.registry()
        invariant = json.loads((self.root / "model" / "invariants" / "INV-2.json").read_text())
        template = registry["evidence"]
        registry["evidence"] = [{**entry, "subject": participant,
                                 "verification_methods": invariant["verification"]["method"]}
                                for participant in invariant["participating_elements"]
                                for entry in template]
        self.assertEqual(assurance.invariant_layer_status(invariant, registry), "pass")
        registry["evidence"].pop()
        self.assertEqual(assurance.invariant_layer_status(invariant, registry), "evidence_missing")

    def test_unknown_invariant_cannot_be_claimed_by_an_artifact(self):
        registry = self.registry()
        entry = registry["evidence"][0]
        entry["invariant_ids"] = ["INV-999"]
        self.rewrite(entry, lambda n: n.update(invariant_ids=["INV-999"]))
        self.assertTrue(any("unknown invariant" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))

    def test_partial_registry_pass_cannot_raise_whole_model_release_ceiling(self):
        registry = self.registry()
        (self.root / "evidence" / "implementation" / "index.json").write_text(json.dumps(registry))
        shutil.copytree(ROOT / "evidence" / "environment", self.root / "evidence" / "environment")
        shutil.copytree(ROOT / "generated", self.root / "generated")
        with mock.patch.object(assurance, "run_model_checks", return_value=(True, [])), \
             mock.patch.object(assurance.run_invariant_tests, "run", return_value=([], [])):
            report, errors = assurance.build_report(self.root)
        self.assertEqual(errors, [])
        self.assertEqual(report["layers"]["implementation_conformance"]["status"], "pass")
        self.assertEqual(report["invariant_evidence"]["INV-2"]["implementation_status"], "evidence_missing")
        self.assertEqual(report["release_ceiling"], "demo_model_only")
        self.assertIn("contracts_enforced_by_implementation", {item["claim"] for item in report["non_claims"]})

    def test_artifact_cannot_escape_evidence_directory(self):
        registry = self.registry()
        registry["evidence"][0]["artifact"] = "../../outside.json"
        self.assertTrue(any("evidence directory" in error for error in
                            assurance.validate_evidence_registry(self.root, registry)))


if __name__ == "__main__":
    unittest.main()
