"""Private lookup field surfaces; not runtime assurance or a network grant."""
import copy
import pathlib
import sys
import unittest

from jsonschema import Draft202012Validator

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_p4_contracts as p4


class ContinuationLookupTests(unittest.TestCase):
    def setUp(self):
        self.value = p4.inventory(TOOLS.parent)
        self.contracts = self.value["internal_contracts"]

    def test_exact_private_inventory_preserves_public_inventory(self):
        self.assertEqual(set(self.contracts), {
            "continuation_lookup_request.v1", "continuation_lookup_response.v1"})
        self.assertEqual(len(self.value["contracts"]), 8)
        request = self.contracts["continuation_lookup_request.v1"]
        response = self.contracts["continuation_lookup_response.v1"]
        self.assertEqual((request["producers"], request["consumers"]), (["EL-BROKER"], ["EL-CONT"]))
        self.assertEqual((response["producers"], response["consumers"]), (["EL-CONT"], ["EL-BROKER"]))
        self.assertEqual(p4.preparation_node(TOOLS.parent, "EL-CONT")["consumes"], ["EL-AUDIT"])

    def test_request_has_no_operation_or_client_assertions(self):
        request = self.contracts["continuation_lookup_request.v1"]
        self.assertEqual({f["name"] for f in request["fields"]}, {
            "request_id", "deployment_ref", "session_ref", "environment", "population",
            "content_class", "actor_ref", "assurance_ref"})
        validator = Draft202012Validator(p4.surface_schema(request))
        fixture = p4.surface_fixture(request)
        for field in ("operation", "assurance", "roles", "proof_verified", "metadata", "continuation_token"):
            self.assertTrue(list(validator.iter_errors({**fixture, field: "forged"})))

    def test_both_directions_closed_required_fields_and_scope(self):
        for contract in self.contracts.values():
            validator = Draft202012Validator(p4.surface_schema(contract))
            fixture = p4.surface_fixture(contract)
            self.assertEqual(list(validator.iter_errors(fixture)), [])
            for key in fixture:
                malformed = copy.deepcopy(fixture)
                del malformed[key]
                self.assertTrue(list(validator.iter_errors(malformed)), key)
            for key, value in (("environment", "production"), ("population", "real"),
                               ("content_class", "approved"), ("request_id", "not-a-uuid")):
                self.assertTrue(list(validator.iter_errors({**fixture, key: value})))

    def test_success_fields_consumed_without_claiming_surface_semantics(self):
        response = self.contracts["continuation_lookup_response.v1"]
        optional = {f["name"] for f in response["fields"] if not f["required"]}
        self.assertEqual(optional, {"assurance", "assessed_at", "valid_until", "evidence_digest"})
        surface = p4.surface_schema(response)
        self.assertEqual(surface["properties"]["outcome"]["enum"], ["RESOLVED", "DENY", "UNAVAILABLE"])
        self.assertNotIn("PERMIT", surface["properties"]["outcome"]["enum"])
        self.assertEqual(surface["properties"]["assurance"]["enum"], ["AL0", "AL1", "AL2", "AL3"])
        self.assertEqual(response["failure_mode"], "fail_closed")
        self.assertIsNone(response["latency_budget"])
        self.assertEqual(set(response["invariants_touched"]), {"INV-6", "INV-7", "INV-13"})

    def test_inputs_version_bound_deterministic_not_activation(self):
        for cid in self.contracts:
            self.assertIn(f"model/contracts/{cid}.json", self.value["input_hashes"])
        self.assertIn("decisions/ADR-17-private-continuation-lookup-contracts.md", self.value["input_hashes"])
        self.assertEqual(p4.render(self.value), p4.render(p4.inventory(TOOLS.parent)))
        self.assertFalse(self.value["runtime_activation_authorized"])
        self.assertEqual(self.value["implementation_conformance"], "not_assessed")


if __name__ == "__main__":
    unittest.main()
