"""Strict demo candidate transport validation, not a second authority graph.

No external approval fetch, network access, live apply, token mint or grant occurs.
All candidate paths are checked against the authoritative element inventory.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any

from jsonschema import Draft202012Validator
from passive_external import (
    dns_controls,
    external,
    external_controls,
    validate_dns,
    validate_external,
)

Document = dict[str, Any]
LEGAL = {
    "proposer": {"enforcer", "observer"},
    "enforcer": {"disposer", "sourced_truth", "human_authority", "observer"},
    "disposer": {"sourced_truth", "observer"},
    "sourced_truth": {"observer"},
    "human_authority": {"observer"},
    "fallback": set(),
    "control": {
        "proposer",
        "enforcer",
        "disposer",
        "sourced_truth",
        "human_authority",
        "observer",
    },
    "observer": set(),
}
IDENTITY = re.compile(
    r"^spiffe://(?P<trust>[a-z0-9]+(?:[.-][a-z0-9]+)*)/ns/"
    r"(?P<namespace>[a-z][a-z0-9-]*)/sa/(?P<account>[a-z][a-z0-9-]*)$"
)


class ProfileError(ValueError):
    """Safe deterministic error code; profile contents need not enter diagnostics."""


def identity_parts(endpoint: Document) -> dict[str, str]:
    match = IDENTITY.fullmatch(endpoint["workload_identity"])
    if match is None:
        raise ProfileError("profile.unsupported_mesh_identity")
    parts = match.groupdict()
    if (
        len(parts["trust"]) > 253
        or any(len(label) > 63 for label in parts["trust"].split("."))
        or not re.fullmatch(r"[a-z](?:[a-z0-9-]{0,38}[a-z0-9])?", parts["account"])
    ):
        raise ProfileError("profile.unsupported_mesh_identity")
    return parts


def existing_endpoint(endpoint: Document, nodes: Document) -> bool:
    if external(endpoint):
        return False
    owner = nodes[endpoint["owner_ref"]]
    parts = identity_parts(endpoint)
    return bool(
        owner.get("authority_class")
        and owner["zone"] not in {"Z2", "CROSS"}
        and endpoint["namespace"] == "care-link-" + owner["zone"].lower()
        and parts["account"] == owner["id"].lower()
    )


def _authority_edge(source: Document, target: Document) -> None:
    left, right = source.get("authority_class"), target.get("authority_class")
    if (
        left
        and right
        and source["id"] != target["id"]
        and (target["id"] not in source.get("consumes", ()) or right not in LEGAL[left])
    ):
        raise ProfileError("profile.undeclared_or_illegal_authority_edge")


def validate_profile(
    raw: object,
    nodes: Document,
    bound_owners: set[str],
    schema: Document,
) -> Document:
    profile_schema = {
        "$defs": schema.get("$defs", {}),
        "$ref": "#/$defs/deployment_profile",
    }
    if list(Draft202012Validator(profile_schema).iter_errors(raw)):
        raise ProfileError("profile.schema_invalid")
    value = copy.deepcopy(raw)
    approval_path = value["approval_ref"]["path"]
    if (
        PurePosixPath(approval_path).as_posix() != approval_path
        or ".." in PurePosixPath(approval_path).parts
        or approval_path.startswith("/")
    ):
        raise ProfileError("profile.approval_reference_not_canonical")
    endpoints: Document = {}
    identities, services, trusts = set(), set(), set()
    for endpoint in value["endpoints"]:
        eid, owner_ref = endpoint["endpoint_id"], endpoint["owner_ref"]
        if eid in endpoints or owner_ref not in nodes or owner_ref not in bound_owners:
            raise ProfileError("profile.unknown_or_duplicate_endpoint_owner")
        owner = nodes[owner_ref]
        authority = owner.get("authority_class")
        if authority is not None and authority not in LEGAL:
            raise ProfileError("profile.unknown_authority_class")
        if owner["zone"] == "Z2" or authority in {"proposer", "fallback"}:
            raise ProfileError("profile.protected_owner")
        if (endpoint["kind"] == "audit_sink") != (authority == "observer"):
            raise ProfileError("profile.audit_kind_owner_mismatch")
        if endpoint["kind"] in {"database", "key_service"} and authority is not None:
            raise ProfileError("profile.passive_store_has_authority_owner")
        if external(endpoint):
            coordinate = (endpoint["address"], endpoint["port"])
            if coordinate in services:
                raise ProfileError("profile.ambiguous_endpoint")
            services.add(coordinate)
            endpoints[eid] = endpoint
            continue
        parts = identity_parts(endpoint)
        if (
            parts["namespace"] != endpoint["namespace"]
            or parts["namespace"] == "care-link-z2"
        ):
            raise ProfileError("profile.identity_namespace_mismatch")
        if not endpoint["namespace"].startswith(
            "care-link-p4-"
        ) and not existing_endpoint(endpoint, nodes):
            raise ProfileError("profile.unscoped_existing_namespace")
        coordinate = (endpoint["namespace"], endpoint["service_name"])
        if endpoint["workload_identity"] in identities or coordinate in services:
            raise ProfileError("profile.ambiguous_endpoint")
        identities.add(endpoint["workload_identity"])
        services.add(coordinate)
        trusts.add(parts["trust"])
        endpoints[eid] = endpoint
    if len(trusts) != 1:
        raise ProfileError("profile.mixed_trust_domains")
    # A binding cannot relabel a pre-existing canonical authority identity as a
    # passive/new workload, even if its namespace/service selectors look plausible.
    trust = next(iter(trusts))
    canonical = {
        f"spiffe://{trust}/ns/care-link-{node['zone'].lower()}/sa/{node['id'].lower()}": node[
            "id"
        ]
        for node in nodes.values()
        if node.get("authority_class")
    }
    for endpoint in endpoints.values():
        if external(endpoint):
            validate_external(endpoint, trust)
            identity = (
                endpoint["tls_identity"]["kind"],
                endpoint["tls_identity"]["value"],
            )
            if identity in identities:
                raise ProfileError("profile.ambiguous_endpoint")
            identities.add(identity)
            continue
        owner = canonical.get(endpoint["workload_identity"])
        if owner is not None and owner != endpoint["owner_ref"]:
            raise ProfileError("profile.identity_owner_mismatch")
    path_ids, pairs, used = set(), set(), set()
    adjacency: dict[str, list[str]] = {key: [] for key in endpoints}
    for path in value["paths"]:
        source, target = endpoints.get(path["source"]), endpoints.get(path["target"])
        if source is None or target is None or source is target:
            raise ProfileError("profile.invalid_path_endpoint")
        pair = (path["source"], path["target"])
        if path["path_id"] in path_ids or pair in pairs:
            raise ProfileError("profile.duplicate_path")
        if (path["protocol"], path["port"]) != (target["protocol"], target["port"]):
            raise ProfileError("profile.path_listener_mismatch")
        if nodes[source["owner_ref"]].get("authority_class") == "observer":
            raise ProfileError("profile.observer_must_be_sink")
        if source["kind"] in {"database", "key_service", "audit_sink"}:
            raise ProfileError("profile.passive_sink_cannot_forward")
        _authority_edge(nodes[source["owner_ref"]], nodes[target["owner_ref"]])
        path_ids.add(path["path_id"])
        pairs.add(pair)
        used.update(pair)
        adjacency[path["source"]].append(path["target"])
    if used != endpoints.keys():
        raise ProfileError("profile.unused_endpoint")
    # Also typecheck paths through unclassed transit services. Otherwise a passive
    # hop could launder a forbidden or undeclared authority-bearing destination.
    for start, endpoint in endpoints.items():
        owner = nodes[endpoint["owner_ref"]]
        if not owner.get("authority_class"):
            continue
        pending, seen = list(adjacency[start]), {start}
        while pending:
            current = pending.pop()
            if current in seen:
                continue
            seen.add(current)
            target = nodes[endpoints[current]["owner_ref"]]
            if target.get("authority_class"):
                _authority_edge(owner, target)
            else:
                pending.extend(adjacency[current])
    validate_dns(value, endpoints, trust)
    value["endpoints"] = sorted(
        value["endpoints"], key=lambda item: item["endpoint_id"]
    )
    value["paths"] = sorted(value["paths"], key=lambda item: item["path_id"])
    return value


def render(value: Document) -> bytes:
    return (
        json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n"
    ).encode()


def graph_delta(before: Document | None, after: Document) -> Document:
    if before is not None and before["profile_id"] != after["profile_id"]:
        raise ProfileError("profile.delta_scope_mismatch")

    def keyed(value, key, identity):
        return {item[identity]: item for item in value[key]} if value else {}

    old_paths, new_paths = (
        keyed(before, "paths", "path_id"),
        keyed(after, "paths", "path_id"),
    )
    old_endpoints, new_endpoints = (
        keyed(before, "endpoints", "endpoint_id"),
        keyed(after, "endpoints", "endpoint_id"),
    )
    return {
        "profile_id": after["profile_id"],
        "baseline": "explicit_candidate_not_live_inventory",
        "added_paths": sorted(new_paths.keys() - old_paths.keys()),
        "removed_paths": sorted(old_paths.keys() - new_paths.keys()),
        "changed_paths": sorted(
            key
            for key in old_paths.keys() & new_paths.keys()
            if old_paths[key] != new_paths[key]
        ),
        "added_endpoints": sorted(new_endpoints.keys() - old_endpoints.keys()),
        "removed_endpoints": sorted(old_endpoints.keys() - new_endpoints.keys()),
        "changed_endpoints": sorted(
            key
            for key in old_endpoints.keys() & new_endpoints.keys()
            if old_endpoints[key] != new_endpoints[key]
        ),
        "before": before,
        "after": after,
        "dns_change": {
            "before": before.get("dns") if before else None,
            "after": after.get("dns"),
        },
    }


def render_graph(delta: Document) -> str:
    lines = [
        "# Candidate transport graph delta",
        "",
        "Not live inventory or activation approval.",
        "",
    ]
    for change in ("added", "removed", "changed"):
        for path_id in delta[change + "_paths"]:
            value = delta["before"] if change == "removed" else delta["after"]
            path = next(item for item in value["paths"] if item["path_id"] == path_id)

            def safe(value):
                return json.dumps(value, sort_keys=True, ensure_ascii=True).replace(
                    "`", r"\u0060"
                )

            lines.append(f"- {change}: `{safe(path)}`")
            if change == "changed":
                prior = next(
                    item
                    for item in delta["before"]["paths"]
                    if item["path_id"] == path_id
                )
                lines.append(f"  - before: `{safe(prior)}`")
        for endpoint_id in delta[change + "_endpoints"]:
            value = delta["before"] if change == "removed" else delta["after"]
            endpoint = next(
                item
                for item in value["endpoints"]
                if item["endpoint_id"] == endpoint_id
            )
            lines.append(
                f"- {change} endpoint: `{json.dumps(endpoint, sort_keys=True)}`"
            )
            if change == "changed":
                prior = next(
                    item
                    for item in delta["before"]["endpoints"]
                    if item["endpoint_id"] == endpoint_id
                )
                lines.append(f"  - before: `{json.dumps(prior, sort_keys=True)}`")
    if delta["dns_change"]["before"] != delta["dns_change"]["after"]:
        lines.append(
            "- changed DNS candidate (not a destination grant): `"
            + json.dumps(delta["dns_change"], sort_keys=True).replace("`", r"\u0060")
            + "`"
        )
    return "\n".join(lines) + "\n"


def compile_profile(
    raw: object, nodes: Document, bound_owners: set[str], schema: Document
) -> Document:
    from passive_profile_render import manifests

    value = validate_profile(raw, nodes, bound_owners, schema)
    delta = graph_delta(None, value)
    return {
        "profile": value,
        "profile_sha256": hashlib.sha256(render(value)).hexdigest(),
        "runtime_activation_authorized": False,
        "environment_assurance": "not_assessed",
        "external_controls": external_controls(value),
        "dns_controls": dns_controls(value),
        "manifest": {
            "apiVersion": "v1",
            "kind": "List",
            "items": manifests(value, nodes),
        },
        "graph_delta": delta,
        "graph_markdown": render_graph(delta),
    }


def manifest_delta(before: Document | None, after: Document) -> Document:
    """Exact candidate resource changes, never a live inventory/reconcile command."""
    if (
        before is not None
        and before["profile"]["profile_id"] != after["profile"]["profile_id"]
    ):
        raise ProfileError("profile.delta_scope_mismatch")

    def keyed(value):
        items = value["manifest"]["items"] if value else []
        identities = [
            (
                item["kind"],
                item["metadata"].get("namespace", ""),
                item["metadata"]["name"],
            )
            for item in items
        ]
        if len(identities) != len(set(identities)):
            raise ProfileError("profile.ambiguous_delta_resource")
        return dict(zip(identities, items, strict=True))

    old, new = keyed(before), keyed(after)

    def external_keyed(value):
        items = value.get("external_controls", []) if value else []
        if len({item["endpoint_id"] for item in items}) != len(items):
            raise ProfileError("profile.ambiguous_external_delta")
        return {item["endpoint_id"]: item for item in items}

    old_external, new_external = external_keyed(before), external_keyed(after)
    return {
        "scope": "explicit_candidate_baseline_not_live_inventory",
        "added": [new[key] for key in sorted(new.keys() - old.keys())],
        "removed": [old[key] for key in sorted(old.keys() - new.keys())],
        "changed": [
            {"before": old[key], "after": new[key]}
            for key in sorted(old.keys() & new.keys())
            if old[key] != new[key]
        ],
        "external_controls": {
            "added": [
                new_external[key]
                for key in sorted(new_external.keys() - old_external.keys())
            ],
            "removed": [
                old_external[key]
                for key in sorted(old_external.keys() - new_external.keys())
            ],
            "changed": [
                {"before": old_external[key], "after": new_external[key]}
                for key in sorted(old_external.keys() & new_external.keys())
                if old_external[key] != new_external[key]
            ],
        },
        "dns_controls": {
            "before": before.get("dns_controls") if before else None,
            "after": after.get("dns_controls"),
        },
    }


def inventory(root: Path) -> Document:
    schema_path = root / "model/meta/binding.schema.json"
    schema = json.loads(schema_path.read_bytes())
    paths = [
        schema_path,
        root / "tools/passive_profiles.py",
        root / "tools/passive_profile_render.py",
        root / "tools/passive_external.py",
        root / "tools/build_passive_profiles.py",
        *sorted((root / "model/elements").glob("*.json")),
        *sorted((root / "model/bindings").glob("*.json")),
    ]
    nodes = {
        value["id"]: value
        for value in (
            json.loads(path.read_bytes())
            for path in paths
            if path.parent.name == "elements"
        )
    }
    results, seen, namespaces = [], set(), set()
    dns_names, external_addresses, external_identities = set(), set(), set()
    for path in paths:
        if path.parent.name != "bindings":
            continue
        binding = json.loads(path.read_bytes())
        if list(Draft202012Validator(schema).iter_errors(binding)):
            raise ProfileError("profile.binding_schema_invalid")
        if binding.get("deployment_profiles") and binding["status"] != "active":
            raise ProfileError("profile.withdrawn_binding_has_candidates")
        for raw in binding.get("deployment_profiles", []):
            if raw["profile_id"] in seen:
                raise ProfileError("profile.duplicate_profile_id")
            seen.add(raw["profile_id"])
            compiled = compile_profile(raw, nodes, set(binding["binds"]), schema)
            owned_namespaces = {
                endpoint["namespace"]
                for endpoint in compiled["profile"]["endpoints"]
                if not external(endpoint) and not existing_endpoint(endpoint, nodes)
            }
            if namespaces & owned_namespaces:
                raise ProfileError("profile.overlapping_candidate_namespaces")
            candidate_dns = {
                query["query_name"]
                for query in compiled["profile"].get("dns", {}).get("queries", [])
            }
            candidate_addresses = {
                (endpoint["address"], endpoint["port"])
                for endpoint in compiled["profile"]["endpoints"]
                if external(endpoint)
            }
            candidate_identities = {
                (endpoint["tls_identity"]["kind"], endpoint["tls_identity"]["value"])
                for endpoint in compiled["profile"]["endpoints"]
                if external(endpoint)
            }
            if (
                dns_names & candidate_dns
                or external_addresses & candidate_addresses
                or external_identities & candidate_identities
            ):
                raise ProfileError("profile.overlapping_external_or_dns_candidates")
            dns_names.update(candidate_dns)
            external_addresses.update(candidate_addresses)
            external_identities.update(candidate_identities)
            namespaces.update(owned_namespaces)
            results.append(compiled)
    return {
        "schema_version": "1.0.0",
        "content_class": "stub",
        "population": "synthetic",
        "environment": "demo",
        "runtime_activation_authorized": False,
        "environment_assurance": "not_assessed",
        "release_ceiling": "DEMO_MODEL_ONLY",
        "profiles": sorted(results, key=lambda value: value["profile"]["profile_id"]),
        "input_hashes": {
            path.relative_to(root).as_posix(): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in paths
        },
    }
