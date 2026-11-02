"""Approved external/DNS candidate scope, never live binding/activation evidence."""

import copy
import importlib
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

TOOLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
sys.path.insert(0, str(TOOLS / "tests"))
profiles = importlib.import_module("passive_profiles")
base_fixtures = importlib.import_module("test_passive_profiles")
fixture, nodes = base_fixtures.fixture, base_fixtures.nodes


def external_fixture():
    value = fixture()
    value["endpoints"].append(
        {
            "placement": "external_vm",
            "endpoint_id": "audit-vm",
            "owner_ref": "EL-AUDIT",
            "kind": "audit_sink",
            "address": "10.77.0.20",
            "protocol": "TCP",
            "port": 8443,
            "tls_identity": {
                "kind": "spiffe",
                "value": "spiffe://care-link.local/host/linux/audit-writer",
            },
            "binding_ref": {
                "repository": "fixture-only",
                "path": "review/audit-binding.json",
                "sha256": "b" * 64,
            },
        }
    )
    value["paths"].append(
        {
            "path_id": "broker-audit-vm",
            "source": "broker",
            "target": "audit-vm",
            "protocol": "TCP",
            "port": 8443,
            "purpose": "synthetic-audit",
        }
    )
    value["dns"] = {
        "cluster_domain": "cluster.local",
        "resolver_namespace": "kube-system",
        "resolver_labels": {"k8s-app": "kube-dns"},
        "queries": [
            {
                "query_name": "p4-plan.care-link.local",
                "target": "plan",
                "clients": ["broker"],
            }
        ],
    }
    return value


