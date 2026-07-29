#!/usr/bin/env python3
"""Generated invariant predicate evaluator — do not edit."""

def evaluate(handler, p):
    if handler == "consent_ledger":
        a = p["action"]
        return any(
            c["purpose"] == a["purpose"]
            and c["recipient"] == a["recipient"]
            and set(a["fields"]) <= set(c["data_fields"])
            and c["granted_at"] <= a["now"] < c["expires_at"]
            and c.get("revoked_at") is None
            and c["session_ref"] == a["session_ref"]
            for c in p["records"]
        )
    if handler == "capability_token":
        a, t = p["action"], p["token"]
        return (
            a["tool"] in t["allowed_tools"]
            and a["invocation_count"] < t["budgets"].get(a["tool"], 0)
            and a["now"] < t["expiry"]
            and a["jurisdiction"] == t["jurisdiction"]
            and a["tier"] <= t["tier_ceiling"]
        )
    if handler == "audit_before_result":
        r = p["result"]
        matches = [
            e for e in p["events"]
            if e["session_ref"] == r["session_ref"] and e["action_ref"] == r["action_ref"]
        ]
        return (
            len(matches) == 1
            and all(field in matches[0] for field in p["required_fields"])
            and matches[0]["schema_valid"]
            and matches[0]["prev_hash_valid"]
            and matches[0]["hash_valid"]
            and matches[0]["committed_at"] < r["returned_at"]
        )
    if handler == "assurance_linking":
        act = p.get("act") or {}
        link_ok = (
            not p["link_requested"]
            or (act.get("type") == "AL3_link" and act.get("explicit") is True)
        )
        metadata_ok = not (p["metadata_only_change"] and p["assurance_changed"])
        return link_ok and metadata_ok
    if handler == "z2_broker_only":
        broker = p["broker"]
        return (
            broker == {"id": "EL-BROKER", "zone": "Z3", "authority_class": "enforcer"}
            and bool(p["z2"])
            and all(node["authority_class"] == "proposer"
                    and node["consumes"] == ["EL-BROKER"] for node in p["z2"])
        )
    if handler == "prohibited_triage_fields":
        return set(p["fields"]).isdisjoint(p["prohibited"])
    if handler == "coupled_metrics":
        return not p["police_avoidance"] or set(p["required"]) <= set(p["companion_measures"])
    if handler == "stub_promotion":
        destinations_ok = all(destination == "test_double" for destination in p["destinations"])
        population_ok = p["population"] == "synthetic"
        content_ok = p["target_env"] == "demo" or "stub" not in p["content_classes"]
        return destinations_ok and population_ok and content_ok
    if handler == "aggregate_exposure":
        return (
            p["granularity"] == "aggregate"
            and not (set(p["co_granted_roles"]) & {"hr", "management"})
            and not p["individual_read_grants"]
        )
    raise ValueError(f"unknown handler: {handler}")
