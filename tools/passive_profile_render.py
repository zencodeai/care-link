"""Render candidate cluster controls from already validated passive profiles.

No live reconciliation, implicit infrastructure/DNS exceptions, workload image,
credential, external address, SVID lifetime selection or activation is supplied.
"""

from __future__ import annotations

import hashlib
from typing import Any

from passive_external import external
from passive_profiles import existing_endpoint, identity_parts, render

Document = dict[str, Any]


def manifests(profile: Document, nodes: Document) -> list[Document]:
    digest = hashlib.sha256(render(profile)).hexdigest()
    prefix = "p4-" + digest[:12]
    by_id = {value["endpoint_id"]: value for value in profile["endpoints"]}

    def labels(endpoint):
        if existing_endpoint(endpoint, nodes):
            return {"care-link.io/workload": endpoint["owner_ref"]}
        return {
            "care-link.io/p4-profile": profile["profile_id"],
            "care-link.io/p4-endpoint": endpoint["endpoint_id"],
            "care-link.io/model-element": endpoint["owner_ref"],
        }

    def cilium_selector(endpoint, *, namespace=False):
        result = {"k8s:" + key: value for key, value in labels(endpoint).items()}
        if namespace:
            result["k8s:io.kubernetes.pod.namespace"] = endpoint["namespace"]
        return {"matchLabels": result}

    def resource(kind, version, name, namespace, spec):
        return {
            "apiVersion": version,
            "kind": kind,
            "metadata": {
                "name": prefix + "-" + name,
                "namespace": namespace,
                "annotations": {"care-link.io/candidate-profile-sha256": digest},
            },
            "spec": spec,
        }

    result: list[Document] = []
    new_namespaces = sorted(
        {
            e["namespace"]
            for e in by_id.values()
            if not external(e) and not existing_endpoint(e, nodes)
        }
    )
    for namespace in new_namespaces:
        result.append(
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {
                    "name": namespace,
                    "labels": {
                        "istio-injection": "enabled",
                        "care-link.io/environment": profile["environment"],
                        "care-link.io/content-class": profile["content_class"],
                        "care-link.io/population": profile["population"],
                    },
                },
            }
        )
        result.extend(
            (
                resource(
                    "CiliumNetworkPolicy",
                    "cilium.io/v2",
                    "default-deny",
                    namespace,
                    {"endpointSelector": {}, "ingress": [], "egress": []},
                ),
                resource(
                    "PeerAuthentication",
                    "security.istio.io/v1",
                    "strict-mtls",
                    namespace,
                    {"mtls": {"mode": "STRICT"}},
                ),
                resource(
                    "AuthorizationPolicy",
                    "security.istio.io/v1",
                    "default-deny",
                    namespace,
                    {"action": "ALLOW", "rules": []},
                ),
            )
        )
    for endpoint in by_id.values():
        if external(endpoint):
            continue
        eid, namespace = endpoint["endpoint_id"], endpoint["namespace"]
        if existing_endpoint(endpoint, nodes):
            # These are endpoint-scoped additional controls, never a replacement
            # namespace, service account, registration or policy inventory for P3.
            result.extend(
                (
                    resource(
                        "CiliumNetworkPolicy",
                        "cilium.io/v2",
                        eid + "-deny",
                        namespace,
                        {
                            "endpointSelector": cilium_selector(endpoint),
                            "ingress": [],
                            "egress": [],
                        },
                    ),
                    resource(
                        "PeerAuthentication",
                        "security.istio.io/v1",
                        eid + "-mtls",
                        namespace,
                        {
                            "selector": {"matchLabels": labels(endpoint)},
                            "mtls": {"mode": "STRICT"},
                        },
                    ),
                    resource(
                        "AuthorizationPolicy",
                        "security.istio.io/v1",
                        eid + "-deny",
                        namespace,
                        {
                            "selector": {"matchLabels": labels(endpoint)},
                            "action": "ALLOW",
                            "rules": [],
                        },
                    ),
                )
            )
            continue
        account = identity_parts(endpoint)["account"]
        result.extend(
            (
                {
                    "apiVersion": "v1",
                    "kind": "ServiceAccount",
                    "metadata": {
                        "name": account,
                        "namespace": namespace,
                        "labels": labels(endpoint),
                    },
                    "automountServiceAccountToken": False,
                },
                {
                    "apiVersion": "v1",
                    "kind": "Service",
                    "metadata": {
                        "name": endpoint["service_name"],
                        "namespace": namespace,
                        "labels": {
                            **labels(endpoint),
                            "care-link.io/binding-kind": endpoint["kind"],
                        },
                    },
                    "spec": {
                        "type": "ClusterIP",
                        "selector": labels(endpoint),
                        "ports": [
                            {
                                "name": "tcp-main",
                                "protocol": endpoint["protocol"],
                                "port": endpoint["port"],
                                "targetPort": endpoint["port"],
                            }
                        ],
                    },
                },
                {
                    "apiVersion": "spire.spiffe.io/v1alpha1",
                    "kind": "ClusterSPIFFEID",
                    "metadata": {
                        "name": prefix + "-" + eid,
                        "annotations": {
                            "care-link.io/candidate-profile-sha256": digest
                        },
                    },
                    "spec": {
                        "spiffeIDTemplate": endpoint["workload_identity"],
                        "namespaceSelector": {
                            "matchLabels": {"kubernetes.io/metadata.name": namespace}
                        },
                        "podSelector": {
                            "matchLabels": {
                                **labels(endpoint),
                                "spiffe.io/spire-managed-identity": "true",
                            }
                        },
                        "workloadSelectorTemplates": [
                            f"k8s:ns:{namespace}",
                            f"k8s:sa:{account}",
                        ],
                    },
                },
            )
        )
    for path in profile["paths"]:
        source, target = by_id[path["source"]], by_id[path["target"]]
        port = {"ports": [{"protocol": path["protocol"], "port": str(path["port"])}]}
        if external(target):
            result.append(
                resource(
                    "CiliumNetworkPolicy",
                    "cilium.io/v2",
                    path["path_id"] + "-out",
                    source["namespace"],
                    {
                        "endpointSelector": cilium_selector(source),
                        "egress": [
                            {"toCIDR": [target["address"] + "/32"], "toPorts": [port]}
                        ],
                    },
                )
            )
            continue
        result.extend(
            (
                resource(
                    "CiliumNetworkPolicy",
                    "cilium.io/v2",
                    path["path_id"] + "-out",
                    source["namespace"],
                    {
                        "endpointSelector": cilium_selector(source),
                        "egress": [
                            {
                                "toEndpoints": [
                                    cilium_selector(target, namespace=True)
                                ],
                                "toPorts": [port],
                            }
                        ],
                    },
                ),
                resource(
                    "CiliumNetworkPolicy",
                    "cilium.io/v2",
                    path["path_id"] + "-in",
                    target["namespace"],
                    {
                        "endpointSelector": cilium_selector(target),
                        "ingress": [
                            {
                                "fromEndpoints": [
                                    cilium_selector(source, namespace=True)
                                ],
                                "toPorts": [port],
                            }
                        ],
                    },
                ),
                resource(
                    "AuthorizationPolicy",
                    "security.istio.io/v1",
                    path["path_id"] + "-allow",
                    target["namespace"],
                    {
                        "action": "ALLOW",
                        "selector": {"matchLabels": labels(target)},
                        "rules": [
                            {
                                "from": [
                                    {
                                        "source": {
                                            "principals": [
                                                source[
                                                    "workload_identity"
                                                ].removeprefix("spiffe://")
                                            ]
                                        }
                                    }
                                ],
                                "to": [{"operation": {"ports": [str(path["port"])]}}],
                            }
                        ],
                    },
                ),
            )
        )
    if "dns" in profile:
        dns = profile["dns"]
        clients: dict[str, set[str]] = {}
        for query in dns["queries"]:
            for client in query["clients"]:
                clients.setdefault(client, set()).add(query["query_name"])
        for client, names in sorted(clients.items()):
            source = by_id[client]
            result.append(
                resource(
                    "CiliumNetworkPolicy",
                    "cilium.io/v2",
                    client + "-dns",
                    source["namespace"],
                    {
                        "endpointSelector": cilium_selector(source),
                        "egress": [
                            {
                                "toEndpoints": [
                                    {
                                        "matchLabels": {
                                            "k8s:io.kubernetes.pod.namespace": dns[
                                                "resolver_namespace"
                                            ],
                                            **{
                                                "k8s:" + key: value
                                                for key, value in dns[
                                                    "resolver_labels"
                                                ].items()
                                            },
                                        }
                                    }
                                ],
                                "toPorts": [
                                    {
                                        "ports": [
                                            {"protocol": protocol, "port": "53"}
                                            for protocol in ("UDP", "TCP")
                                        ],
                                        "rules": {
                                            "dns": [
                                                {"matchName": name}
                                                for name in sorted(names)
                                            ]
                                        },
                                    }
                                ],
                            }
                        ],
                    },
                )
            )
    order = {
        name: index
        for index, name in enumerate(
            (
                "Namespace",
                "ServiceAccount",
                "Service",
                "CiliumNetworkPolicy",
                "PeerAuthentication",
                "AuthorizationPolicy",
                "ClusterSPIFFEID",
            )
        )
    }
    result.sort(
        key=lambda item: (
            order[item["kind"]],
            item["metadata"].get("namespace", ""),
            item["metadata"]["name"],
        )
    )
    identities = [
        (item["kind"], item["metadata"].get("namespace", ""), item["metadata"]["name"])
        for item in result
    ]
    if len(identities) != len(set(identities)):
        from passive_profiles import ProfileError

        raise ProfileError("profile.duplicate_manifest_identity")
    return result
