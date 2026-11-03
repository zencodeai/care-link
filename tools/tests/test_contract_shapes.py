"""Exercise generated request/response shapes and unapplied structural proposals."""
import copy
import json
import pathlib
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_invariant_tests
import build_question_map
import contract_schemas


def contract(name):
    return json.loads((ROOT / "model" / "contracts" / f"{name}.json").read_text())


class ContractShapeTests(unittest.TestCase):
    def test_proposal_request_rejects_missing_and_unknown_fields(self):
        node = contract("proposal_envelope.v1")
        payload = {"envelope_id": "00000000-0000-4000-8000-000000000001",
                   "candidate_response": "Synthetic fixture", "response_claims": []}
        self.assertEqual(contract_schemas.validate_payload(node, payload), [])
        self.assertTrue(contract_schemas.validate_payload(node, {**payload, "actor": "human_worker"}))
        payload.pop("envelope_id")
        self.assertTrue(contract_schemas.validate_payload(node, payload))

    def test_broker_response_rejects_invalid_decision_and_missing_audit_reference(self):
        node = contract("broker_decision.v1")
        payload = {"request_id": "00000000-0000-4000-8000-000000000001",
                   "decision": "DENY", "reasons": ["synthetic fixture"], "result_label": "untrusted",
                   "audit_event_id": "00000000-0000-4000-8000-000000000002"}
        self.assertEqual(contract_schemas.validate_payload(node, payload), [])
        self.assertTrue(contract_schemas.validate_payload(node, {**payload, "decision": "MAYBE"}))
        payload.pop("audit_event_id")
        self.assertTrue(contract_schemas.validate_payload(node, payload))

    def test_triage_contract_rejects_nested_and_unknown_features(self):
        node = contract("triage_features.v1")
        payload = {"situation_factors": {}, "tier_set_version": "synthetic-stub"}
        self.assertEqual(contract_schemas.validate_payload(node, payload), [])
        for field in ("criminal_history", "immigration_status", "police_contact_history", "unreviewed"):
            with self.subTest(field=field):
                self.assertTrue(contract_schemas.validate_payload(
                    node, {**payload, "situation_factors": {field: True}}))

    def test_context_provenance_is_required_for_sourced_facts_not_user_text(self):
        expression = "array<{item_id,label,content|content_ref,provenance}>"
        validator = Draft202012Validator(contract_schemas.type_schema(expression))
        item = {"item_id": "synthetic-item", "label": "untrusted", "content": "synthetic text"}
        self.assertTrue(validator.is_valid([item]))
        self.assertFalse(validator.is_valid([{**item, "label": "sourced"}]))
        self.assertTrue(validator.is_valid([{**item, "label": "sourced", "provenance": {}}]))

    def test_audit_chain_anchor_and_hash_are_checked_independently(self):
        namespace = {}
        exec(build_invariant_tests.RUNTIME, namespace)
        payload = copy.deepcopy(build_invariant_tests.audit_cases(ROOT)[0][0]["payload"])
        payload["events"][0]["prev_hash"] = "f" * 64
        payload["events"][0]["hash"] = build_invariant_tests.audit_hash(payload["events"][0])
        self.assertFalse(namespace["evaluate"]("audit_before_result", payload))

    def test_reference_schema_generation_is_deterministic(self):
        with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
            paths = [pathlib.Path(one), pathlib.Path(two)]
            for path in paths:
                contract_schemas.generate(ROOT, path)
            self.assertEqual({p.name: p.read_bytes() for p in paths[0].iterdir()},
                             {p.name: p.read_bytes() for p in paths[1].iterdir()})

    def test_question_source_and_model_namespaces_are_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            mapping = build_question_map.generate(ROOT, pathlib.Path(tmp) / "questions.json")
        self.assertEqual(mapping["source_to_model"]["FRS:Q-3"], "AQ-3")
        self.assertEqual(mapping["source_to_model"]["SAD:AQ-3"], "AQ-20")
        self.assertEqual(len(mapping["unassigned_parameters"]), 10)


class StructuralProposalTests(unittest.TestCase):
    def schema(self, name):
        schema = json.loads((ROOT / "decisions" / "proposals" / "ADR-13" / f"{name}.schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        return Draft202012Validator(schema)

    def element(self, name):
        node = json.loads((ROOT / "model" / "elements" / f"{name}.json").read_text())
        node.update(schema_version="1.1.0", regenerable=False, data_dependencies=[],
                    owner="Synthetic fixture owner", non_regenerable_reason="Synthetic proposal test, not an assignment.")
        return node

    def test_non_regenerable_proposal_requires_named_owner_and_reason(self):
        validator = self.schema("element")
        node = self.element("EL-BROKER")
        self.assertTrue(validator.is_valid(node))
        node.pop("owner")
        self.assertFalse(validator.is_valid(node))

    def test_regenerable_proposal_requires_rebuild_evidence(self):
        node = self.element("EL-BROKER")
        node["regenerable"] = True
        self.assertFalse(self.schema("element").is_valid(node))

    def test_proposed_data_dependencies_cannot_bypass_z2_or_fallback_boundary(self):
        for name in ("EL-RT", "EL-STATIC"):
            node = self.element(name)
            node["data_dependencies"] = ["EL-LEDGER"]
            self.assertFalse(self.schema("element").is_valid(node))

    def test_proposed_contract_requires_minor_version_and_normative_shape(self):
        node = contract("broker_decision.v1")
        node["schema_version"] = "1.1.0"
        validator = self.schema("contract")
        self.assertFalse(validator.is_valid(node))
        node.update(minor_version=0, payload_schema=contract_schemas.payload_schema(node))
        self.assertTrue(validator.is_valid(node))

    def test_proposed_wire_data_mapping_is_mandatory_when_contract_is_named(self):
        node = json.loads((ROOT / "model" / "data" / "DC-AUDIT-EVENT.json").read_text())
        node["schema_version"] = "1.1.0"
        validator = self.schema("data_class")
        self.assertFalse(validator.is_valid(node))
        node["contract_mapping"] = {"timestamp": "/occurred_at", "session_reference": "/session_ref"}
        self.assertTrue(validator.is_valid(node))

    def test_fallback_manifest_proposal_forbids_stub_content_and_dependencies(self):
        validator = self.schema("artifact_manifest")
        artifact = {"artifact_id": "synthetic-metadata-fixture", "model_node": "EL-STATIC", "sha256": "0" * 64,
                    "kind": "static_crisis_content", "content_class": "reviewed", "contains_person_data": False,
                    "population": "n/a", "dependencies": [], "control_targets": []}
        node = {"schema_version": "1.0.0", "environment": "demo", "artifacts": [artifact]}
        self.assertTrue(validator.is_valid(node))
        artifact["content_class"] = "stub"
        self.assertFalse(validator.is_valid(node))
        artifact["content_class"] = "reviewed"
        artifact["dependencies"] = ["runtime"]
        self.assertFalse(validator.is_valid(node))


if __name__ == "__main__":
    unittest.main()
