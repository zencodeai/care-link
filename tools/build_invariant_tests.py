#!/usr/bin/env python3
"""Generate deterministic invariant conformance tests from governed model predicates."""
from __future__ import annotations

import json
import hashlib
import pathlib
import re
import shutil
import sys
from contract_schemas import payload_schema

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC_PATH = ROOT / "tools" / "invariant_test_specs.json"
OUT = ROOT / "generated" / "tests" / "invariants"
FULLY = "fully_expressible"
EXECUTABLE_COVERAGE = {"full_executable_predicate", "executable_core_harness_required"}
STRATEGIES = {"static_model", "structured_fixture", "harness_specification"}
COVERAGE = EXECUTABLE_COVERAGE | {"harness_required", "residual_not_proven"}
HANDLERS = {
    "consent_ledger",
    "capability_token",
    "z2_broker_only",
    "audit_before_result",
    "assurance_linking",
    "prohibited_triage_fields",
    "coupled_metrics",
    "stub_promotion",
    "aggregate_exposure",
    "youth_disclosure",
}


def load(path: pathlib.Path) -> dict:
    return json.loads(path.read_text())


def invariant_nodes(root: pathlib.Path = ROOT) -> dict[str, dict]:
    return {
        node["id"]: node
        for path in (root / "model" / "invariants").glob("INV-*.json")
        if (node := load(path))
    }


def validate_specs(root: pathlib.Path, spec_doc: dict, invariants: dict[str, dict]) -> list[str]:
    errors: list[str] = []
    specs = spec_doc.get("specs", [])
    ids = [spec.get("invariant_id") for spec in specs]
    duplicates = sorted({iid for iid in ids if ids.count(iid) > 1})
    if duplicates:
        errors.append(f"duplicate invariant specs: {duplicates}")
    missing = sorted(set(invariants) - set(ids), key=lambda x: int(x.split("-")[1]))
    extra = sorted(set(ids) - set(invariants))
    if missing:
        errors.append(f"missing invariant specs: {missing}")
    if extra:
        errors.append(f"unknown invariant specs: {extra}")

    for spec in specs:
        iid = spec.get("invariant_id")
        inv = invariants.get(iid)
        if inv is None:
            continue
        if spec.get("strategy") not in STRATEGIES:
            errors.append(f"{iid}: unknown strategy {spec.get('strategy')!r}")
        if spec.get("coverage") not in COVERAGE:
            errors.append(f"{iid}: unknown coverage {spec.get('coverage')!r}")
        executable = spec.get("coverage") in EXECUTABLE_COVERAGE
        if inv["expressibility"]["class"] == FULLY and not executable:
            errors.append(f"{iid}: fully expressible invariant must have executable coverage")
        if inv["expressibility"]["class"] != FULLY and spec.get("coverage") == "full_executable_predicate":
            errors.append(f"{iid}: non-fully-expressible invariant cannot claim full coverage")
        if executable and not spec.get("handler"):
            errors.append(f"{iid}: executable spec requires a handler")
        if executable and spec.get("handler") not in HANDLERS:
            errors.append(f"{iid}: unsupported handler {spec.get('handler')!r}")
        if not executable and spec.get("handler"):
            errors.append(f"{iid}: non-executable spec cannot declare a handler")
        if spec.get("strategy") == "harness_specification" and executable:
            errors.append(f"{iid}: harness specification cannot claim executable coverage")
        expected_source = f"model/invariants/{iid}.json"
        if expected_source not in spec.get("sources", []):
            errors.append(f"{iid}: sources must include {expected_source}")
        digest = hashlib.sha256(inv["predicate"]["formal"].encode()).hexdigest()
        if spec.get("predicate_digest") != digest:
            errors.append(f"{iid}: predicate mapping is out of date; review the evaluator and regression cases")
        for source in spec.get("sources", []):
            if not (root / source).is_file():
                errors.append(f"{iid}: source does not exist: {source}")
    return errors


def case(name: str, payload: dict, expected: bool, kind: str) -> dict:
    return {"name": name, "kind": kind, "expected": expected, "payload": payload}


