"""Approved model delta only: no transport grant, proof or runtime audit claim."""

import copy
import json
import pathlib
import sys
import unittest
from unittest import mock

TOOLS = pathlib.Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import build_p4_contracts as p4


def nodes():
    return {
        value["id"]: value
        for value in (
            json.loads(path.read_bytes())
            for path in (ROOT / "model/elements").glob("*.json")
        )
    }


class BrokerContinuationEdgeTests(unittest.TestCase):
    def test_only_the_exact_reviewed_edge_is_added(self):
        current = nodes()
        previous = p4.preparation_node(ROOT, "EL-BROKER")
        expected = copy.deepcopy(previous)
        expected["consumes"].append("EL-CONT")
        self.assertEqual(current["EL-BROKER"], expected)
        self.assertNotIn("EL-CONT", previous["consumes"])
        p4.validate_continuation_edge(ROOT, current)

    def test_typed_target_and_existing_audit_edges_are_preserved(self):
        current = nodes()
        p4.validate_continuation_edge(ROOT, current)
        self.assertEqual(current["EL-CONT"], p4.preparation_node(ROOT, "EL-CONT"))
        self.assertEqual(current["EL-CONT"]["authority_class"], "disposer")
        self.assertEqual(current["EL-CONT"]["consumes"], ["EL-AUDIT"])
        self.assertEqual(current["EL-AUDIT"]["authority_class"], "observer")

    def test_missing_broadened_or_retyped_edge_is_rejected(self):
        for attack in ("missing", "duplicate", "extra", "broker_class", "target_class",
                       "target_audit", "target_reverse", "observer_role", "z2_direct",
                       "z2_class", "z2_zone", "fallback_dependency", "kill_fallback"):
            current = copy.deepcopy(nodes())
            if attack == "missing":
                current["EL-BROKER"]["consumes"].remove("EL-CONT")
            elif attack == "duplicate":
                current["EL-BROKER"]["consumes"].append("EL-CONT")
            elif attack == "extra":
                current["EL-BROKER"]["consumes"].append("EL-STORES")
            elif attack == "broker_class":
                current["EL-BROKER"]["authority_class"] = "disposer"
            elif attack == "target_class":
                current["EL-CONT"]["authority_class"] = "enforcer"
            elif attack == "target_audit":
                current["EL-CONT"]["consumes"] = []
            elif attack == "target_reverse":
                current["EL-CONT"]["consumes"].append("EL-BROKER")
            elif attack == "observer_role":
                current["EL-AUDIT"]["authority_class"] = "sourced_truth"
            elif attack == "z2_direct":
                current["EL-RT"]["consumes"].append("EL-CONT")
            elif attack == "z2_class":
                current["EL-RT"]["authority_class"] = "enforcer"
            elif attack == "z2_zone":
                current["EL-RT"]["zone"] = "Z3"
            elif attack == "fallback_dependency":
                current["EL-STATIC"]["consumes"] = ["EL-CONT"]
            else:
                control = next(node for node in current.values()
                               if node.get("authority_class") == "control")
                control["consumes"].append("EL-STATIC")
            with self.subTest(attack=attack), self.assertRaises(ValueError):
                p4.validate_continuation_edge(ROOT, current)

    def test_missing_or_changed_predecessor_blob_has_no_working_tree_fallback(self):
        with mock.patch.object(p4.subprocess, "check_output", return_value=b"{}"):
            with self.assertRaises(ValueError):
                p4.preparation_node(ROOT, "EL-BROKER")
        with mock.patch.object(p4.subprocess, "check_output", side_effect=OSError("missing Git")):
            with self.assertRaisesRegex(ValueError, "predecessor unavailable"):
                p4.preparation_node(ROOT, "EL-BROKER")
        with self.assertRaises(ValueError):
            p4.preparation_node(ROOT, "../unknown")

    def test_review_inventory_is_exact_and_never_activation_or_assurance(self):
        value = p4.inventory(ROOT)
        review = value["authority_edge_review"]
        self.assertEqual(review["scope"], "approved_model_edge_only_not_live_transport")
        self.assertEqual(review["edge"], {"source": "EL-BROKER", "target": "EL-CONT"})
        self.assertEqual(review["decision_ref"], "decisions/ADR-16-approved-broker-continuation-edge.md")
        self.assertEqual(review["predecessor_revision"], "0de4f78a42c4610ef5dbf019bf288c03d909c77a")
        self.assertEqual(review["predecessor_broker_sha256"], p4.PREPARATION_HASHES["EL-BROKER"])
        self.assertEqual(review["test_binding"], "tools/tests/test_broker_continuation_edge.py")
        self.assertFalse(value["runtime_activation_authorized"])
        self.assertEqual(value["implementation_conformance"], "not_assessed")
        self.assertEqual(value["environment_assurance"], "not_assessed")
        self.assertEqual(p4.render(value), p4.render(p4.inventory(ROOT)))


if __name__ == "__main__":
    unittest.main()
