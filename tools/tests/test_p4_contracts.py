"""P4 model surface tests; these do not exercise a runtime or prove policy enforcement."""
import copy
import pathlib
import sys
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import build_p4_contracts as p4


class P4ContractTests(unittest.TestCase):
    def setUp(self):
        self.inventory = p4.inventory(TOOLS.parent)

    def test_exact_request_response_inventory(self):
        self.assertEqual(set(self.inventory["contracts"]), set(p4.CONTRACTS))
        for name in ("session", "access", "assertion", "rights"):
            for direction in ("request", "response"):
                self.assertIn(f"{name}_{direction}.v1", self.inventory["contracts"])

    def test_all_normative_fields_have_consumers_and_closed_surfaces(self):
        for contract in self.inventory["contracts"].values():
            surface = p4.surface_schema(contract)
            self.assertFalse(surface["additionalProperties"])
            self.assertEqual(set(surface["properties"]), {f["name"] for f in contract["fields"]})
            self.assertEqual(set(surface["required"]), {f["name"] for f in contract["fields"] if f["required"]})
            self.assertEqual(contract["failure_mode"], "fail_closed")
            self.assertTrue(contract["preconditions"] and contract["postconditions"])
            self.assertTrue(contract["error_taxonomy"])

    def test_both_directions_reject_missing_and_extra_fields(self):
        from jsonschema import Draft202012Validator
        for contract in self.inventory["contracts"].values():
            validator = Draft202012Validator(p4.surface_schema(contract))
            fixture = p4.surface_fixture(contract)
            self.assertEqual(list(validator.iter_errors(fixture)), [])
            for field in contract["fields"]:
                if field["required"]:
                    malformed = copy.deepcopy(fixture)
                    del malformed[field["name"]]
                    self.assertTrue(list(validator.iter_errors(malformed)), field["name"])
            for forbidden in ("caller_id", "device_fingerprint", "ip", "behavioural_signal", "roles", "admission_verified"):
                self.assertTrue(list(validator.iter_errors({**fixture, forbidden: "untrusted"})))

    def test_scope_is_literal_synthetic_stub_demo(self):
        from jsonschema import Draft202012Validator
        for contract in self.inventory["contracts"].values():
            validator = Draft202012Validator(p4.surface_schema(contract))
            fixture = p4.surface_fixture(contract)
            for key, forbidden in (("population", "real"), ("environment", "pilot"), ("content_class", "approved")):
                self.assertTrue(list(validator.iter_errors({**fixture, key: forbidden})))

    def test_response_carries_correlation_and_audit_reference(self):
        for cid, contract in self.inventory["contracts"].items():
            if "_response." in cid:
                required = {f["name"] for f in contract["fields"] if f["required"]}
                self.assertTrue({"request_id", "audit_event_ref", "outcome", "code"} <= required)

    def test_passive_binding_is_not_a_network_grant(self):
        binding = self.inventory["binding"]
        self.assertEqual(binding["binding_state"], "unbound")
        self.assertIsNone(binding["target_technology"])
        self.assertFalse(self.inventory["runtime_activation_authorized"])
        self.assertEqual(self.inventory["environment_assurance"], "not_assessed")
        for node in self.inventory["passive_elements"]:
            self.assertNotIn("authority_class", node)
            self.assertNotIn("consumes", node)

    def test_no_proposer_fallback_or_new_authority_edge(self):
        for contract in self.inventory["contracts"].values():
            self.assertFalse(set(contract["producers"] + contract["consumers"]) & {"EL-RT", "EL-FALLBACK"})
        self.assertNotIn("EL-CONT", p4.preparation_node(TOOLS.parent, "EL-BROKER")["consumes"])

    def test_generation_is_bit_identical(self):
        self.assertEqual(p4.render(self.inventory), p4.render(p4.inventory(TOOLS.parent)))

    def test_unknown_types_and_duplicate_fields_fail_closed(self):
        contract = copy.deepcopy(next(iter(self.inventory["contracts"].values())))
        contract["fields"][0]["type"] = "unconsumed-type"
        with self.assertRaises(ValueError):
            p4.surface_schema(contract)
        contract = copy.deepcopy(next(iter(self.inventory["contracts"].values())))
        contract["fields"].append(contract["fields"][0])
        with self.assertRaises(ValueError):
            p4.surface_schema(contract)


if __name__ == "__main__":
    unittest.main()
