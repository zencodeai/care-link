"""Regression cases from the whole-model review, independent of generated cases."""
import copy
import json
import pathlib
import sys
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_invariant_tests


class PredicateRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        namespace = {}
        exec(build_invariant_tests.RUNTIME, namespace)
        cls.evaluate = staticmethod(namespace["evaluate"])

    def consent(self):
        payload = copy.deepcopy(build_invariant_tests.consent_cases()[0]["payload"])
        payload["records"][0]["consent_id"] = "consent-1"
        return payload

    def test_append_only_revocation_invalidates_earlier_grant(self):
        payload = self.consent()
        payload["records"].append({**payload["records"][0], "revoked_at": 15})
        self.assertFalse(self.evaluate("consent_ledger", payload))

    def test_ledger_order_cannot_resurrect_revoked_consent(self):
        payload = self.consent()
        payload["records"].insert(0, {**payload["records"][0], "revoked_at": 15})
        self.assertFalse(self.evaluate("consent_ledger", payload))

    def test_new_consent_id_can_grant_again_after_revocation(self):
        payload = self.consent()
        payload["records"].append({**payload["records"][0], "revoked_at": 15})
        payload["records"].append({**payload["records"][0], "consent_id": "consent-2"})
        self.assertTrue(self.evaluate("consent_ledger", payload))

    def test_al3_act_for_another_session_cannot_authorize_link(self):
        payload = copy.deepcopy(build_invariant_tests.assurance_cases()[0]["payload"])
        payload["act"]["session"] = "unrelated-session"
        self.assertFalse(self.evaluate("assurance_linking", payload))

    def test_al3_act_without_session_cannot_authorize_link(self):
        payload = copy.deepcopy(build_invariant_tests.assurance_cases()[0]["payload"])
        payload["act"].pop("session", None)
        self.assertFalse(self.evaluate("assurance_linking", payload))

    def test_audit_schema_valid_flag_cannot_bless_malformed_event(self):
        payload = copy.deepcopy(build_invariant_tests.audit_cases(ROOT)[0][0]["payload"])
        payload["events"][0]["seq"] = "not-an-integer"
        payload["events"][0]["schema_valid"] = True
        self.assertFalse(self.evaluate("audit_before_result", payload))

    def test_audit_hash_valid_flag_cannot_bless_tampering(self):
        payload = copy.deepcopy(build_invariant_tests.audit_cases(ROOT)[0][0]["payload"])
        payload["events"][0]["inputs_digest"] = "tampered"
        payload["events"][0]["hash_valid"] = True
        self.assertFalse(self.evaluate("audit_before_result", payload))

    def test_unknown_content_class_is_not_promotable(self):
        payload = copy.deepcopy(build_invariant_tests.promotion_cases()[0]["payload"])
        payload["content_classes"] = ["unclassified"]
        self.assertFalse(self.evaluate("stub_promotion", payload))

    def test_empty_artifact_inventory_is_not_promotable(self):
        payload = copy.deepcopy(build_invariant_tests.promotion_cases()[0]["payload"])
        payload["content_classes"] = []
        self.assertFalse(self.evaluate("stub_promotion", payload))

    def test_malformed_content_class_is_rejected_without_exception(self):
        payload = copy.deepcopy(build_invariant_tests.promotion_cases()[0]["payload"])
        payload["content_classes"] = [{}]
        self.assertFalse(self.evaluate("stub_promotion", payload))

    def test_legal_basis_alone_is_insufficient_for_youth_disclosure(self):
        payload = {"disclosure_requested": True, "subject_ref": "youth-1",
                   "recipient": "adult-1", "fields": ["plan"], "now": 20,
                   "youth_flagged": True, "discreet_help_reachable": True,
                   "bases": [{"type": "legal", "recorded": True,
                              "subject_ref": "youth-1", "recipient": "adult-1",
                              "fields": ["plan"], "expires_at": 30}]}
        self.assertFalse(self.evaluate("youth_disclosure", payload))


if __name__ == "__main__":
    unittest.main()
