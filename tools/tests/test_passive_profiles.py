"""Model/generator conformance only; fixture paths never authorize deployment."""

from __future__ import annotations

import copy
import importlib
import json
import pathlib
import sys
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
profiles = importlib.import_module("passive_profiles")
p4 = importlib.import_module("build_p4_contracts")


def nodes():
    return {
        value["id"]: value
        for value in (
            json.loads(path.read_bytes())
            for path in (TOOLS.parent / "model/elements").glob("*.json")
        )
    }


def fixture():
    def endpoint(eid, owner, namespace, service):
        return {
            "endpoint_id": eid,
            "owner_ref": owner,
            "kind": "service",
            "namespace": namespace,
            "service_name": service,
            "protocol": "TCP",
            "port": 8443,
            "workload_identity": f"spiffe://care-link.local/ns/{namespace}/sa/{service}",
        }

    return {
        "profile_id": "P4-TEST-ONLY",
        "environment": "demo",
        "content_class": "stub",
        "population": "synthetic",
        "approval_ref": {
            "repository": "fixture-only",
            "path": "review/fixture.json",
            "sha256": "a" * 64,
        },
        "endpoints": [
            endpoint("edge", "EL-EDGE-BFF", "care-link-p4-edge", "edge"),
            endpoint("broker", "EL-BROKER", "care-link-z3", "el-broker"),
            endpoint("plan", "EL-PLAN", "care-link-p4-data", "plan"),
        ],
        "paths": [
            {
                "path_id": "edge-broker",
                "source": "edge",
                "target": "broker",
                "protocol": "TCP",
                "port": 8443,
                "purpose": "synthetic-session",
            },
            {
                "path_id": "broker-plan",
                "source": "broker",
                "target": "plan",
                "protocol": "TCP",
                "port": 8443,
                "purpose": "synthetic-plan",
            },
        ],
    }


