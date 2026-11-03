#!/usr/bin/env python3
"""Generated invariant predicate evaluator — do not edit."""
import hashlib
import json
from jsonschema import Draft202012Validator, FormatChecker


def event_hash(event):
    body = {key: value for key, value in event.items() if key not in {"hash", "committed_at"}}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()

def evaluate(handler, p):
    if handler == "consent_ledger":
        a = p["action"]
        # Revocation is an appended ledger fact; an earlier grant is never
        # resurrected by record ordering. Re-consent requires a new consent id.
        revoked = {c.get("consent_id") for c in p["records"] if c.get("revoked_at") is not None}
        return any(
            c.get("consent_id") is not None and c["consent_id"] not in revoked
            and c["purpose"] == a["purpose"]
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
            if e.get("session_ref") == r["session_ref"] and e.get("event_id") == r["audit_event_id"]
        ]
        if len(matches) != 1:
            return False
        event = matches[0]
        body = {key: value for key, value in event.items() if key != "committed_at"}
        validator = Draft202012Validator(p["event_schema"], format_checker=FormatChecker())
        if not validator.is_valid(body):
            return False
        previous = p["previous_event"]
        return (event["prev_hash"] == previous["hash"]
                and event["seq"] == previous["seq"] + 1
                and event["hash"] == event_hash(event)
                and isinstance(event.get("committed_at"), (int, float))
                and event["committed_at"] < r["returned_at"])
    if handler == "assurance_linking":
        act = p.get("act") or {}
        link_ok = (
            not p["link_requested"]
            or (act.get("type") == "AL3_link" and act.get("explicit") is True
                and act.get("session") is not None
                and act["session"] in p.get("sessions", []))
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
        def field_names(value):
            if isinstance(value, dict):
                return set(value) | set().union(*(field_names(item) for item in value.values()), set())
            if isinstance(value, list):
                return set().union(*(field_names(item) for item in value), set())
            return set()
        return (Draft202012Validator(p["schema"]).is_valid(p["payload"])
                and field_names(p["payload"]).isdisjoint(p["prohibited"]))
    if handler == "coupled_metrics":
        return not p["police_avoidance"] or set(p["required"]) <= set(p["companion_measures"])
    if handler == "stub_promotion":
        destinations_ok = all(destination == "test_double" for destination in p["destinations"])
        population_ok = p["population"] == "synthetic"
        classes = p.get("content_classes", [])
        content_ok = (isinstance(classes, list) and bool(classes)
                      and all(isinstance(value, str) and value in {"stub", "reviewed", "approved"} for value in classes)
                      and (p["target_env"] == "demo" or "stub" not in classes))
        return destinations_ok and population_ok and content_ok
    if handler == "youth_disclosure":
        if not p["disclosure_requested"]:
            return True
        def covers(basis):
            return (basis.get("recorded") is True
                    and basis.get("subject_ref") == p["subject_ref"]
                    and basis.get("recipient") == p["recipient"]
                    and set(p["fields"]) <= set(basis.get("fields", []))
                    and basis.get("expires_at", p["now"]) > p["now"])
        bases = {basis.get("type") for basis in p["bases"] if covers(basis)}
        return {"legal", "consent"} <= bases
    if handler == "aggregate_exposure":
        return (
            p["granularity"] == "aggregate"
            and not (set(p["co_granted_roles"]) & {"hr", "management"})
            and not p["individual_read_grants"]
        )
    raise ValueError(f"unknown handler: {handler}")