class ExternalProfilesTests(unittest.TestCase):
    def setUp(self):
        self.nodes, self.value = nodes(), external_fixture()
        self.schema = json.loads(
            (TOOLS.parent / "model/meta/binding.schema.json").read_bytes()
        )

    def compile(self, value=None):
        return profiles.compile_profile(
            value or self.value, self.nodes, set(self.nodes), self.schema
        )

    def test_external_is_not_a_pod_or_a_live_grant(self):
        result = self.compile()
        self.assertFalse(result["runtime_activation_authorized"])
        control = result["external_controls"][0]
        self.assertEqual(control["address"], "10.77.0.20")
        self.assertEqual(
            control["allowed_client_identities"],
            ["spiffe://care-link.local/ns/care-link-z3/sa/el-broker"],
        )
        self.assertEqual(control["environment_assurance"], "not_assessed")
        self.assertTrue(control["qualification_gaps"])
        self.assertEqual(
            control["binding_ref"], self.value["endpoints"][-1]["binding_ref"]
        )
        items = result["manifest"]["items"]
        self.assertFalse(
            any(
                item["kind"] in {"Service", "ServiceAccount", "ClusterSPIFFEID"}
                and "audit-vm" in item["metadata"]["name"]
                for item in items
            )
        )
        out = [
            item
            for item in items
            if item["kind"] == "CiliumNetworkPolicy"
            and item["metadata"]["name"].endswith("broker-audit-vm-out")
        ]
        self.assertEqual(out[0]["spec"]["egress"][0]["toCIDR"], ["10.77.0.20/32"])
        self.assertNotIn("toEndpoints", out[0]["spec"]["egress"][0])

    def test_exact_dns_does_not_authorize_a_destination(self):
        result = self.compile()
        dns = result["dns_controls"]
        self.assertEqual(
            dns["rewrites"][0]["target_service_fqdn"],
            "plan.care-link-p4-data.svc.cluster.local",
        )
        self.assertIn(
            "rewrite stop name exact p4-plan.care-link.local "
            "plan.care-link-p4-data.svc.cluster.local",
            dns["candidate_corefile_fragment"],
        )
        rules = [
            item
            for item in result["manifest"]["items"]
            if item["kind"] == "CiliumNetworkPolicy"
            and item["metadata"]["name"].endswith("broker-dns")
        ]
        allowed = rules[0]["spec"]["egress"][0]
        self.assertEqual(
            allowed["toEndpoints"],
            [
                {
                    "matchLabels": {
                        "k8s:io.kubernetes.pod.namespace": "kube-system",
                        "k8s:k8s-app": "kube-dns",
                    }
                }
            ],
        )
        self.assertEqual(
            allowed["toPorts"][0]["rules"],
            {"dns": [{"matchName": "p4-plan.care-link.local"}]},
        )
        self.assertEqual(
            {port["protocol"] for port in allowed["toPorts"][0]["ports"]},
            {"UDP", "TCP"},
        )
        self.assertNotIn("toFQDNs", json.dumps(rules))

    def test_required_external_fields_are_closed(self):
        endpoint = self.value["endpoints"][-1]
        for field in endpoint:
            value = copy.deepcopy(self.value)
            del value["endpoints"][-1][field]
            with self.subTest(field=field), self.assertRaises(profiles.ProfileError):
                self.compile(value)
        for field, item in (
            ("namespace", "care-link-p4-fake"),
            ("workload_identity", "spiffe://care-link.local/ns/fake/sa/fake"),
            ("bypass", True),
            ("source_cidr", "0.0.0.0/0"),
        ):
            value = copy.deepcopy(self.value)
            value["endpoints"][-1][field] = item
            with self.subTest(field=field), self.assertRaises(profiles.ProfileError):
                self.compile(value)

    def test_external_address_is_one_canonical_private_ipv4(self):
        for address in (
            "0.0.0.0",
            "127.0.0.1",
            "169.254.1.1",
            "8.8.8.8",
            "100.64.1.1",
            "224.0.0.1",
            "10.77.0.20/32",
            "https://10.77.0.20",
            "10.077.0.20",
            "::1",
            "*",
            "192.0.2.1",
        ):
            value = copy.deepcopy(self.value)
            value["endpoints"][-1]["address"] = address
            with (
                self.subTest(address=address),
                self.assertRaises(profiles.ProfileError),
            ):
                self.compile(value)

    def test_vm_is_only_a_passive_existing_dependency(self):
        for kind, owner in (
            ("service", "EL-AUDIT"),
            ("database", "EL-STORES"),
            ("key_service", "EL-BROKER"),
            ("audit_sink", "EL-RT"),
            ("audit_sink", "EL-STATIC"),
            ("key_service", "EL-AUDIT"),
        ):
            value = copy.deepcopy(self.value)
            value["endpoints"][-1].update(kind=kind, owner_ref=owner)
            with (
                self.subTest(kind=kind, owner=owner),
                self.assertRaises(profiles.ProfileError),
            ):
                self.compile(value)
        value = copy.deepcopy(self.value)
        value["paths"].append(
            {
                "path_id": "observer-out",
                "source": "audit-vm",
                "target": "plan",
                "protocol": "TCP",
                "port": 8443,
                "purpose": "forbidden",
            }
        )
        with self.assertRaises(profiles.ProfileError):
            self.compile(value)

    def test_tls_identities_are_exact_and_do_not_relabel_cluster_identity(self):
        for kind, identity in (
            ("spiffe", "spiffe://other.local/host/linux/audit"),
            ("spiffe", "spiffe://care-link.local/ns/care-link-z3/sa/el-broker"),
            ("spiffe", "spiffe://care-link.local/host/*"),
            ("ip", "10.77.0.21"),
            ("dns", "*.care-link.local"),
            ("dns", "attacker.example"),
            ("dns", "https://audit.care-link.local"),
        ):
            value = copy.deepcopy(self.value)
            value["endpoints"][-1]["tls_identity"] = {"kind": kind, "value": identity}
            with (
                self.subTest(identity=identity),
                self.assertRaises(profiles.ProfileError),
            ):
                self.compile(value)
        for identity in (
            {"kind": "ip", "value": "10.77.0.20"},
            {"kind": "dns", "value": "audit.care-link.local"},
        ):
            value = copy.deepcopy(self.value)
            value["endpoints"][-1]["tls_identity"] = identity
            self.compile(value)

    def test_binding_reference_and_endpoint_coordinates_cannot_escape_or_alias(self):
        for path in ("../secret", "/absolute", "review//binding.json"):
            value = copy.deepcopy(self.value)
            value["endpoints"][-1]["binding_ref"]["path"] = path
            with self.subTest(path=path), self.assertRaises(profiles.ProfileError):
                self.compile(value)
        value = copy.deepcopy(self.value)
        value["endpoints"].append(
            value["endpoints"][-1] | {"endpoint_id": "duplicate-vm"}
        )
        value["paths"].append(
            value["paths"][-1]
            | {"path_id": "duplicate-target", "target": "duplicate-vm"}
        )
        with self.assertRaises(profiles.ProfileError):
            self.compile(value)

    def test_dns_inputs_cannot_create_wildcard_external_or_protected_access(self):
        for attack in (
            "query",
            "duplicate_query",
            "target",
            "external_target",
            "client",
            "duplicate_client",
            "resolver",
            "labels",
            "no_path",
            "unknown_field",
            "cluster_domain",
        ):
            value = copy.deepcopy(self.value)
            dns, query = value["dns"], value["dns"]["queries"][0]
            if attack == "query":
                query["query_name"] = "*.care-link.local"
            elif attack == "duplicate_query":
                dns["queries"].append(copy.deepcopy(query))
            elif attack == "target":
                query["target"] = "unknown"
            elif attack == "external_target":
                query["target"] = "audit-vm"
            elif attack == "client":
                query["clients"] = ["unknown"]
            elif attack == "duplicate_client":
                query["clients"] *= 2
            elif attack == "resolver":
                dns["resolver_namespace"] = "care-link-z2"
            elif attack == "labels":
                dns["resolver_labels"] = {}
            elif attack == "no_path":
                query["clients"] = ["edge"]
            elif attack == "cluster_domain":
                dns["cluster_domain"] = "x.local\nforward . attacker.invalid"
            else:
                dns["bypass"] = True
            with self.subTest(attack=attack), self.assertRaises(profiles.ProfileError):
                self.compile(value)

    def test_dns_and_external_deltas_are_explicit_and_deterministic(self):
        result = self.compile()
        reversed_value = copy.deepcopy(self.value)
        reversed_value["endpoints"].reverse()
        reversed_value["paths"].reverse()
        self.assertEqual(
            profiles.render(result), profiles.render(self.compile(reversed_value))
        )
        before = self.compile(fixture())
        delta = profiles.manifest_delta(before, result)
        self.assertEqual(
            delta["external_controls"]["added"], result["external_controls"]
        )
        self.assertEqual(delta["dns_controls"]["before"], None)
        self.assertEqual(delta["dns_controls"]["after"], result["dns_controls"])
        removed = profiles.manifest_delta(result, before)
        self.assertEqual(
            removed["external_controls"]["removed"], result["external_controls"]
        )
        self.assertEqual(removed["dns_controls"]["after"], None)

    def test_dns_required_inputs_and_external_control_aliases_are_rejected(self):
        for field in self.value["dns"]:
            malformed = copy.deepcopy(self.value)
            del malformed["dns"][field]
            with self.subTest(field=field), self.assertRaises(profiles.ProfileError):
                self.compile(malformed)
        current = self.compile()
        malformed = copy.deepcopy(current)
        malformed["external_controls"] *= 2
        with self.assertRaises(profiles.ProfileError):
            profiles.manifest_delta(malformed, current)

    def test_key_service_is_passive_and_does_not_become_an_authority_node(self):
        value = copy.deepcopy(self.value)
        value["endpoints"][-1].update(kind="key_service", owner_ref="EL-STORES")
        value["endpoints"][-1]["tls_identity"] = {"kind": "ip", "value": "10.77.0.20"}
        result = self.compile(value)
        self.assertEqual(result["external_controls"][0]["kind"], "key_service")
        self.assertNotIn("authority_class", result["external_controls"][0])
        self.assertNotIn("EL-CONT", base_fixtures.p4.preparation_node(TOOLS.parent, "EL-BROKER")["consumes"])

    def test_catalog_cannot_merge_conflicting_external_or_dns_candidates(self):
        for attack in ("address", "dns", "identity"):
            with (
                self.subTest(attack=attack),
                tempfile.TemporaryDirectory() as temporary,
            ):
                root = pathlib.Path(temporary)
                shutil.copytree(TOOLS.parent / "model", root / "model")
                (root / "tools").mkdir()
                for file in (
                    "passive_profiles.py",
                    "passive_profile_render.py",
                    "passive_external.py",
                    "build_passive_profiles.py",
                ):
                    shutil.copyfile(TOOLS / file, root / "tools" / file)
                first, second = copy.deepcopy(self.value), copy.deepcopy(self.value)
                second["profile_id"] = "P4-SECOND-TEST-ONLY"
                for endpoint in second["endpoints"]:
                    if endpoint.get("namespace", "").startswith("care-link-p4-"):
                        old = endpoint["namespace"]
                        endpoint["namespace"] = old.replace("p4-", "p4-other-")
                        endpoint["workload_identity"] = endpoint[
                            "workload_identity"
                        ].replace(old, endpoint["namespace"])
                if attack != "address":
                    second["endpoints"][-1]["address"] = "10.77.0.21"
                if attack != "dns":
                    second["dns"]["queries"][0]["query_name"] = "other.care-link.local"
                if attack != "identity":
                    second["endpoints"][-1]["tls_identity"]["value"] = (
                        "spiffe://care-link.local/host/linux/other-audit"
                    )
                binding = json.loads(
                    (root / "model/bindings/BND-STORES.json").read_bytes()
                )
                binding["binds"] = sorted(self.nodes)
                binding["deployment_profiles"] = [first, second]
                (root / "model/bindings/BND-STORES.json").write_text(
                    json.dumps(binding)
                )
                with self.assertRaisesRegex(
                    profiles.ProfileError, "overlapping_external_or_dns"
                ):
                    profiles.inventory(root)


if __name__ == "__main__":
    unittest.main()
