"""Strict external/DNS candidate helpers. No live fetching, apply or identity minting."""

from __future__ import annotations

import ipaddress
import re
from pathlib import PurePosixPath
from typing import Any

Document = dict[str, Any]
PRIVATE = tuple(
    ipaddress.ip_network(value)
    for value in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
)


def external(endpoint: Document) -> bool:
    return endpoint.get("placement") == "external_vm"


def reference_path(reference: Document) -> bool:
    path = reference["path"]
    return bool(
        PurePosixPath(path).as_posix() == path
        and ".." not in PurePosixPath(path).parts
        and not path.startswith("/")
    )


def canonical_domain(value: str) -> bool:
    return bool(
        len(value) <= 253
        and "." in value
        and all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", part)
            for part in value.split(".")
        )
    )


def dns_name(value: str, trust: str) -> bool:
    return canonical_domain(value) and value.endswith("." + trust)


def validate_external(endpoint: Document, trust: str) -> None:
    from passive_profiles import ProfileError

    try:
        address = ipaddress.IPv4Address(endpoint["address"])
    except ipaddress.AddressValueError:
        raise ProfileError("profile.external_address_invalid") from None
    if (
        not any(address in network for network in PRIVATE)
        or str(address) != endpoint["address"]
    ):
        raise ProfileError("profile.external_address_invalid")
    if not reference_path(endpoint["binding_ref"]):
        raise ProfileError("profile.external_reference_invalid")
    kind, value = endpoint["tls_identity"]["kind"], endpoint["tls_identity"]["value"]
    if kind == "ip":
        valid = value == str(address)
    elif kind == "dns":
        valid = dns_name(value, trust)
    else:
        valid = bool(
            re.fullmatch(
                r"spiffe://" + re.escape(trust) + r"/host/[a-z0-9-]+(?:/[a-z0-9-]+)+",
                value,
            )
        )
    if not valid:
        raise ProfileError("profile.external_tls_identity_invalid")


def validate_dns(profile: Document, endpoints: Document, trust: str) -> None:
    from passive_profiles import ProfileError

    if "dns" not in profile:
        return
    if not canonical_domain(profile["dns"]["cluster_domain"]):
        raise ProfileError("profile.dns_cluster_domain_invalid")
    seen = set()
    pairs = {(path["source"], path["target"]) for path in profile["paths"]}
    for query in profile["dns"]["queries"]:
        target = endpoints.get(query["target"])
        if (
            query["query_name"] in seen
            or not dns_name(query["query_name"], trust)
            or target is None
            or external(target)
            or target["kind"] != "service"
        ):
            raise ProfileError("profile.dns_target_invalid")
        seen.add(query["query_name"])
        for client in query["clients"]:
            source = endpoints.get(client)
            if (
                source is None
                or external(source)
                or source["kind"] != "service"
                or (client, query["target"]) not in pairs
            ):
                raise ProfileError("profile.dns_client_has_no_declared_path")
        query["clients"] = sorted(query["clients"])
    profile["dns"]["queries"] = sorted(
        profile["dns"]["queries"], key=lambda value: value["query_name"]
    )


def external_controls(profile: Document) -> list[Document]:
    """Native receive-side/TLS requirements, not fake Kubernetes resources or readback."""
    endpoints = {endpoint["endpoint_id"]: endpoint for endpoint in profile["endpoints"]}
    result = []
    for eid, target in endpoints.items():
        if not external(target):
            continue
        clients = sorted(
            {
                endpoints[path["source"]]["workload_identity"]
                for path in profile["paths"]
                if path["target"] == eid
            }
        )
        result.append(
            {
                "endpoint_id": eid,
                "owner_ref": target["owner_ref"],
                "kind": target["kind"],
                "address": target["address"],
                "protocol": target["protocol"],
                "port": target["port"],
                "binding_ref": target["binding_ref"],
                "tls_identity": target["tls_identity"],
                "allowed_client_identities": clients,
                "required_peer_authentication": "mutual_verified_tls_not_ip_allowlist_alone",
                "runtime_activation_authorized": False,
                "environment_assurance": "not_assessed",
                "qualification_gaps": [
                    "external.binding_reference_not_read_back",
                    "external.listener_and_tls_not_assessed",
                    "external.receive_side_identity_allowlist_not_assessed",
                ],
            }
        )
    return sorted(result, key=lambda value: value["endpoint_id"])


def dns_controls(profile: Document) -> Document | None:
    if "dns" not in profile:
        return None
    endpoints = {endpoint["endpoint_id"]: endpoint for endpoint in profile["endpoints"]}
    rewrites, fragments = [], []
    for query in profile["dns"]["queries"]:
        target = endpoints[query["target"]]
        fqdn = (
            target["service_name"]
            + "."
            + target["namespace"]
            + ".svc."
            + profile["dns"]["cluster_domain"]
        )
        rewrites.append(
            {
                "query_name": query["query_name"],
                "target_service_fqdn": fqdn,
                "clients": query["clients"],
            }
        )
        fragments.append("rewrite stop name exact " + query["query_name"] + " " + fqdn)
    return {
        "resolver_namespace": profile["dns"]["resolver_namespace"],
        "resolver_labels": profile["dns"]["resolver_labels"],
        "cluster_domain": profile["dns"]["cluster_domain"],
        "rewrites": rewrites,
        "candidate_corefile_fragment": "\n".join(fragments) + "\n",
        "runtime_activation_authorized": False,
        "environment_assurance": "not_assessed",
        "qualification_gaps": [
            "dns.live_resolver_configuration_not_read_back",
            "dns.rewrite_plugin_and_resolution_not_assessed",
            "dns.tls_name_and_service_binding_not_assessed",
        ],
    }