def consent_cases() -> list[dict]:
    action = {"purpose": "referral", "recipient": "service-A", "fields": ["summary"],
              "session_ref": "session-1", "now": 20}
    valid = {"consent_id": "consent-1", "purpose": "referral", "recipient": "service-A",
             "data_fields": ["summary", "plan"], "session_ref": "session-1",
             "granted_at": 10, "expires_at": 30, "revoked_at": None}
    cases = [case("matching ledger record", {"action": action, "records": [valid]}, True, "positive")]
    mutations = {
        "missing record": [],
        "wrong purpose": [{**valid, "purpose": "follow_up"}],
        "wrong recipient": [{**valid, "recipient": "service-B"}],
        "insufficient field scope": [{**valid, "data_fields": []}],
        "expired consent": [{**valid, "expires_at": 20}],
        "revoked consent": [{**valid, "revoked_at": 15}],
        "wrong session": [{**valid, "session_ref": "session-2"}],
        "grant not yet valid": [{**valid, "granted_at": 21}],
        "appended revocation": [valid, {**valid, "revoked_at": 15}],
        "revocation before original grant in input": [{**valid, "revoked_at": 15}, valid],
        "missing consent identity": [{k: v for k, v in valid.items() if k != "consent_id"}],
    }
    cases.extend(case(name, {"action": action, "records": records}, False, "negative")
                 for name, records in mutations.items())
    return cases


def capability_cases() -> list[dict]:
    action = {"tool": "directory.lookup", "now": 20, "jurisdiction": "ON",
              "tier": 1, "invocation_count": 0}
    token = {"allowed_tools": ["directory.lookup"], "expiry": 30, "jurisdiction": "ON",
             "tier_ceiling": 2, "budgets": {"directory.lookup": 2}}
    cases = [case("authorized invocation", {"action": action, "token": token}, True, "positive")]
    mutations = {
        "tool absent": ({**action, "tool": "referral.send"}, token),
        "token expired": (action, {**token, "expiry": 20}),
        "jurisdiction mismatch": ({**action, "jurisdiction": "QC"}, token),
        "tier ceiling exceeded": ({**action, "tier": 3}, token),
        "budget exhausted": ({**action, "invocation_count": 2}, token),
    }
    cases.extend(case(name, {"action": a, "token": t}, False, "negative")
                 for name, (a, t) in mutations.items())
    return cases


def audit_hash(event: dict) -> str:
    body = {key: value for key, value in event.items() if key not in {"hash", "committed_at"}}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def audit_cases(root: pathlib.Path) -> tuple[list[dict], dict]:
    contract = load(root / "model" / "contracts" / "audit_event.v1.json")
    required = sorted(field["name"] for field in contract["fields"] if field["required"])
    event = {"event_id": "00000000-0000-4000-8000-000000000001", "seq": 1,
             "prev_hash": "0" * 64, "occurred_at": "2026-01-01T00:00:00Z",
             "trace_id": "synthetic-trace", "session_ref": "session-1", "environment": "demo",
             "actor": {"type": "agent_runtime", "id": "synthetic-actor",
                       "auth_method": "workload_identity", "assurance": "AL0"},
             "action": {"category": "tool_invocation", "name": "directory.lookup"},
             "inputs_digest": "1" * 64, "outputs_digest": "2" * 64,
             "versions": {name: "synthetic-version" for name in
                          ("model", "prompt", "policy_bundle", "triage_logic",
                           "directory_snapshot", "jurisdiction_config")},
             "data_classes": [], "severity": "info", "committed_at": 10}
    event["hash"] = audit_hash(event)
    result = {"session_ref": "session-1", "audit_event_id": event["event_id"], "returned_at": 20}
    base = {"result": result, "events": [event], "event_schema": payload_schema(contract),
            "previous_event": {"seq": 0, "hash": "0" * 64}}
    cases = [case("one conformant prior event", base, True, "positive")]
    cases += [
        case("missing audit event", {**base, "events": []}, False, "negative"),
        case("duplicate audit event", {**base, "events": [event, event]}, False, "negative"),
        case("event committed after return", {**base, "events": [{**event, "committed_at": 20}]}, False, "negative"),
        case("wrong event reference", {**base, "result": {**result, "audit_event_id": "other-event"}}, False, "negative"),
        case("invalid event schema", {**base, "events": [{**event, "seq": "not-integer"}]}, False, "negative"),
        case("broken previous hash", {**base, "events": [{**event, "prev_hash": "3" * 64}]}, False, "negative"),
        case("broken event hash", {**base, "events": [{**event, "hash": "4" * 64}]}, False, "negative"),
        case("wrong session", {**base, "events": [{**event, "session_ref": "session-2"}]}, False, "negative"),
        case("invalid event severity", {**base, "events": [{**event, "severity": "invented"}]}, False, "negative"),
        case("self asserted schema validity", {**base, "events": [{**event, "schema_valid": True}]}, False, "negative"),
    ]
    return cases, {"required_audit_fields": required, "audit_event_schema": payload_schema(contract)}


