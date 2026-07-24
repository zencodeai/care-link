#!/usr/bin/env python3
"""Extract the non-functional requirements (FRS-v1.1 §7) into model/requirements/
as nodes validating against model/meta/requirement.schema.json.

House style matches the existing FR-*.json nodes: field order id, schema_version,
requirement_type, category, title, modality, priority, statement, status, source,
acceptance_criteria, open_parameters. NFRs additionally carry `derivation_note`
because FRS §7 provides NO priority column and several statements carry no modal
verb, so both `priority` and (where absent) `modality` are INFERRED and must cite a
basis (requirement.schema.json + CLAUDE.md §12: no silent safety defaults).

Priority inference rule (stated once, applied per node, all provisional pending
Clinical Safety Committee confirmation per FRS §2.3):
  P0  the NFR protects crisis-path availability/integrity as a safety property,
      OR is legally/regulatorily mandatory, OR is release-gating in the HLD.
  P1  core to the product objective / required for GA, but not release-blocking safety.
  P2  important, deferrable within 12 months of GA.
Modality: statements with no explicit SHALL/SHOULD/MAY take SHALL as the default
normative force of a stated requirement (FRS §1.3); noted per node.
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
REQ = ROOT / "model" / "requirements"
REQ.mkdir(parents=True, exist_ok=True)

AVAIL = "availability_reliability"
PERF = "performance"
USE = "usability"
SEC = "security_regulatory"
MAINT = "maintainability_configurability"

# (id, category, title, priority, statement, ref, open_parameters, derivation_note)
NFR = [
 ("NFR-1", AVAIL, "Monthly availability ≥ 99.95%, 24/7/365", "P1",
  "Availability ≥ 99.95% measured monthly, 24/7/365.", "§7.1", [],
  "No priority in FRS §7; P1 inferred (GA-required baseline availability; the safety backstop is the independent degraded path, NFR-2). Statement has no modal verb; SHALL inferred as default normative force (FRS §1.3). Confirm with Clinical Safety Committee (§2.3)."),
 ("NFR-2", AVAIL, "Degraded-mode crisis path availability ≥ 99.99%", "P0",
  "The crisis path SHALL survive partial system failure; degraded mode per FR-F6 SHALL remain available at ≥ 99.99%.", "§7.1", [],
  "No priority in FRS §7; P0 inferred (safety-critical: this is the degraded crisis-path availability guarantee and the mechanism of FR-F6 (P0) / INV-8). Confirm with Clinical Safety Committee."),
 ("NFR-3", AVAIL, "No maintenance window removes the crisis path", "P0",
  "No scheduled maintenance window SHALL remove the crisis path.", "§7.1", [],
  "No priority in FRS §7; P0 inferred (safety-critical continuity of the crisis path; companion to NFR-2 / FR-F6). Confirm with Clinical Safety Committee."),
 ("NFR-4", AVAIL, "Session-state RTO ≤ 5 min / RPO ≤ 1 min", "P1",
  "Recovery Time Objective ≤ 5 minutes; Recovery Point Objective ≤ 1 minute for session state.", "§7.1", [],
  "No priority in FRS §7; P1 inferred (session-state resilience; GA-required, not the safety backstop). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Clinical Safety Committee."),
 ("NFR-5", PERF, "First response ≤ 2 s p95", "P1",
  "First response to user input: ≤ 2 seconds at p95.", "§7.2", [],
  "No priority in FRS §7; P1 inferred (responsiveness UX; GA-required, not release-blocking safety). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Clinical Safety Committee."),
 ("NFR-6", PERF, "Safety-step and hazard-recognition latency budgets", "P0",
  "First actionable safety step or question: ≤ 5 seconds from session start at p95. Immediate-hazard recognition: ≤ 5 seconds from receipt of relevant information. Initial provisional acuity: ≤ 90 seconds at p95 where interaction conditions permit. Full assessment duration SHALL be monitored by channel and acuity but SHALL NOT be rushed to meet a universal maximum.", "§7.2", [],
  "No priority in FRS §7; P0 inferred (immediate-hazard recognition latency is safety-critical and is the timing budget for FR-B0 (P0) / INV-14 support). Confirm with Clinical Safety Committee."),
 ("NFR-7", PERF, "Crisis-plan retrieval ≤ 10 s p99", "P1",
  "Crisis plan retrieval: ≤ 10 seconds at p99 (see FR-D4).", "§7.2", [],
  "No priority in FRS §7; P1 inferred (retrieval budget supporting FR-D4 (P1)). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Clinical Safety Committee."),
 ("NFR-8", PERF, "Human-escalation initiation ≤ 10 s p95", "P1",
  "Human escalation connection initiated: ≤ 10 seconds from trigger at p95.", "§7.2", [],
  "No priority in FRS §7; P1 inferred (escalation-initiation latency budget; the escalation itself is FR-F2 (P0) but this ≤10s target is a performance property). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Clinical Safety Committee."),
 ("NFR-9", PERF, "Peak concurrent load without degradation", "P1",
  "The system SHALL sustain peak concurrent load of *[N]* sessions per region without degradation of NFR-5 through NFR-8.", "§7.2",
  ["[N] peak concurrent sessions per region — unset in FRS"],
  "No priority in FRS §7; P1 inferred (scale to GA without breaching NFR-5..8; not release-blocking safety). Confirm with Clinical Safety Committee."),
 ("NFR-10", USE, "Stressed-condition usability validation", "P1",
  "Usability validated with carers under simulated stress conditions, including at least: low light, one-handed operation, background noise, and interruption.", "§7.3", [],
  "No priority in FRS §7; P1 inferred (stressed usability of the crisis path; GA-required and tested even in the control-plane prototype per HLD §14.5). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Clinical Safety Committee."),
 ("NFR-11", USE, "Crisis path completable at Grade 6 reading level", "P1",
  "Core crisis path completable at a Grade 6 reading level.", "§7.3", [],
  "No priority in FRS §7; P1 inferred (readability is core crisis-path completability). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Clinical Safety Committee."),
 ("NFR-12", USE, "Usability testing includes P4 and lived-experience participants", "P1",
  "Usability testing SHALL include participants from the communities identified in P4 and participants with lived experience of crisis.", "§7.3", [],
  "No priority in FRS §7; P1 inferred (representative usability testing; GA-required, equity-relevant). Confirm with Clinical Safety Committee and Equity Council."),
 ("NFR-13", SEC, "Annual third-party pentest and red-team", "P0",
  "Annual third-party penetration test and red-team evaluation, including adversarial testing against FR-J prohibitions.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (security release-gating; red-team incl. FR-J adversarial testing, ties FR-L5 (P0) and the HLD §10.4 gate). Statement has no modal verb; SHALL inferred (FRS §1.3). Confirm with Security and Clinical Safety."),
 ("NFR-14", SEC, "SaMD classification assessment and compliance", "P0",
  "The operator SHALL assess classification as Software as a Medical Device under Health Canada guidance and comply with the resulting obligations.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (regulatorily mandatory: SaMD determination and resulting obligations). Confirm with Regulatory lead."),
 ("NFR-15", SEC, "Treasury Board ADM Directive / AIA compliance (federal)", "P0",
  "Where operated by or for a federal institution, the system SHALL comply with the Treasury Board Directive on Automated Decision-Making at the applicable impact level, including Algorithmic Impact Assessment.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (legally mandatory within its conditional scope: federal operation triggers the TBS Directive/AIA). Confirm with Legal/Regulatory lead."),
 ("NFR-16", SEC, "Alignment with Canadian AI governance law", "P0",
  "The system SHALL align with applicable Canadian AI governance legislation and guidance in force at deployment.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (legally mandatory: alignment with AI-governance law in force at deployment). Confirm with Legal lead."),
 ("NFR-17", SEC, "Per-session version recording for forensic reconstruction", "P0",
  "Model, prompt, tool, and triage-logic versions SHALL be recorded per session for forensic reconstruction.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (per-session version stamping underpins forensic reconstruction / FR-K1 (P0), INV-6 and INV-13). Confirm with Security and Clinical Safety."),
 ("NFR-17a", SEC, "Safety case, hazard log, and threat models before pilot", "P0",
  "A documented clinical safety case, hazard log, privacy threat model, cybersecurity threat model, and misuse-case analysis SHALL be approved before pilot and maintained through change control.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (safety-critical and release-gating: must be approved before pilot). Confirm with Clinical Safety, Privacy and Security."),
 ("NFR-17b", SEC, "Mandatory threat-model coverage list", "P0",
  "Threat modelling SHALL include malicious false reports, coercive carers, intimate-partner surveillance, account takeover, location spoofing, fabricated crisis-plan content, prompt injection, poisoned service feeds, emergency-service swatting, insider access, compelled disclosure, denial of service, and discriminatory summaries.", "§7.4", [],
  "No priority in FRS §7; P0 inferred (mandatory threat-model coverage; part of NFR-17a and scopes the HLD §7.1 adversary model). Confirm with Security."),
 ("NFR-18", MAINT, "Per-jurisdiction configurability without code deploy", "P1",
  "Jurisdictional rules, service directories, consent language, and legal content SHALL be configurable per province/territory without code deployment.", "§7.5", [],
  "No priority in FRS §7; P1 inferred (jurisdiction-as-configuration enabler; GA-required, not release-blocking safety). Confirm with Architect and Product."),
 ("NFR-19", MAINT, "Triage logic as versioned reviewable artefact", "P1",
  "Triage logic SHALL be a versioned, reviewable artefact separable from application code.", "§7.5", [],
  "No priority in FRS §7; P1 inferred (governance/rollback enabler for triage logic; safety comes from the deterministic policy services it feeds). Confirm with Architect and Clinical Safety."),
 ("NFR-20", MAINT, "Automated directory freshness checks and flagging", "P1",
  "Service directory records SHALL support automated freshness checks and SHALL flag records past their verification interval.", "§7.5", [],
  "No priority in FRS §7; P1 inferred (directory freshness integrity supporting FR-C2/FR-C2a). Confirm with Product and Operations."),
]

written = 0
for id_, cat, title, prio, stmt, ref, openp, note in NFR:
    node = {
        "id": id_,
        "schema_version": "1.0.0",
        "requirement_type": "non_functional",
        "category": cat,
        "title": title,
        "modality": "SHALL",
        "priority": prio,
        "statement": stmt,
        "status": "active",
        "source": {"doc": "FRS", "doc_version": "v1.1", "ref": ref},
        "acceptance_criteria": [],
        "derivation_note": note,
    }
    if openp:
        node["open_parameters"] = openp
    (REQ / f"{id_}.json").write_text(json.dumps(node, indent=2, ensure_ascii=False) + "\n")
    written += 1

print(f"Wrote {written} NFR requirement nodes to {REQ}")
