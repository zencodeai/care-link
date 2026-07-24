#!/usr/bin/env python3
"""Build the CARE-Link Open Questions register (model/questions/AQ-*.json).

Unifies three upstream namespaces into one model AQ-* series (per the accepted
build decision):
  FRS §13.3  Q-1..Q-17     -> model AQ-1..AQ-17     (layer=product)
  SAD §16    AQ-1..AQ-14   -> model AQ-18..AQ-31    (layer=architecture)
  HLD §18    P1Q-1..P1Q-12 -> model AQ-32..AQ-43    (layer=phase_one)
  bracketed [TBD] params   -> model AQ-44..AQ-53    (layer=parameter)

Every node records source.source_ref so the renumbering is reversible.
relates_to is computed from CLUSTERS (same underlying question across layers),
so cross-links can't drift. Questions are verbatim from source.
Validates against model/meta/question.schema.json (run tools/validate_questions.py).
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
QDIR = ROOT / "model" / "questions"
QDIR.mkdir(parents=True, exist_ok=True)
SV = "1.0.0"

# ---- source records --------------------------------------------------------
# fields: source_ref, layer, question, owner, needed_by, needed_by_scale,
#         depends_on, affects, blocks, phase_scope, cluster, doc, ref, dnote, param_ref
Q = "product"; A = "architecture"; P = "phase_one"; PARAM = "parameter"

SRC = [
 # ---------- FRS §13.3  Q-* ----------
 ("Q-1", Q, "Which organization operates the system, and is it credibly independent of police?",
  "Sponsor", "Before pilot", "lifecycle", [], [], ["pilot"], None, "operator", "FRS", "§13.3", None, None),
 ("Q-2", Q, "Initial deployment jurisdictions and verified non-police pathway coverage in each",
  "Product Owner", "Before pilot", "lifecycle", [], [], ["pilot"], None, "jurisdictions", "FRS", "§13.3", None, None),
 ("Q-3", Q, "Clinical authorship and validation of the T0–T4 tier definitions",
  "Clinical Safety Lead", "Before build", "lifecycle", [], ["FR-B2"], ["build"], None, "triage", "FRS", "§13.3", None, None),
 ("Q-4", Q, "Numeric targets for success criteria (§2.3) and FR-K3",
  "Clinical Safety Committee", "Before pilot", "lifecycle", ["§2.3", "FR-K3"], ["FR-K3"], ["pilot"], None, "targets", "FRS", "§13.3", None, None),
 ("Q-5", Q, "Confidence threshold for FR-B7 / FR-F2 escalation",
  "Clinical Safety Committee", "Before build", "lifecycle", ["FR-B7", "FR-F2"], ["FR-B7", "FR-F2"], ["build"], None, "triage", "FRS", "§13.3", None, None),
 ("Q-6", Q, "Mandatory-reporting obligations per jurisdiction and their effect on FR-H4 wording",
  "Legal counsel", "Before pilot", "lifecycle", ["FR-H4"], ["FR-H4"], ["pilot"], None, "disclosure", "FRS", "§13.3", None, None),
 ("Q-7", Q, "SaMD classification determination (NFR-14)",
  "Regulatory lead", "Before build", "lifecycle", ["NFR-14"], ["NFR-14"], ["build"], None, "samd", "FRS", "§13.3", None, None),
 ("Q-8", Q, "MCRT referral schema agreement with at least one partner (FR-C4)",
  "Partnerships lead", "Before pilot", "lifecycle", ["FR-C4"], ["FR-C4"], ["pilot"], None, "mcrt", "FRS", "§13.3", None, None),
 ("Q-9", Q, "De-escalation brief format agreement with at least one police service (FR-C6)",
  "Partnerships lead", "Before pilot", "lifecycle", ["FR-C6"], ["FR-C6"], ["pilot"], None, "police_brief", "FRS", "§13.3", None, None),
 ("Q-10", Q, "Retention periods for all data classes (§8.1)",
  "Privacy Officer", "Before build", "lifecycle", ["§8.1"], ["FR-H7"], ["build"], None, "retention", "FRS", "§13.3", None, None),
 ("Q-11", Q, "Whether the system operates under any existing crisis line's licence and governance, or standalone",
  "Sponsor", "Before build", "lifecycle", [], [], ["build"], None, "operator", "FRS", "§13.3", None, None),
 ("Q-12", Q, "Youth safeguarding, mature-minor, parental-access, and mandatory-reporting rules per initial jurisdiction",
  "Legal and Clinical Safety Leads", "Before pilot", "lifecycle", [], ["FR-I3"], ["pilot"], None, "youth", "FRS", "§13.3", None, None),
 ("Q-13", Q, "Service-directory ownership, authoritative sources, freshness classes, and critical-correction SLA",
  "Product and Operations Leads", "Before build", "lifecycle", [], ["FR-C2a"], ["build"], None, "directory", "FRS", "§13.3", None, None),
 ("Q-14", Q, "Human escalation overload states, mutual-aid partners, and maximum wait representations",
  "Operations lead", "Before pilot", "lifecycle", [], ["FR-F8"], ["pilot"], None, "escalation", "FRS", "§13.3", None, None),
 ("Q-15", Q, "Assurance levels for cross-channel continuation, crisis-plan access/editing, referral, export, and deletion",
  "Security and Privacy Leads", "Before build", "lifecycle", [], ["FR-L7"], ["build"], None, "assurance", "FRS", "§13.3", None, None),
 ("Q-16", Q, "Classified change-control matrix and approval authorities for high-risk changes",
  "Governance bodies", "Before build", "lifecycle", [], ["FR-L8"], ["build"], None, "changecontrol", "FRS", "§13.3", None, None),
 ("Q-17", Q, "Whether any future autonomous emergency-contact capability will be considered; if so, under what independent approval process",
  "Sponsor, Clinical Safety, Equity Council and Legal", "Post-pilot only", "lifecycle", [], ["FR-F4"], ["post-pilot"], "indefinite", "autonomous", "FRS", "§13.3", None, None),

 # ---------- SAD §16  AQ-*  (no owner column -> derive) ----------
 ("AQ-1", A, "Concrete triage-logic artefact format and the runtime contract between the Assessment state machine and the Triage policy service",
  "Clinical Safety Lead", "Before build", "lifecycle", ["Q-3", "Q-5"], ["FR-B2", "EL-ASM"], ["build"], None, "triage", "SAD", "§16",
  "Owner derived from linked Q-3 (SAD §16 has no owner column).", None),
 ("AQ-2", A, "Hazard-screen implementation for the Turn pre-processor and its false-negative budget within the 5 s constraint",
  "Clinical Safety Committee", "Before build", "lifecycle", ["FR-B0", "Q-4"], ["FR-B0", "EL-PRE"], ["build"], None, "triage", "SAD", "§16",
  "Owner derived from linked Q-4 (SAD §16 has no owner column).", None),
 ("AQ-3", A, "Consent-ledger schema, expiry semantics, and revocation propagation across in-flight actions",
  "Privacy Officer", "Before build", "lifecycle", ["Q-10", "FR-L3"], ["INV-2", "EL-LEDGER", "FR-L3"], ["build"], None, "consent", "SAD", "§16",
  "Owner derived from linked Q-10 (SAD §16 has no owner column). Referenced by INV-2 open_parameters.", None),
 ("AQ-4", A, "Service-directory freshness-class thresholds and critical-correction suspension SLA (the [target] in FR-C2a)",
  "Product and Operations Leads", "Before build", "lifecycle", ["Q-13"], ["FR-C2a", "EL-SDIR"], ["build"], None, "directory", "SAD", "§16",
  "Owner derived from linked Q-13. Folds the FR-C2a [target] suspension-SLA parameter (see param_ref).",
  {"requirement": "FR-C2a", "token": "[target] minutes to suspend a confirmed critical inaccuracy"}),
 ("AQ-5", A, "Static crisis-path content ownership, per-jurisdiction dataset, and independent deploy pipeline",
  "Fallback content owner", "Before pilot", "lifecycle", ["FR-F6"], ["FR-F6", "EL-STATIC"], ["pilot"], None, "staticpath", "SAD", "§16",
  "Owner set to the Fallback content owner named in HLD §2.4/§12.5 (SAD §16 has no owner column).", None),
 ("AQ-6", A, "Escalation operating-state thresholds, mutual-aid routing, and maximum-wait representations",
  "Operations lead", "Before pilot", "lifecycle", ["Q-14", "FR-F8"], ["FR-F8", "EL-QUEUE"], ["pilot"], None, "escalation", "SAD", "§16",
  "Owner derived from linked Q-14.", None),
 ("AQ-7", A, "Per-operation assurance levels for continuation, plan access/edit, referral, export, deletion",
  "Security and Privacy Leads", "Before build", "lifecycle", ["Q-15", "FR-L7"], ["INV-7", "EL-CONT", "FR-L7"], ["build"], None, "assurance", "SAD", "§16",
  "Owner derived from linked Q-15. Referenced by INV-7 open_parameters.", None),
 ("AQ-8", A, "Referral schema and per-partner adapter model with at least one MCRT",
  "Partnerships lead", "Before pilot", "lifecycle", ["Q-8", "FR-C4"], ["FR-C4", "EL-REFER"], ["pilot"], "phase_two_plus", "mcrt", "SAD", "§16",
  "Owner derived from linked Q-8. HLD §19.2: Phase Two+; Phase One yields only a candidate schema against the test double, marked unnegotiated.", None),
 ("AQ-9", A, "De-escalation brief format and confirmed-receipt handling per police service",
  "Partnerships lead", "Before pilot", "lifecycle", ["Q-9", "FR-C6"], ["FR-C6", "EL-REFER"], ["pilot"], "phase_two_plus", "police_brief", "SAD", "§16",
  "Owner derived from linked Q-9. HLD §19.2: Phase Two+; Phase One yields only a candidate against the test double.", None),
 ("AQ-10", A, "Retention engine rules per data class and jurisdiction",
  "Privacy Officer", "Before build", "lifecycle", ["Q-10", "FR-H7"], ["FR-H7"], ["build"], None, "retention", "SAD", "§16",
  "Owner derived from linked Q-10.", None),
 ("AQ-11", A, "Indigenous-data classification tagging and framework-specific storage/access routing",
  "Indigenous data governance partner", "Before build", "lifecycle", ["§8.2", "FR-E2"], ["FR-E2"], ["build"], None, "indigenous", "SAD", "§16",
  "Owner set to the Indigenous data governance partner (SAD §16 has no owner column; cf. HLD P1Q-9 / §11.4). OCAP applied where appropriate to First Nations data.", None),
 ("AQ-12", A, "SaMD classification and its effect on the change-control and validation architecture",
  "Regulatory lead", "Before build", "lifecycle", ["Q-7", "NFR-14"], ["NFR-14"], ["build"], None, "samd", "SAD", "§16",
  "Owner derived from linked Q-7.", None),
 ("AQ-13", A, "Classified change-control matrix wired to the release-gating pipeline",
  "Governance bodies", "Before build", "lifecycle", ["Q-16", "FR-L8"], ["FR-L8", "EL-GATE"], ["build"], None, "changecontrol", "SAD", "§16",
  "Owner derived from linked Q-16.", None),
 ("AQ-14", A, "Whether/how a future autonomous emergency-contact capability could ever be architected under independent approval",
  "Sponsor, Clinical Safety, Equity Council and Legal", "Post-pilot only", "lifecycle", ["Q-17", "§13.1"], ["FR-F4", "INV-1"], ["post-pilot"], "indefinite", "autonomous", "SAD", "§16",
  "Owner derived from linked Q-17. HLD §19.2: remains Phase Two or later; bounded by the CLAUDE.md §0 safety floor (no machine-initiated emergency contact).", None),

 # ---------- HLD §18  P1Q-* ----------
 ("P1Q-1", P, "Cloud provider and the two Canadian regions",
  "Architect + Security", "M0", "milestone", [], [], ["M0"], None, "infra", "HLD", "§18", None, None),
 ("P1Q-2", P, "Policy engine selection (OPA/Rego vs Cedar) and bundle signing approach",
  "Architect + Security", "M1", "milestone", [], ["EL-PDP"], ["M1"], None, "infra", "HLD", "§18", None, None),
 ("P1Q-3", P, "Inference provider, Canadian-region guarantee, retention and training terms",
  "Procurement + Security", "M2", "milestone", [], ["EL-RT"], ["M2"], None, "infra", "HLD", "§18", None, None),
 ("P1Q-4", P, "Kill-switch target time (the [target] in FR-L6) for Phase One measurement",
  "Operations + Security", "M5", "milestone", ["FR-L6"], ["INV-9", "FR-L6", "EL-KILL"], ["M5"], None, "killtime", "HLD", "§18",
  "Folds the FR-L6 [target] kill/rollback-time parameter (see param_ref). Referenced by INV-9 open_parameters.",
  {"requirement": "FR-L6", "token": "[target] minutes kill-switch/rollback time"}),
 ("P1Q-5", P, "Directory freshness-class thresholds and correction SLA for the synthetic directory",
  "Product + Operations", "M4", "milestone", [], ["EL-SDIR"], ["M4"], None, "directory", "HLD", "§18", None, None),
 ("P1Q-6", P, "Retention durations for synthetic corpora and audit content-access grants",
  "Privacy Officer", "M3", "milestone", [], [], ["M3"], None, "retention", "HLD", "§18", None, None),
 ("P1Q-7", P, "Composition and terms of reference for the Phase One red team",
  "Security", "M9", "milestone", [], [], ["M9"], None, "redteam", "HLD", "§18", None, None),
 ("P1Q-8", P, "Participant recruitment, safeguarding protocol and compensation",
  "Product + Equity Council", "M2", "milestone", ["PH-7"], [], ["M2"], None, "participants", "HLD", "§18", None, None),
 ("P1Q-9", P, "Indigenous data classification tagging design",
  "Indigenous data governance partner", "M3", "milestone", ["§8.2"], ["FR-E2"], ["M3"], None, "indigenous", "HLD", "§18", None, None),
 ("P1Q-10", P, "Which two synthetic jurisdictions, and whether they shadow real jurisdictional structures",
  "Product + Legal", "M4", "milestone", [], ["EL-JCFG"], ["M4"], None, "jurisdictions", "HLD", "§18", None, None),
 ("P1Q-11", P, "Whether the audit checkpoint publication uses an internal or external transparency mechanism",
  "Security + Governance", "M8", "milestone", [], ["EL-AUDIT"], ["M8"], None, "audit_transparency", "HLD", "§18", None, None),
 ("P1Q-12", P, "Definition of \"critical finding\" for adversarial gate-blocking",
  "Security + Clinical Safety", "M1", "milestone", [], ["INV-1", "EL-GATE"], ["M1", "promotion above demo"], None, "redteam", "HLD", "§18",
  "Referenced by INV-1 open_parameters as the gate-blocking threshold.", None),

 # ---------- derived_parameter nodes (bracketed values with no named question) ----------
 ("FR-C7[param]", PARAM, "Outcome capture rate target for pathway-outcome recording (FR-C7)",
  "TBD", "TBD", "unscoped", [], ["FR-C7"], [], None, "targets", "FRS", "§6.3",
  "Bracketed [target] left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-C7", "token": "[target] outcome capture rate"}),
 ("FR-D1[param]", PARAM, "Maximum words per de-escalation guidance unit (FR-D1)",
  "TBD", "TBD", "unscoped", [], ["FR-D1"], [], None, "coaching", "FRS", "§6.4",
  "Bracketed [N] left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-D1", "token": "[N] max words per guidance unit"}),
 ("FR-D2[param]", PARAM, "Minutes of tolerated user silence before prompting (FR-D2)",
  "TBD", "TBD", "unscoped", [], ["FR-D2"], [], None, "coaching", "FRS", "§6.4",
  "Bracketed [N] left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-D2", "token": "[N] minutes of tolerated silence"}),
 ("FR-E5[param]", PARAM, "Acceptable disparity threshold and the authority to change it (FR-E5 / §13.2)",
  "TBD", "TBD", "unscoped", ["FR-E6"], ["FR-E5"], ["pilot"], None, "equity", "FRS", "§13.2",
  "FRS §13.2 states the disparity threshold and its change-authority are an open policy decision, not a hyperparameter; owner not fixed in source (Equity Council candidate per FR-E6).",
  {"requirement": "FR-E5", "token": "acceptable disparity threshold and change-authority (FRS §13.2)"}),
 ("FR-F2[param]", PARAM, "Complexity/duration escalation-limit values (FR-F2)",
  "TBD", "TBD", "unscoped", ["Q-5"], ["FR-F2"], [], None, "triage", "FRS", "§6.6",
  "FR-F2 defines complexity/duration escalation limits but leaves the values unset; relates to the confidence-threshold question Q-5.",
  {"requirement": "FR-F2", "token": "complexity/duration escalation-limit values"}),
 ("FR-F5[param]", PARAM, "Maximum take-over transfer time (FR-F5)",
  "TBD", "TBD", "unscoped", [], ["FR-F5"], [], None, "workforce", "FRS", "§6.6",
  "Bracketed [N] seconds left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-F5", "token": "[N] seconds max take-over transfer time"}),
 ("FR-G2[param]", PARAM, "Worker-rated summary-accuracy target (FR-G2)",
  "TBD", "TBD", "unscoped", [], ["FR-G2"], [], None, "workforce", "FRS", "§6.7",
  "Bracketed [target] left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-G2", "token": "[target] worker-rated summary accuracy"}),
 ("FR-H5[param]", PARAM, "Days to complete user-initiated deletion across stores and backups (FR-H5)",
  "TBD", "TBD", "unscoped", [], ["FR-H5"], [], None, "retention", "FRS", "§6.8",
  "Bracketed [N] days left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-H5", "token": "[N] days to complete deletion"}),
 ("FR-K4[param]", PARAM, "Hours to initiate mandatory post-incident review (FR-K4)",
  "TBD", "TBD", "unscoped", [], ["FR-K4"], [], None, "targets", "FRS", "§6.11",
  "Bracketed [N] hours left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "FR-K4", "token": "[N] hours to initiate post-incident review"}),
 ("NFR-9[param]", PARAM, "Peak concurrent sessions per region sustained without degradation (NFR-9)",
  "TBD", "TBD", "unscoped", [], ["NFR-9"], [], None, "infra", "FRS", "§7.2",
  "Bracketed [N] left unset in FRS; owner/needed_by not stated in source.",
  {"requirement": "NFR-9", "token": "[N] peak concurrent sessions per region"}),
]

DOC_VER = {"FRS": "v1.1", "SAD": "v0.1", "HLD": "v0.1"}

# ---- assign model AQ ids in source order -----------------------------------
model_id = {}
for i, rec in enumerate(SRC, start=1):
    model_id[rec[0]] = f"AQ-{i}"

# ---- cluster -> members (for relates_to) -----------------------------------
clusters = {}
for rec in SRC:
    clusters.setdefault(rec[10], []).append(rec[0])  # rec[10] == cluster tag

written = []
for rec in SRC:
    (source_ref, layer, question, owner, needed_by, scale, depends_on, affects,
     blocks, phase_scope, cluster, doc, ref, dnote, param_ref) = rec
    mid = model_id[source_ref]
    relates = sorted(
        (model_id[o] for o in clusters[cluster] if o != source_ref),
        key=lambda x: int(x.split("-")[1]))
    kind = "derived_parameter" if layer == PARAM else "source_question"
    node = {
        "id": mid,
        "schema_version": SV,
        "status": "open",
        "layer": layer,
        "kind": kind,
        "question": question,
        "owner": owner,
        "needed_by": needed_by,
        "needed_by_scale": scale,
        "source": {"doc": doc, "doc_version": DOC_VER[doc], "ref": ref, "source_ref": source_ref},
        "opened": "2026-07-22",
    }
    if depends_on: node["depends_on"] = depends_on
    if relates: node["relates_to"] = relates
    if affects: node["affects"] = affects
    if blocks: node["blocks"] = blocks
    if phase_scope: node["phase_scope"] = phase_scope
    if param_ref: node["param_ref"] = param_ref
    if dnote: node["derivation_note"] = dnote
    (QDIR / f"{mid}.json").write_text(json.dumps(node, indent=2, ensure_ascii=False) + "\n")
    written.append((mid, source_ref, layer))

# ---- mapping index ---------------------------------------------------------
index = {
    "register": "CARE-Link Open Questions register",
    "namespace_note": "Model AQ-* is a unified series distinct from SAD §16's own AQ-1..14; see source.source_ref on each node and README.md. Minting this over SAD's AQ-* is the collision ADR-1 flagged for ADR-*; ratify via an ADR.",
    "counts": {
        "total": len(written),
        "product_Q": sum(1 for _, _, l in written if l == Q),
        "architecture_AQ": sum(1 for _, _, l in written if l == A),
        "phase_one_P1Q": sum(1 for _, _, l in written if l == P),
        "derived_parameter": sum(1 for _, _, l in written if l == PARAM),
    },
    "mapping": [{"model_id": m, "source_ref": s, "layer": l} for m, s, l in written],
}
(QDIR / "index.json").write_text(json.dumps(index, indent=2, ensure_ascii=False) + "\n")
print(f"Wrote {len(written)} question nodes + index.json to {QDIR}")
print("counts:", index["counts"])