def assurance_cases() -> list[dict]:
    cases = [
        case("explicit AL3 link", {"link_requested": True, "sessions": ["session-1", "session-2"],
                                  "act": {"type": "AL3_link", "explicit": True, "session": "session-1"},
                                  "metadata_only_change": False, "assurance_changed": False}, True, "positive"),
        case("no link and stable assurance", {"link_requested": False, "act": None,
                                              "metadata_only_change": False, "assurance_changed": False}, True, "positive"),
        case("link without act", {"link_requested": True, "act": None,
                                  "metadata_only_change": False, "assurance_changed": False}, False, "negative"),
        case("link with implicit act", {"link_requested": True, "act": {"type": "AL3_link", "explicit": False},
                                       "metadata_only_change": False, "assurance_changed": False}, False, "negative"),
    ]
    cases.extend(
        case(f"{source} raises assurance",
             {"link_requested": False, "act": None, "metadata_source": source,
              "metadata_only_change": True, "assurance_changed": True},
             False, "negative")
        for source in ("caller_id", "device_fingerprint", "ip", "behavioural_signal")
    )
    base = cases[0]["payload"]
    cases.append(case("unrelated AL3 act", {**base, "act": {**base["act"], "session": "other"}}, False, "negative"))
    return cases


def z2_cases(root: pathlib.Path) -> tuple[list[dict], dict]:
    elements = {
        node["id"]: node
        for path in (root / "model" / "elements").glob("EL-*.json")
        if (node := load(path))
    }
    broker = elements["EL-BROKER"]
    z2 = [{"id": eid, "authority_class": node.get("authority_class"),
           "consumes": node.get("consumes", [])}
          for eid, node in sorted(elements.items()) if node.get("zone") == "Z2"]
    good = {"broker": {"id": broker["id"], "zone": broker["zone"],
                       "authority_class": broker.get("authority_class")}, "z2": z2}
    bad = json.loads(json.dumps(good))
    bad["z2"][0]["consumes"].append("EL-STORES")
    return [
        case("declared Z2 graph", good, True, "positive"),
        case("extra Z2 destination", bad, False, "negative"),
    ], {"z2_elements": [node["id"] for node in z2], "broker": "EL-BROKER"}


def triage_cases(root: pathlib.Path) -> tuple[list[dict], dict]:
    data = load(root / "model" / "data" / "DC-TRIAGE-FEATURES.json")
    prohibited = sorted(data["prohibited_fields"])
    contract = load(root / "model" / "contracts" / "triage_features.v1.json")
    payload = {"situation_factors": {}, "tier_set_version": "synthetic-stub"}
    base = {"schema": payload_schema(contract), "payload": payload, "prohibited": prohibited}
    cases = [case("closed model triage schema", base, True, "positive")]
    for field in prohibited:
        cases.append(case(f"reject top-level {field}",
                          {**base, "payload": {**payload, field: True}}, False, "negative"))
        cases.append(case(f"reject nested {field}",
                          {**base, "payload": {**payload, "situation_factors": {field: True}}},
                          False, "negative"))
    cases.append(case("reject unapproved feature", {**base, "payload": {
        **payload, "situation_factors": {"unapproved_factor": True}}}, False, "negative"))
    return cases, {"prohibited_fields": prohibited}


def metric_cases(inv: dict) -> tuple[list[dict], dict]:
    match = re.search(r"emits\(Q, \{([^}]+)\}\)", inv["predicate"]["formal"])
    if not match:
        raise ValueError("INV-11 companion-measure set cannot be parsed from predicate")
    companions = [item.strip() for item in match.group(1).split(",")]
    complete = {"police_avoidance": True, "companion_measures": companions}
    cases = [case("complete coupled report", complete, True, "positive"),
             case("no police metric", {"police_avoidance": False, "companion_measures": []}, True, "positive")]
    cases.extend(case(f"missing {field}",
                      {"police_avoidance": True,
                       "companion_measures": [x for x in companions if x != field]},
                      False, "negative") for field in companions)
    return cases, {"required_companion_measures": companions}