class PassiveProfilesTests(unittest.TestCase):
    def setUp(self):
        self.nodes = nodes()
        self.schema = json.loads(
            (TOOLS.parent / "model/meta/binding.schema.json").read_bytes()
        )
        self.profile = fixture()
        self.owners = set(self.nodes)

    def validate(self, value):
        return profiles.validate_profile(value, self.nodes, self.owners, self.schema)

    def test_valid_fixture_and_legacy_bindings(self):
        from jsonschema import Draft202012Validator

        validator = Draft202012Validator(self.schema)
        for path in (TOOLS.parent / "model/bindings").glob("*.json"):
            self.assertEqual(
                list(validator.iter_errors(json.loads(path.read_bytes()))), []
            )
        self.assertEqual(self.validate(self.profile)["profile_id"], "P4-TEST-ONLY")

    def test_every_profile_field_is_closed_and_required(self):
        for key in self.profile:
            value = copy.deepcopy(self.profile)
            del value[key]
            with self.subTest(field=key), self.assertRaises(profiles.ProfileError):
                self.validate(value)
        for section in (
            self.profile,
            self.profile["approval_ref"],
            self.profile["endpoints"][0],
            self.profile["paths"][0],
        ):
            section["unconsumed"] = "forbidden"
            with self.assertRaises(profiles.ProfileError):
                self.validate(self.profile)
            del section["unconsumed"]

    def test_literal_scope_and_no_control_toggle(self):
        for key, forbidden in (
            ("environment", "production"),
            ("population", "real"),
            ("content_class", "approved"),
            ("runtime_activation_authorized", True),
        ):
            value = copy.deepcopy(self.profile)
            value[key] = forbidden
            with self.subTest(key=key), self.assertRaises(profiles.ProfileError):
                self.validate(value)

    def test_unknown_duplicate_or_ambiguous_endpoint_and_path(self):
        for attack in (
            "owner",
            "binds",
            "endpoint_id",
            "identity",
            "service",
            "path_id",
            "path_pair",
            "target",
            "unused",
        ):
            value = copy.deepcopy(self.profile)
            endpoints, paths = value["endpoints"], value["paths"]
            owners = self.owners.copy()
            if attack == "owner":
                endpoints[0]["owner_ref"] = "EL-MISSING"
            elif attack == "binds":
                owners.remove("EL-PLAN")
            elif attack == "endpoint_id":
                endpoints[1]["endpoint_id"] = "edge"
            elif attack == "identity":
                endpoints[1]["workload_identity"] = endpoints[0]["workload_identity"]
            elif attack == "service":
                endpoints[1].update(
                    namespace=endpoints[0]["namespace"],
                    service_name=endpoints[0]["service_name"],
                )
            elif attack == "path_id":
                paths[1]["path_id"] = paths[0]["path_id"]
            elif attack == "path_pair":
                paths.append(paths[0] | {"path_id": "same-edge"})
            elif attack == "target":
                paths[0]["target"] = "missing"
            else:
                endpoints.append(
                    endpoints[0]
                    | {
                        "endpoint_id": "unused",
                        "service_name": "unused",
                        "workload_identity": "spiffe://care-link.local/ns/care-link-p4-edge/sa/unused",
                    }
                )
            with self.subTest(attack=attack), self.assertRaises(profiles.ProfileError):
                profiles.validate_profile(value, self.nodes, owners, self.schema)

    def test_bad_transport_namespace_identity_and_external_destinations(self):
        for field, forbidden in (
            ("port", 0),
            ("port", 65536),
            ("port", True),
            ("protocol", "UDP"),
            ("namespace", "*"),
            ("namespace", "kube-system"),
            ("namespace", "care-link-z2"),
            ("workload_identity", "spiffe://care-link.local/p4/edge"),
            ("workload_identity", "spiffe://care-link.local/ns/care-link-p4-edge/sa/*"),
            ("workload_identity", "spiffe://care-link.local/ns/another/sa/edge"),
            ("workload_identity", "spiffe://other.local/ns/care-link-p4-edge/sa/edge"),
        ):
            value = copy.deepcopy(self.profile)
            value["endpoints"][0][field] = forbidden
            with (
                self.subTest(field=field, value=forbidden),
                self.assertRaises(profiles.ProfileError),
            ):
                self.validate(value)
        value = copy.deepcopy(self.profile)
        value["endpoints"][0]["address"] = "https://external.example"
        with self.assertRaises(profiles.ProfileError):
            self.validate(value)

    def test_path_port_is_destination_listener_not_an_arbitrary_grant(self):
        for field, value in (("port", 443), ("protocol", "UDP"), ("target", "edge")):
            malformed = copy.deepcopy(self.profile)
            malformed["paths"][0][field] = value
            with self.assertRaises(profiles.ProfileError):
                self.validate(malformed)

    def test_no_z2_fallback_observer_or_undeclared_authority_edge(self):
        for owner in ("EL-RT", "EL-FALLBACK", "EL-AUDIT", "EL-CONT"):
            value = copy.deepcopy(self.profile)
            value["endpoints"][1].update(owner_ref=owner, namespace="care-link-p4-data")
            value["endpoints"][1]["workload_identity"] = (
                "spiffe://care-link.local/ns/care-link-p4-data/sa/el-broker"
            )
            with self.subTest(owner=owner), self.assertRaises(profiles.ProfileError):
                self.validate(value)

    def test_passive_hop_cannot_launder_an_undeclared_authority_edge(self):
        value = copy.deepcopy(self.profile)
        value["endpoints"][0]["owner_ref"] = "EL-CONT"
        value["endpoints"][1].update(
            owner_ref="EL-STORES",
            namespace="care-link-p4-data",
            workload_identity="spiffe://care-link.local/ns/care-link-p4-data/sa/el-broker",
        )
        with self.assertRaises(profiles.ProfileError):
            self.validate(value)

    def test_kind_must_match_owner_and_sinks_cannot_forward(self):
        value = copy.deepcopy(self.profile)
        value["endpoints"][0]["kind"] = "audit_sink"
        with self.assertRaises(profiles.ProfileError):
            self.validate(value)

    def test_external_approval_ref_is_canonical_metadata_not_permission(self):
        for path in ("/absolute", "../escape", "a/../escape", "a//b", "a\\b", "a/./b"):
            value = copy.deepcopy(self.profile)
            value["approval_ref"]["path"] = path
            with self.subTest(path=path), self.assertRaises(profiles.ProfileError):
                self.validate(value)

    def test_renderer_exact_ports_both_directions_principals_and_attestors(self):
        result = profiles.compile_profile(
            self.profile, self.nodes, self.owners, self.schema
        )
        self.assertFalse(result["runtime_activation_authorized"])
        items = result["manifest"]["items"]
        rules = [item for item in items if item["kind"] == "CiliumNetworkPolicy"]
        self.assertTrue(any(item["spec"].get("egress") for item in rules))
        self.assertTrue(any(item["spec"].get("ingress") for item in rules))
        self.assertFalse(
            any(
                "toEntities" in json.dumps(item) or "toCIDR" in json.dumps(item)
                for item in rules
            )
        )
        policies = [item for item in items if item["kind"] == "AuthorizationPolicy"]
        principals = [
            rule["from"][0]["source"]["principals"][0]
            for item in policies
            for rule in item["spec"].get("rules", [])
        ]
        self.assertIn("care-link.local/ns/care-link-z3/sa/el-broker", principals)
        self.assertFalse(any(value.startswith("spiffe://") for value in principals))
        registrations = [item for item in items if item["kind"] == "ClusterSPIFFEID"]
        self.assertEqual(
            len(registrations), 2
        )  # Existing broker registration is not replaced.
        for item in registrations:
            self.assertIn("namespaceSelector", item["spec"])
            self.assertEqual(len(item["spec"]["workloadSelectorTemplates"]), 2)
        self.assertFalse(
            any(
                item["kind"] in {"Deployment", "Secret", "RoleBinding"}
                for item in items
            )
        )

    def test_bit_identical_under_input_reordering(self):
        other = copy.deepcopy(self.profile)
        other["endpoints"].reverse()
        other["paths"].reverse()
        expected = profiles.compile_profile(
            self.profile, self.nodes, self.owners, self.schema
        )
        self.assertEqual(
            profiles.render(expected),
            profiles.render(
                profiles.compile_profile(other, self.nodes, self.owners, self.schema)
            ),
        )

    def test_graph_delta_marks_changes_not_only_ids(self):
        old = self.validate(self.profile)
        changed = copy.deepcopy(self.profile)
        changed["paths"][0]["purpose"] = "another-fixture-purpose"
        delta = profiles.graph_delta(old, self.validate(changed))
        self.assertEqual(delta["changed_paths"], ["edge-broker"])
        self.assertEqual(delta["added_paths"], [])
        self.assertIn("edge-broker", profiles.render_graph(delta))

    def test_current_model_has_no_selected_profile_or_new_grant(self):
        value = profiles.inventory(TOOLS.parent)
        self.assertEqual(value["profiles"], [])
        self.assertFalse(value["runtime_activation_authorized"])
        self.assertNotIn("EL-CONT", p4.preparation_node(TOOLS.parent, "EL-BROKER")["consumes"])

    def test_exact_resource_diff_exposes_retirements_and_never_claims_live_state(self):
        old = profiles.compile_profile(
            self.profile, self.nodes, self.owners, self.schema
        )
        changed = copy.deepcopy(self.profile)
        changed["paths"][0]["purpose"] = "new-fixture-purpose"
        new = profiles.compile_profile(changed, self.nodes, self.owners, self.schema)
        delta = profiles.manifest_delta(old, new)
        self.assertTrue(delta["removed"] and delta["added"])
        self.assertIn("not_live_inventory", delta["scope"])
        self.assertTrue(
            all(
                item["kind"] not in {"Namespace", "ServiceAccount", "Service"}
                for item in delta["removed"]
            )
        )
        self.assertEqual(profiles.manifest_delta(old, old)["removed"], [])

    def test_all_nested_fields_required_and_template_range_injection_rejected(self):
        for section in ("approval_ref", "endpoints", "paths"):
            value = self.profile[section]
            fields = value[0].keys() if isinstance(value, list) else value.keys()
            for field in fields:
                malformed = copy.deepcopy(self.profile)
                target = (
                    malformed[section][0]
                    if isinstance(value, list)
                    else malformed[section]
                )
                del target[field]
                with (
                    self.subTest(section=section, field=field),
                    self.assertRaises(profiles.ProfileError),
                ):
                    self.validate(malformed)
        for forbidden in (
            "spiffe://care-link.local/ns/care-link-p4-edge/sa/{{ .Pod }}",
            "spiffe://care-link.local/ns/care-link-p4-edge/sa/edge-",
            "spiffe://care-link.local/ns/care-link-z2/sa/el-rt",
        ):
            malformed = copy.deepcopy(self.profile)
            malformed["endpoints"][0]["workload_identity"] = forbidden
            with self.assertRaises(profiles.ProfileError):
                self.validate(malformed)

    def test_missing_consumer_has_precise_denial_and_graph_rejects_wrong_scope(self):
        malformed = copy.deepcopy(self.profile)
        malformed["endpoints"][2]["owner_ref"] = "EL-CONT"
        predecessor = copy.deepcopy(self.nodes)
        predecessor["EL-BROKER"] = p4.preparation_node(TOOLS.parent, "EL-BROKER")
        with self.assertRaisesRegex(
            profiles.ProfileError, "undeclared_or_illegal_authority_edge"
        ):
            profiles.validate_profile(malformed, predecessor, self.owners, self.schema)
        # The scoped approval changes only CONT: other undeclared dispositions fail.
        malformed["endpoints"][2]["owner_ref"] = "EL-PDP-CONSENT"
        with self.assertRaisesRegex(
            profiles.ProfileError, "undeclared_or_illegal_authority_edge"
        ):
            self.validate(malformed)
        changed = self.validate(self.profile)
        changed["profile_id"] = "OTHER"
        with self.assertRaises(profiles.ProfileError):
            profiles.graph_delta(self.profile, changed)

    def test_observer_kind_and_database_sources_are_not_transit_proxies(self):
        for kind, owner in (
            ("audit_sink", "EL-AUDIT"),
            ("database", "EL-STORES"),
            ("key_service", "EL-STORES"),
        ):
            malformed = copy.deepcopy(self.profile)
            malformed["endpoints"][0].update(kind=kind, owner_ref=owner)
            with self.assertRaises(profiles.ProfileError):
                self.validate(malformed)


if __name__ == "__main__":
    unittest.main()