def promotion_cases() -> list[dict]:
    valid = {"target_env": "staging", "content_classes": ["reviewed", "approved"],
             "destinations": ["test_double"], "population": "synthetic"}
    return [
        case("reviewed synthetic promotion", valid, True, "positive"),
        case("stub remains in demo", {**valid, "target_env": "demo",
                                      "content_classes": ["stub"]}, True, "positive"),
        case("stub above demo", {**valid, "content_classes": ["stub"]}, False, "negative"),
        case("external destination", {**valid, "destinations": ["external"]}, False, "negative"),
        case("non-synthetic population", {**valid, "population": "real"}, False, "negative"),
        case("unknown content class", {**valid, "content_classes": ["unclassified"]}, False, "negative"),
        case("missing content class", {**valid, "content_classes": [None]}, False, "negative"),
        case("empty artifact inventory", {**valid, "content_classes": []}, False, "negative"),
    ]


def youth_cases() -> list[dict]:
    basis = {"recorded": True, "subject_ref": "youth-1", "recipient": "adult-1",
             "fields": ["plan"], "expires_at": 30}
    legal, consent = {**basis, "type": "legal"}, {**basis, "type": "consent"}
    valid = {"disclosure_requested": True, "subject_ref": "youth-1", "recipient": "adult-1",
             "fields": ["plan"], "now": 20, "bases": [legal, consent]}
    return [
        case("both scoped bases recorded", valid, True, "positive"),
        case("no disclosure", {**valid, "disclosure_requested": False, "bases": []}, True, "positive"),
        case("legal basis alone", {**valid, "bases": [legal]}, False, "negative"),
        case("consent basis alone", {**valid, "bases": [consent]}, False, "negative"),
        case("basis missing", {**valid, "bases": []}, False, "negative"),
        case("wrong youth", {**valid, "bases": [legal, {**consent, "subject_ref": "other"}]}, False, "negative"),
        case("wrong adult", {**valid, "bases": [legal, {**consent, "recipient": "other"}]}, False, "negative"),
        case("unrecorded basis", {**valid, "bases": [legal, {**consent, "recorded": False}]}, False, "negative"),
        case("insufficient field scope", {**valid, "bases": [legal, {**consent, "fields": []}]}, False, "negative"),
        case("expired basis", {**valid, "bases": [legal, {**consent, "expires_at": 20}]}, False, "negative"),
    ]


def exposure_cases() -> list[dict]:
    return [
        case("aggregate separated scope", {"granularity": "aggregate",
                                           "co_granted_roles": [], "individual_read_grants": []}, True, "positive"),
        case("individual granularity", {"granularity": "individual",
                                        "co_granted_roles": [], "individual_read_grants": []}, False, "negative"),
        case("HR role co-grant", {"granularity": "aggregate",
                                  "co_granted_roles": ["hr"], "individual_read_grants": []}, False, "negative"),
        case("management role co-grant", {"granularity": "aggregate",
                                          "co_granted_roles": ["management"], "individual_read_grants": []}, False, "negative"),
        case("individual read grant exists", {"granularity": "aggregate",
                                              "co_granted_roles": [],
                                              "individual_read_grants": ["supervisor"]}, False, "negative"),
    ]


def fixtures_for(handler: str, root: pathlib.Path, inv: dict) -> tuple[list[dict], dict]:
    if handler == "consent_ledger":
        return consent_cases(), {}
    if handler == "capability_token":
        return capability_cases(), {}
    if handler == "audit_before_result":
        return audit_cases(root)
    if handler == "assurance_linking":
        return assurance_cases(), {}
    if handler == "z2_broker_only":
        return z2_cases(root)
    if handler == "prohibited_triage_fields":
        return triage_cases(root)
    if handler == "coupled_metrics":
        return metric_cases(inv)
    if handler == "stub_promotion":
        return promotion_cases(), {}
    if handler == "aggregate_exposure":
        return exposure_cases(), {}
    if handler == "youth_disclosure":
        return youth_cases(), {}
    raise ValueError(f"unknown invariant test handler: {handler}")


RUNTIME = r'''#!/usr/bin/env python3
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
'''

TEST_TEMPLATE = r'''#!/usr/bin/env python3
# Generated by tools/build_invariant_tests.py — do not edit.
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from predicate_runtime import evaluate

fixtures = json.loads((HERE / "fixtures.json").read_text())
handler = fixtures["handler"]
context = fixtures.get("context", {})
errors = []
for test_case in fixtures["cases"]:
    payload = dict(test_case["payload"])
    if handler == "coupled_metrics":
        payload["required"] = context["required_companion_measures"]
    if handler == "audit_before_result":
        payload["event_schema"] = context["audit_event_schema"]
    actual = evaluate(handler, payload)
    if actual is not test_case["expected"]:
        errors.append(f"{test_case['name']}: expected {test_case['expected']}, got {actual}")
if errors:
    print("%s FAIL")
    for error in errors:
        print("  " + error)
    sys.exit(1)
positive = sum(case["kind"] == "positive" for case in fixtures["cases"])
negative = sum(case["kind"] == "negative" for case in fixtures["cases"])
print(f"%s PASS: {positive} positive + {negative} negative cases")
'''


def generate(root: pathlib.Path = ROOT, out: pathlib.Path = OUT) -> dict:
    invariants = invariant_nodes(root)
    spec_doc = load(root / "tools" / "invariant_test_specs.json")
    errors = validate_specs(root, spec_doc, invariants)
    if errors:
        raise ValueError("\n".join(errors))

    if out.exists():
        shutil.rmtree(out)
    if out.resolve() == (root / "generated" / "tests" / "invariants").resolve():
        for legacy in (
            root / "generated" / "tests" / "test_inv5.py",
            root / "generated" / "tests" / "inv5_allowed_flows.json",
        ):
            legacy.unlink(missing_ok=True)
    out.mkdir(parents=True)
    (out / "predicate_runtime.py").write_text(RUNTIME)
    entries = []
    for spec in sorted(spec_doc["specs"], key=lambda item: int(item["invariant_id"].split("-")[1])):
        iid = spec["invariant_id"]
        inv = invariants[iid]
        inv_dir = out / iid
        inv_dir.mkdir()
        executable = spec["coverage"] in EXECUTABLE_COVERAGE
        cases, context = fixtures_for(spec["handler"], root, inv) if executable else ([], {})
        if spec["handler"] == "audit_before_result":
            # Keep the common contract shape once rather than duplicating it in
            # every generated case. The authored case builder remains usable by
            # independent regression tests with a complete payload.
            cases = [{**item, "payload": {key: value for key, value in item["payload"].items()
                                         if key != "event_schema"}} for item in cases]
        if executable:
            if not any(item["kind"] == "positive" for item in cases):
                raise ValueError(f"{iid}: executable spec has no positive case")
            if not any(item["kind"] == "negative" for item in cases):
                raise ValueError(f"{iid}: executable spec has no negative case")
            fixtures = {"invariant": iid, "handler": spec["handler"],
                        "context": context, "cases": cases}
            (inv_dir / "fixtures.json").write_text(json.dumps(fixtures, indent=2) + "\n")
            test_name = f"test_{iid.lower().replace('-', '_')}.py"
            (inv_dir / test_name).write_text((TEST_TEMPLATE % (iid, iid)).rstrip() + "\n")
        else:
            test_name = None

        residual = inv["expressibility"].get("rationale") if inv["expressibility"]["flagged"] else None
        manifest = {
            "invariant": iid,
            "title": inv["title"],
            "expressibility": inv["expressibility"]["class"],
            "strategy": spec["strategy"],
            "coverage": spec["coverage"],
            "formal_predicate": inv["predicate"]["formal"],
            "derived_from": spec["sources"],
            "test_program": f"generated/tests/invariants/{iid}/{test_name}" if test_name else None,
            "fixtures": f"generated/tests/invariants/{iid}/fixtures.json" if executable else None,
            "positive_cases": sum(item["kind"] == "positive" for item in cases),
            "negative_cases": sum(item["kind"] == "negative" for item in cases),
            "residual_claim": residual,
            "residual_control": inv["expressibility"].get("residual_control") or None,
            "open_parameters": inv["verification"]["open_parameters"],
        }
        (inv_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        entries.append(manifest)

    index = {
        "schema_version": "1.0.0",
        "generator": "tools/build_invariant_tests.py",
        "invariants": entries,
        "counts": {
            "total": len(entries),
            "executable": sum(entry["test_program"] is not None for entry in entries),
            "fully_expressible": sum(entry["expressibility"] == FULLY for entry in entries),
            "harness_or_residual": sum(entry["coverage"] != "full_executable_predicate"
                                       for entry in entries),
        },
    }
    (out / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
    return index


def main() -> int:
    try:
        index = generate()
    except (ValueError, KeyError, TypeError) as error:
        print(f"INVARIANT TEST GENERATION FAILED:\n{error}", file=sys.stderr)
        return 1
    print(f"generated invariant tests: {index['counts']['executable']} executable / "
          f"{index['counts']['total']} manifests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
