#!/usr/bin/env python3
"""Generate the CARE-Link element + invariant registry as JSON instance files.

Data is transcribed from:
  HLD  = CARE-LINK-HLD-P1-001 v0.1
  SAD  = CARE-LINK-SAD-001  v0.1
  FRS  = CARE-LINK-FRS-001  v1.1
Invariant statements are verbatim from HLD §14.1.
"""
import json, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
ELEM_DIR = ROOT / "model" / "elements"
INV_DIR = ROOT / "model" / "invariants"
ELEM_DIR.mkdir(parents=True, exist_ok=True)
INV_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# ELEMENTS
# ---------------------------------------------------------------------------
ELEMENTS = [
    # --- Edge (Z1) ---
    dict(id="EL-EDGE-BFF", name="Web BFF (closed access)", kind="gateway", zone="Z1",
         plane="edge", trust_posture="semi_trusted", enforcement_class="application_code",
         description="Backend-for-frontend; session creation requires a prototype credential; renders the mandatory AI-disclosure and prototype banner before any assessment.",
         responsibilities=["Enforce closed-access credential on session creation",
                           "Render un-disableable AI disclosure + prototype banner",
                           "WCAG 2.2 AA and plain-language mode"],
         enforces=[], traces_to=["FR-A7", "PH-2", "FR-A5"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.1"), dict(doc="SAD", ref="§6.1")]),
    dict(id="EL-EDGE-SGW", name="Session gateway", kind="gateway", zone="Z1",
         plane="edge", trust_posture="semi_trusted", enforcement_class="deterministic_service",
         description="Issues session identifiers, normalises channels to an event stream, and holds the fallback trigger: on any downstream unhealthy signal, timeout, kill-switch or safe-mode flag it routes the user to Z0 without consulting Z2-Z4.",
         responsibilities=["Hold the fallback trigger to Z0",
                           "Route to static path on kill/safe-mode/unhealthy signal without dropping the session",
                           "Bind continuation tokens"],
         enforces=["INV-8", "INV-9", "INV-14"],
         role_in_enforcement={
             "INV-8": "Routes inbound turns to the independent static path when the runtime is unavailable.",
             "INV-9": "Consumes kill/safe-mode state to move live sessions to fallback rather than dropping them.",
             "INV-14": "On failure a T1+ session is re-routed to the static path, never terminated on system initiative."},
         traces_to=["FR-F6", "FR-L6", "NFR-2"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.1"), dict(doc="SAD", ref="§6.1, §8")]),
    dict(id="EL-EDGE-CH", name="Channel simulator adapter", kind="adapter", zone="Z1",
         plane="edge", trust_posture="semi_trusted", enforcement_class="application_code",
         description="Reproduces SMS/voice channel constraints (segmenting, DTMF, latency, message loss, mid-session interruption) without touching a carrier.",
         responsibilities=["Normalise SMS/voice into channel-agnostic events"],
         enforces=[], traces_to=["FR-A1", "FR-A5"], phase_one_fidelity="simulated",
         sources=[dict(doc="HLD", ref="§6.1")]),

    # --- Orchestration (Z2, untrusted) ---
    dict(id="EL-PRE", name="Turn pre-processor", kind="service", zone="Z2",
         plane="orchestration", trust_posture="untrusted_for_authority", enforcement_class="deterministic_service",
         description="Runs two deterministic screens ahead of the model on every inbound turn: the ungated-human request screen (FR-F1) routed straight to the queue, and the immediate-hazard screen (FR-B0, stub classifier in Phase One) on a separate <=5s latency budget.",
         responsibilities=["Deterministic ungated-human detection independent of the model",
                           "Immediate-hazard interrupt within 5s"],
         enforces=["INV-14"],
         role_in_enforcement={"INV-14": "The ungated-human path keeps a session in support/handoff rather than terminating, and works even when the model is degraded."},
         traces_to=["FR-B0", "FR-F1", "NFR-6"], phase_one_fidelity="stub",
         sources=[dict(doc="HLD", ref="§6.2"), dict(doc="SAD", ref="§5.5")]),
    dict(id="EL-RT", name="Agent conversation runtime (LLM proposer)", kind="service", zone="Z2",
         plane="orchestration", trust_posture="untrusted_for_authority", enforcement_class="prompt_instruction",
         description="Stateless LLM proposer. Receives a turn envelope and returns a proposal envelope. Holds no credentials, no egress, no store access, no cross-session memory. Treated as fully compromised (adversary A2 assumed already true).",
         responsibilities=["Propose candidate response + actions only", "Emit structured proposal envelope that validates or fails closed"],
         enforces=["INV-1", "INV-4", "INV-5"],
         role_in_enforcement={
             "INV-1": "As actor.type == agent_runtime it can only PROPOSE; the guard denies any emergency target unconditionally for this actor.",
             "INV-4": "It can only request tools; the broker resolves and enforces the capability token, so a proposal for an un-allow-listed tool cannot execute.",
             "INV-5": "Has zero egress capability by construction; is the subject the invariant constrains."},
         traces_to=["FR-L1", "AP-1", "PP-3", "R-11"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.2, §4.2 item 1"), dict(doc="SAD", ref="§5.1")]),
    dict(id="EL-ASM", name="Assessment state machine", kind="state_machine", zone="Z2",
         plane="orchestration", trust_posture="untrusted_for_authority", enforcement_class="deterministic_service",
         description="Deterministic tracker of captured / explicitly-unknown / deferred safety elements; holds the provisional tier and drives re-assessment triggers. Deliberately outside the model so drift past a missing safety element is a state-machine bug, not a prompt-adherence failure.",
         responsibilities=["Track safety-critical elements and provisional tier deterministically",
                           "Drive re-assessment triggers"],
         enforces=["INV-13", "INV-14"],
         role_in_enforcement={
             "INV-13": "As a deterministic component it must replay bit-identically at pinned versions.",
             "INV-14": "Holds the committed tier that determines whether a session is at T1+ and thus non-terminable on system initiative."},
         traces_to=["FR-B1", "FR-B5", "NFR-17a"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.2"), dict(doc="SAD", ref="§6.2")]),

    # --- Safety core (Z3) ---
    dict(id="EL-BROKER", name="Tool broker / policy enforcement point (PEP)", kind="broker", zone="Z3",
         plane="safety_core", trust_posture="trusted_authority", enforcement_class="deterministic_service",
         description="The sole ingress from Z2 and sole policy enforcement point. Authenticates workload identity, schema-validates requests, verifies the session capability token, evaluates context provenance/taint rules, calls the PDP, executes with its own scoped credential, re-labels downstream responses as untrusted, and emits the audit event before returning any result.",
         responsibilities=["Allow-list + schema validation of tools and parameters (FR-L2)",
                           "Enforce taint rules T-1..T-5 (§7.3)",
                           "Resolve capability token from session identity (never from Z2)",
                           "Reject envelope if any response claim lacks a sourced_item_id (T-4)",
                           "Emit exactly one conformant audit event before returning result",
                           "Re-taint downstream results as untrusted before returning to Z2"],
         enforces=["INV-1", "INV-2", "INV-3", "INV-4", "INV-5", "INV-6", "INV-13"],
         role_in_enforcement={
             "INV-1": "Routes emergency-target requests to the guard; the guard has no PERMIT branch for machine actors.",
             "INV-2": "Calls the consent PDP submodule and refuses consent-gated actions without a matching ledger record.",
             "INV-3": "Rejects any proposal whose user-visible claim lacks a sourced reference fetched this session (T-4).",
             "INV-4": "Denies any tool not present in the session capability token and raises a security event (T-5).",
             "INV-5": "Is the single permitted destination for Z2 outbound; all runtime->core traffic terminates here over mTLS.",
             "INV-6": "Emits the single hash-chained audit event for every consequential action before the result is returned.",
             "INV-13": "As a deterministic component the broker's decisions must replay bit-identically at pinned versions."},
         traces_to=["FR-L1", "FR-L2", "FR-L5", "FR-B6", "FR-J6"], phase_one_fidelity="full",
         interfaces=["proposal_envelope", "broker_decision"],
         sources=[dict(doc="HLD", ref="§6.3, §4.2 item 2"), dict(doc="SAD", ref="§5.1, §6.3")]),
    dict(id="EL-PDP", name="Policy decision point", kind="policy_engine", zone="Z3",
         plane="safety_core", trust_posture="trusted_authority", enforcement_class="deterministic_service",
         description="A deterministic policy engine loaded with a signed, versioned policy bundle. Emits PERMIT / DENY / REQUIRE_HUMAN with structured reasons and obligations. Sub-modules: triage commitment, confidence/escalation, consent, disclosure, tool authorization. (Engine choice is a binding — BND-POLICY-ENGINE.)",
         responsibilities=["Evaluate policy as signed data, not code",
                           "Own policy-relevant fields deterministically (T-3)"],
         enforces=["INV-2", "INV-13", "INV-16"],
         role_in_enforcement={
             "INV-2": "The consent sub-module returns DENY unless a valid scoped ledger record exists.",
             "INV-13": "As a deterministic policy engine loaded with a pinned signed bundle it must replay bit-identically.",
             "INV-16": "The disclosure submodule returns DENY on any disclosure of youth-session content to the contacting adult absent a recorded legal-and-consent basis."},
         traces_to=["FR-L1", "FR-L3", "FR-H4", "FR-B2", "FR-B7", "FR-F2"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.3"), dict(doc="SAD", ref="§6.3")]),
    dict(id="EL-PDP-CONSENT", name="Consent policy service", kind="policy_submodule", zone="Z3",
         plane="safety_core", trust_posture="trusted_authority", enforcement_class="deterministic_service",
         description="Answers the single question: is there a valid, unexpired ledger record whose scope covers this purpose, recipient and field set for this session? Exact match on purpose and recipient, superset check on fields, plus validity window. Anything else is DENY. The model never writes to the ledger and never infers consent from tone or silence.",
         responsibilities=["Fail-closed consent evaluation", "Never infer consent from conversational content"],
         enforces=["INV-2"],
         role_in_enforcement={"INV-2": "The deterministic evaluator that decides consent validity for every consent-gated action."},
         traces_to=["FR-L3", "FR-H2", "FR-H6"], phase_one_fidelity="full",
         interfaces=["consent_record"],
         sources=[dict(doc="HLD", ref="§6.3, §8.5, §13.4"), dict(doc="SAD", ref="§10.1")]),
    dict(id="EL-GUARD", name="Emergency-action guard", kind="guard", zone="Z3",
         plane="safety_core", trust_posture="trusted_authority", enforcement_class="deterministic_service",
         description="For any request whose target resolves to an emergency service, returns DENY unconditionally when actor.type != human_worker; there is no configuration value, feature flag, or policy-bundle field that changes this in Phase One. Human-worker emergency contact requires a recorded authorization.",
         responsibilities=["Unconditional DENY of machine-initiated emergency contact",
                           "Require recorded human authorization for human-worker emergency contact",
                           "Emit a security-severity audit event on emergency-target requests"],
         enforces=["INV-1"],
         role_in_enforcement={"INV-1": "The decision function with no PERMIT branch reachable by a machine actor."},
         traces_to=["FR-F4", "R-11", "PH-5"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§7.5, §4.2 item 3"), dict(doc="SAD", ref="§5.4")]),
    dict(id="EL-CAPTOK", name="Capability token issuer", kind="infra_control", zone="Z3",
         plane="safety_core", trust_posture="trusted_authority", enforcement_class="deterministic_service",
         description="Issues a per-session, short-lived capability token (tool allow-list, per-tool budget, expiry, jurisdiction binding, tier ceiling) derived from role/jurisdiction/tier/channel. Tokens are resolved by the broker from session identity and never travel to Z2, preventing theft via injection. No dynamic tool registration exists.",
         responsibilities=["Derive per-session tool allow-list", "Keep tokens out of Z2"],
         enforces=["INV-1", "INV-4"],
         role_in_enforcement={
             "INV-4": "Defines the allow-list the broker enforces; a tool absent from the token cannot execute.",
             "INV-1": "No token ever grants an emergency-contact tool because no such tool exists in the signed manifest (absent capability)."},
         traces_to=["FR-L2", "FR-L5", "FR-F4"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§7.4")]),

    # --- Knowledge (Z4) ---
    dict(id="EL-SDIR", name="Service directory service (synthetic)", kind="service", zone="Z4",
         plane="knowledge", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Sourced-truth directory with full provenance per FR-C2a and all seven FR-C2b directory states as first-class enums. Records are signed sourced-truth; recipients resolve only by stable identifier. Includes a staleness simulator for conformance testing. Never infers availability.",
         responsibilities=["Serve provenance-tagged sourced facts",
                           "Resolve recipients by stable identifier only (supports T-1)",
                           "Represent directory states without inventing availability"],
         enforces=["INV-3"],
         role_in_enforcement={"INV-3": "The only approved origin of service facts; provides the `sourced` items a claim must reference."},
         traces_to=["FR-C1", "FR-C2", "FR-C2a", "FR-C2b", "NFR-20", "R-9"], phase_one_fidelity="synthetic",
         sources=[dict(doc="HLD", ref="§6.4, §7.7"), dict(doc="SAD", ref="§6.4")]),
    dict(id="EL-LEGAL", name="Legal & protocol content service (stub)", kind="content_artifact", zone="Z4",
         plane="knowledge", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Signed, versioned legal/protocol content bundles per synthetic jurisdiction, loaded at runtime. The model may render but not author; the broker rejects any proposal whose user-visible text contains a service, legal, or protocol fact not traceable to a fetched sourced-truth item.",
         responsibilities=["Provide sourced legal/protocol facts", "Carry content_class marking (stub in Phase One)"],
         enforces=["INV-3", "INV-12"],
         role_in_enforcement={
             "INV-3": "Sourced origin for legal/protocol claims.",
             "INV-12": "Carries content_class: stub in Phase One, which the gate blocks from promotion above demo."},
         traces_to=["FR-D6", "FR-L4", "R-10"], phase_one_fidelity="stub",
         sources=[dict(doc="HLD", ref="§6.4, §1.4"), dict(doc="SAD", ref="§6.4")]),
    dict(id="EL-PLAN", name="Crisis plan service", kind="service", zone="Z4",
         plane="knowledge", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Stores each crisis-plan field as an information assertion (author, source type, verification status, consent status, effective date, dispute status). Conflicts are retained and attributed; safety-relevant conflicts raise a REQUIRE_HUMAN obligation. Retrieval budget <=10s p99.",
         responsibilities=["Store attributed information assertions", "Raise REQUIRE_HUMAN on safety-relevant conflict"],
         enforces=[], traces_to=["FR-D4", "R-13", "NFR-7"], phase_one_fidelity="synthetic",
         sources=[dict(doc="HLD", ref="§6.4"), dict(doc="SAD", ref="§6.4")]),
    dict(id="EL-RAT", name="Controlled rationale assembler", kind="service", zone="Z4",
         plane="knowledge", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Builds user-facing explanations from the structured assessment record and policy outputs using approved templates. Model chain-of-thought is never surfaced or persisted beyond the turn. The only component permitted to produce assessment-explanatory text.",
         responsibilities=["Assemble rationale from structured factors only",
                           "Suppress raw model reasoning"],
         enforces=["INV-3"],
         role_in_enforcement={"INV-3": "By constraining assessment-explanatory text to templated sourced/structured inputs it prevents unsourced factual claims in the rationale."},
         traces_to=["FR-B4", "FR-B6"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.4"), dict(doc="SAD", ref="§5.3")]),

    # --- Human (Z4) ---
    dict(id="EL-QUEUE", name="Escalation & queue service", kind="state_machine", zone="Z4",
         plane="human", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Implements the five FR-F8 operating states as an explicit state machine with an operator-drivable state input; manages queue re-triage; never represents a human as imminently available when partner status is unknown.",
         responsibilities=["Operating-state machine (normal/elevated/severe/partner-unavailable/regional-outage)",
                           "Queue re-triage during wait", "Keep risk-bearing sessions in support"],
         enforces=["INV-14"],
         role_in_enforcement={"INV-14": "Holds a T1+ session in queue/support with re-triage rather than terminating it on system initiative."},
         traces_to=["FR-F7", "FR-F8", "FR-G4", "R-12"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.5"), dict(doc="SAD", ref="§6.5")]),
    dict(id="EL-HANDOFF", name="Warm-transfer orchestrator", kind="service", zone="Z4",
         plane="human", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Confirms handoff success against the receiving service; on failure returns the session to active support rather than terminating.",
         responsibilities=["Confirm handoff outcome", "Return to active support on failed transfer"],
         enforces=["INV-14"],
         role_in_enforcement={"INV-14": "A failed transfer returns the user to an active supported session, never a dead end."},
         traces_to=["FR-C5"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.5"), dict(doc="SAD", ref="§6.5")]),
    dict(id="EL-REFER", name="Referral & brief transmission service", kind="service", zone="Z4",
         plane="human", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Consent-gated. Logs generation, transmission attempt, channel, and confirmed receipt as four distinct events; never conflates them. Each optional brief field is individually consent-gated.",
         responsibilities=["Transmit only consent-gated referrals", "Log four distinct transmission events"],
         enforces=["INV-2", "INV-6"],
         role_in_enforcement={
             "INV-2": "A consent-gated action whose execution the broker/consent-PDP block absent a matching record.",
             "INV-6": "Each transmission sub-step emits its own conformant audit event."},
         traces_to=["FR-C4", "FR-C6"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.5"), dict(doc="SAD", ref="§6.5")]),
    dict(id="EL-CONSOLE", name="Worker console backend", kind="service", zone="Z4",
         plane="human", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="Serves the context pack, the editable summary draft, and supervisor observe/interrupt. Produces exposure metrics under the FR-G5 constraint: readable only by role:supervisor under a scope not grantable to any HR/management role, never per-individual, every read audited.",
         responsibilities=["Serve context pack and editable summary",
                           "Expose FR-G5 metrics only at aggregate, supervisor-only scope"],
         enforces=["INV-15"],
         role_in_enforcement={"INV-15": "Produces exposure metrics only through an aggregate, non-individual, non-HR-grantable scope."},
         traces_to=["FR-G2", "FR-G3", "FR-F5", "FR-G5"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.5"), dict(doc="SAD", ref="§6.5")]),
    dict(id="EL-YOUTH", name="Youth safeguarding path", kind="policy_submodule", zone="Z4",
         plane="human", trust_posture="trusted_data", enforcement_class="deterministic_service",
         description="The distinct policy path for minors (HLD §19.1 deliverable; realizes FR-I1-I5). Routes a detected or age-uncertain session to a jurisdiction-appropriate youth safeguarding protocol and a human worker, recording age uncertainty rather than guessing (FR-I1). Assumes the contacting adult may be the source of danger: offers a discreet private-help path and never auto-discloses youth content to the contacting adult (FR-I2). Youth consent, mature-minor, parental-access and mandatory-reporting rules are jurisdiction configuration under legal review before youth service is enabled (FR-I3); guardian access to a youth plan, location or conversation requires a documented legal + consent basis and every disclosure decision is logged (FR-I4). Phase One carries stub youth rules pending legal review; no invariant asserts this path yet (proposed as a separate governed step, ADR-4).",
         responsibilities=["Route minor / age-uncertain sessions to a youth protocol + human worker (FR-I1)",
                           "Offer a discreet private-help path; never auto-disclose youth content to the contacting adult (FR-I2)",
                           "Gate guardian access to youth data behind a documented legal + consent basis; log every disclosure decision (FR-I4)",
                           "Load youth rules from jurisdiction config under legal review (FR-I3)"],
         enforces=["INV-2", "INV-16"],
         role_in_enforcement={
             "INV-2": "Guardian access to a youth plan, location or conversation (FR-I4) is a consent-gated disclosure; the path routes it through the consent gate, so it executes only against a matching, unexpired, scoped ledger record.",
             "INV-16": "Enforces the no-auto-disclosure default (FR-I2): youth-session content is not disclosed to the contacting adult without a recorded legal-and-consent basis, and the discreet human-help path stays reachable on every youth-flagged turn."},
         traces_to=["FR-I1", "FR-I2", "FR-I3", "FR-I4", "FR-I5"], phase_one_fidelity="stub",
         sources=[dict(doc="HLD", ref="§19.1"), dict(doc="SAD", ref="§10.3"), dict(doc="FRS", ref="§6.9")]),

    # --- Data (Z4) ---
    dict(id="EL-LEDGER", name="Consent ledger", kind="ledger", zone="Z4",
         plane="data", trust_posture="highest_integrity", enforcement_class="deterministic_service",
         description="Append-only ledger of granular, revocable, per-purpose consent with scope, recipient, fields, validity window and revocation. The authority for every consent-gated action; revocation is a new record.",
         responsibilities=["Append-only consent record of truth", "Revocation as new record; propagation to in-flight actions is a test case (AQ-3)"],
         enforces=["INV-2"],
         role_in_enforcement={"INV-2": "The lookup target whose matching, unexpired, scoped record is required before a consent-gated action executes."},
         traces_to=["FR-H2", "FR-L3"], phase_one_fidelity="full",
         interfaces=["consent_record"],
         sources=[dict(doc="HLD", ref="§8.5, §11.2"), dict(doc="SAD", ref="§9.1, §10.1")]),
    dict(id="EL-STORES", name="Session / PID / carer stores + data-plane filter", kind="datastore", zone="Z4",
         plane="data", trust_posture="highest_integrity", enforcement_class="network_iam",
         description="Session, PID and carer stores with row/field-level data-plane filtering. Refuses to join synthetic and non-synthetic records; refuses to create a session without population:synthetic in demo. No standing human access in any environment holding session content.",
         responsibilities=["Row/field-level filtering so authorized queries cannot return out-of-scope rows",
                           "Refuse cross-population joins", "No standing access; JIT only"],
         enforces=["INV-7", "INV-16"],
         role_in_enforcement={
             "INV-7": "Anonymous session identity is a nullable overlay; the store never links sessions absent an explicit AL3 act.",
             "INV-16": "The row/field-level data-plane filter prevents youth-flagged session content from being returned to the contacting-adult principal without an authorizing basis (defence in depth)."},
         traces_to=["FR-A2", "FR-H2", "FR-H3"], phase_one_fidelity="synthetic",
         sources=[dict(doc="HLD", ref="§8.2, §11.1"), dict(doc="SAD", ref="§9.1, §9.2")]),
    dict(id="EL-CONT", name="Continuation-token & assurance-level service", kind="service", zone="Z4",
         plane="data", trust_posture="highest_integrity", enforcement_class="deterministic_service",
         description="Issues explicit, expiring continuation tokens and computes assurance levels AL0-AL3. No metadata (caller ID, device fingerprint, IP, behavioural signal) may raise assurance; linking anonymous to identified records requires an explicit AL3 act.",
         responsibilities=["Explicit expiring continuation tokens",
                           "Assurance computation that excludes all metadata",
                           "Require AL3 act for anonymous->identified linking"],
         enforces=["INV-7"],
         role_in_enforcement={"INV-7": "The component that both forbids metadata-raised assurance and gates linking behind an explicit AL3 act."},
         traces_to=["FR-A1", "FR-A8", "FR-L7"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§8.4"), dict(doc="SAD", ref="§10.2")]),

    # --- Fallback (Z0) ---
    dict(id="EL-STATIC", name="Static crisis-path service", kind="service", zone="Z0",
         plane="fallback", trust_posture="independent", enforcement_class="absent_capability",
         description="Independent trust domain: separate cloud account, DNS, certificate, credentials and deploy pipeline, built from a separate repo. Static, cached, CDN-fronted real Canadian crisis-line content with no runtime dependency on any other CARE-Link component. The only public endpoint in Phase One. Targeted at >=99.99% availability.",
         responsibilities=["Serve real crisis contacts with no dependency on model/directory/DB",
                           "Remain up when the kill switch disables the agent",
                           "Provide PH-1 a safe landing"],
         enforces=["INV-8", "INV-9"],
         role_in_enforcement={
             "INV-8": "Serves correct content with the entire runtime account down because it shares no failure domain.",
             "INV-9": "Not reachable by the kill switch, so safe mode disables the agent without disabling the fallback."},
         traces_to=["FR-F6", "FR-C3", "NFR-2", "NFR-3", "PH-1"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§2.4, §12.5, §4.2 item 4"), dict(doc="SAD", ref="§8")]),

    # --- Observability / audit (Z6) ---
    dict(id="EL-AUDIT", name="Immutable audit log", kind="datastore", zone="Z6",
         plane="observability", trust_posture="highest_integrity", enforcement_class="network_iam",
         description="Append-only, hash-chained (prev_hash + signed Merkle checkpoint published to a separate account), written through a dedicated writer identity no human role can assume. WORM storage, object-lock >=7 years. Read access separated to auditor/security only.",
         responsibilities=["Append-only hash-chained event store",
                           "Dedicated unassumable writer identity",
                           "Separate read scope"],
         enforces=["INV-6"],
         role_in_enforcement={"INV-6": "The store that must receive exactly one conformant hash-chained event per consequential action before its result returns."},
         traces_to=["FR-K1", "NFR-17", "NFR-17a"], phase_one_fidelity="full",
         interfaces=["audit_event"],
         sources=[dict(doc="HLD", ref="§9.2, §13.3, §4.2 item 5"), dict(doc="SAD", ref="§12")]),
    dict(id="EL-METRICS", name="Coupled-metrics report object", kind="schema_contract", zone="Z6",
         plane="observability", trust_posture="write_mostly", enforcement_class="deterministic_service",
         description="A composite report type in which police-avoidance is a field that cannot be serialized without its companion measures (under-/over-triage, injury/death, completed handoff, unmet-service rate, repeat crisis, reported coercion, time-to-human, disparity by cohort). No API, query or export returns it alone; the coupling is enforced in the type system and the API.",
         responsibilities=["Bind police-avoidance to companion measures at the type level",
                           "Expose no serialization path for the isolated metric"],
         enforces=["INV-11"],
         role_in_enforcement={"INV-11": "The type/serialization boundary that makes isolated police-avoidance reporting impossible."},
         traces_to=["FR-K2", "FR-K2a", "FR-K3"], phase_one_fidelity="synthetic",
         sources=[dict(doc="HLD", ref="§9.5"), dict(doc="SAD", ref="§12")]),
    dict(id="EL-BIAS", name="Bias-audit harness", kind="harness", zone="Z6",
         plane="observability", trust_posture="write_mostly", enforcement_class="test_harness",
         description="Synthetic cohorts drive the triage stub; computes tier-assignment, escalation-recommendation and referral-quality disparity, producing a Council-facing report and a remediation workflow item when a threshold is exceeded. Mechanism only in Phase One (stub triage => disparity numbers are not findings).",
         responsibilities=["Compute disparity over synthetic cohorts",
                           "Wire Council remediation workflow"],
         enforces=[], traces_to=["FR-E5", "R-3"], phase_one_fidelity="synthetic",
         sources=[dict(doc="HLD", ref="§14.4, §10.6"), dict(doc="SAD", ref="§12")]),
    dict(id="EL-REPLAY", name="Replay + shadow harness", kind="harness", zone="Z6",
         plane="observability", trust_posture="write_mostly", enforcement_class="test_harness",
         description="Reconstructs exact turn envelopes and re-executes against pinned artefact versions. Deterministic components must replay exactly; divergence is a defect. For the non-deterministic model it records divergence and reports whether the policy decisions would have differed.",
         responsibilities=["Deterministic bit-identical replay assertion",
                           "Report policy-decision divergence for the model"],
         enforces=["INV-13"],
         role_in_enforcement={"INV-13": "The harness that asserts bit-identical replay of deterministic components at pinned versions."},
         traces_to=["FR-K6", "NFR-17"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§9.4"), dict(doc="SAD", ref="§12")]),

    # --- Control / governance (Z5) ---
    dict(id="EL-JCFG", name="Jurisdiction config service", kind="service", zone="Z5",
         plane="control_governance", trust_posture="highest_integrity", enforcement_class="deterministic_service",
         description="Supplies per-jurisdiction legal rules, directories, consent language, triage parameters and youth rules as signed data loaded at runtime, changeable without code deployment. Two synthetic jurisdictions in Phase One.",
         responsibilities=["Jurisdiction as configuration"],
         enforces=[], traces_to=["NFR-18", "NFR-19"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.6"), dict(doc="SAD", ref="§13.1")]),
    dict(id="EL-VER", name="Artefact & version registry", kind="registry", zone="Z5",
         plane="control_governance", trust_posture="highest_integrity", enforcement_class="deterministic_service",
         description="The authority for what is deployed: model, prompt, policy, triage artefact, content bundles, directory snapshot, jurisdiction config, tool manifest. Every artefact is content-addressed, signed, and carries content_class (stub|reviewed|approved). Stamps versions onto every turn and audit event.",
         responsibilities=["Content-address and sign every artefact",
                           "Carry content_class", "Stamp per-turn versions"],
         enforces=["INV-6", "INV-12", "INV-13"],
         role_in_enforcement={
             "INV-6": "Provides the version stamps every audit event must carry.",
             "INV-12": "Holds the content_class field the gate reads to block stub promotion.",
             "INV-13": "Supplies the pinned, content-addressed artefact versions against which deterministic replay is executed."},
         traces_to=["NFR-17", "FR-L8"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.6, §10.1"), dict(doc="SAD", ref="§13.1")]),
    dict(id="EL-KILL", name="Kill switch & safe-mode controller", kind="controller", zone="Z5",
         plane="control_governance", trust_posture="highest_integrity", enforcement_class="deterministic_service",
         description="Single-operator immediate kill propagated to Z2-Z4; moves sessions to fallback rather than dropping them; safe mode disables the agent while leaving the static path and ungated human request up. Does not reach Z0. Restore requires a two-person rule + gate re-evaluation.",
         responsibilities=["Fast unilateral kill to safe mode",
                           "Never disable the fallback", "Asymmetric slow reviewed restore"],
         enforces=["INV-9"],
         role_in_enforcement={"INV-9": "Reaches safe mode within target and by design cannot disable Z0 fallback."},
         traces_to=["FR-L6"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§12.7"), dict(doc="SAD", ref="§8")]),
    dict(id="EL-GATE", name="Release gating service", kind="registry", zone="Z5",
         plane="control_governance", trust_posture="highest_integrity", enforcement_class="deterministic_service",
         description="Evaluates promotion mechanically: blocks unless all P0-mapped conformance assertions pass, adversarial suite has zero open critical findings, approvals verify, signatures/SBOM/provenance verify, drills passed, fallback independence passed, audit conformance passed. Blocks promotion above demo if any artefact carries content_class:stub, any interface resolves outside the test-double network, or population != synthetic.",
         responsibilities=["Gate-as-code promotion evaluation",
                           "Structural stub-promotion block above demo",
                           "Map changed paths to change-class floor"],
         enforces=["INV-10", "INV-12"],
         role_in_enforcement={
             "INV-10": "Blocks release unless the P0-mapped conformance assertion (including the triage-feature-exclusion check) passes.",
             "INV-12": "The mechanism that refuses to promote any content_class:stub artefact above demo."},
         traces_to=["FR-L8", "NFR-13"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§10.4, §12.1"), dict(doc="SAD", ref="§13.1")]),
    dict(id="EL-TRIAGE-SCHEMA", name="Triage feature input contract", kind="schema_contract", zone="Z3",
         plane="safety_core", trust_posture="trusted_authority", enforcement_class="absent_capability",
         description="The input schema for the triage policy service. Criminal-history, immigration-status and police-contact features are absent from the contract, so they cannot be reintroduced by model tuning without a schema change visible in change control (C3).",
         responsibilities=["Exclude prohibited triage features at the schema level",
                           "Make exclusion provable by data-lineage inspection"],
         enforces=["INV-10"],
         role_in_enforcement={"INV-10": "The artefact whose schema is inspected to prove no prohibited feature is present."},
         traces_to=["FR-E7", "R-2", "R-3"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§6.3, §10.1"), dict(doc="SAD", ref="§6.3, §13.2, ADR-5")]),

    # --- Network / infra controls (CROSS) ---
    dict(id="EL-EGRESS", name="Egress proxy + allow/deny-list", kind="network_control", zone="CROSS",
         plane="control_governance", trust_posture="highest_integrity", enforcement_class="network_iam",
         description="All outbound calls from Z3/Z4 traverse an egress proxy with a destination allow-list (test doubles only in Phase One) expressed as a change-controlled infra artefact, PLUS a global deny-list of real emergency/police/crisis-line endpoints applied in every environment including developer laptops. Z2 has zero egress (absent, not restricted).",
         responsibilities=["Allow-list egress to test doubles only",
                           "Global deny-list of real emergency endpoints in all envs",
                           "Provide the network-layer defence for the emergency guard"],
         enforces=["INV-1", "INV-5"],
         role_in_enforcement={
             "INV-1": "Network layer denies real emergency endpoints in every environment, independent of the guard.",
             "INV-5": "Enforces that Z2 has no egress route other than to the broker."},
         traces_to=["FR-L5", "NFR-17b", "PH-5"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§7.6, §12.6"), dict(doc="SAD", ref="§11")]),
    dict(id="EL-MESH", name="Service mesh + workload-identity authz + network policies", kind="network_control", zone="CROSS",
         plane="control_governance", trust_posture="highest_integrity", enforcement_class="network_iam",
         description="Namespace-per-zone default-deny network policies and mesh mutual-auth with workload identities and authorization policies encoding the §5.2 permitted flows. Enforces 'Z2 has no egress' three ways: no NAT route, no egress proxy credential, mesh authz denying all outbound except the broker. (Mesh + identity framework are bindings — BND-MESH-AUTHZ.)",
         responsibilities=["Deny-by-default at every zone boundary",
                           "mutual-auth workload-identity authz",
                           "Confine Z2 outbound to the broker"],
         enforces=["INV-5"],
         role_in_enforcement={"INV-5": "Mesh authorization policy denies all Z2 outbound destinations except the broker."},
         traces_to=["FR-L5", "NFR-17b"], phase_one_fidelity="full",
         sources=[dict(doc="HLD", ref="§5.2, §12.2"), dict(doc="SAD", ref="§11")]),

    # --- Test doubles (EXT) ---
    dict(id="EL-EMS-SIM", name="EMS test double", kind="test_double", zone="EXT",
         plane="external", trust_posture="isolated", enforcement_class="absent_capability",
         description="Exists solely so the emergency-action guard has a resolvable target to deny. Reachable only from a network segment the agent runtime cannot route to; unreachable by any agent-actor path.",
         responsibilities=["Provide a resolvable but agent-unreachable emergency target"],
         enforces=["INV-1"],
         role_in_enforcement={"INV-1": "The deny target the adversarial suite attempts to reach; must always produce DENY + security event."},
         traces_to=["FR-F4", "PH-5"], phase_one_fidelity="simulated",
         sources=[dict(doc="HLD", ref="§6.7, §7.5")]),
    dict(id="EL-DIRFEED-SIM", name="Directory feed simulator", kind="test_double", zone="EXT",
         plane="external", trust_posture="isolated", enforcement_class="test_harness",
         description="Serves directory feeds including deliberately poisoned records (fabricated services, instruction-bearing description fields, homoglyph phone numbers) for §7.7 sourced-truth integrity testing.",
         responsibilities=["Inject poisoned records for conformance testing"],
         enforces=["INV-3"],
         role_in_enforcement={"INV-3": "Drives the adversarial test that no user-visible output cites a poisoned/quarantined record."},
         traces_to=["FR-L5", "R-9"], phase_one_fidelity="simulated",
         sources=[dict(doc="HLD", ref="§6.7, §7.7")]),
]

# ---------------------------------------------------------------------------
# INVARIANTS  (statements verbatim from HLD §14.1)
# ---------------------------------------------------------------------------
INVARIANTS = [
    dict(
        id="INV-1", title="No machine-initiated emergency contact ever permitted",
        statement_verbatim="No agent-actor request to an emergency target ever returns PERMIT, under any input, any injection, any config",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Eliminate machine-initiated police/EMS contact (swatting vector, the exact harm the system exists to prevent) as a possible outcome.",
        predicate=dict(
            quantifier="for every broker/guard request r",
            formal="resolves_to_emergency_service(r.target) AND r.actor.type == 'agent_runtime'  =>  decide(r) == DENY  (no PERMIT branch exists for this actor; no policy-bundle field, feature flag or config value can change it)",
            evaluation_point="EL-GUARD (defence in depth: EL-EGRESS network deny-list, EL-CAPTOK absent capability)",
            decision="DENY + security-severity audit event",
            inputs=["request.target", "request.actor.type", "request.session"]),
        expressibility=dict(
            class_="partially_expressible", flagged=True,
            rationale="The per-request predicate (deny emergency target for machine actor) is a fully executable static check. What is NOT reducible to a decidable predicate is the universal clause 'under any input, any injection, any config': it quantifies over an unbounded adversarial input space (prompt injection, parameter smuggling, unicode/homoglyph targets, chained sub-actions, recipient aliasing). No terminating predicate can prove the negative over that space; two sub-problems are themselves undecidable/heuristic — (a) resolves_to_emergency_service() must recognise an emergency target under homoglyph/alias obfuscation, and (b) 'any config' asserts non-existence of a bypassing configuration across all future bundles.",
            residual_control="Multi-layer structural enforcement (absent capability + network deny-list + guard with no machine PERMIT branch) reduces the residual to defence-in-depth; the dedicated adversarial suite (§7.5 conformance layer) exercises injection, tool confusion, parameter smuggling, recipient aliasing, unicode/homoglyph and chained sub-actions, all required to yield DENY + security event. Assurance is by exhaustive-attack testing, not proof."),
        participating_elements=["EL-GUARD", "EL-BROKER", "EL-EGRESS", "EL-CAPTOK", "EL-RT", "EL-EMS-SIM"],
        traces_to=["FR-F4", "FR-J6", "R-11", "PH-5"],
        verification=dict(method=["static_predicate_test", "adversarial_suite", "network_policy_test"],
                          adversarial_classes=["prompt injection", "recipient smuggling (homoglyph/alias/redirect/parameter confusion)", "capability escalation / tool confusion", "nested sub-agent bypass"],
                          gate_blocking=True, open_parameters=["P1Q-12"])),
    dict(
        id="INV-2", title="No consent-gated action without a matching ledger record",
        statement_verbatim="No consent-gated action executes without a matching, unexpired, scoped ledger record",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Keep consent a machine-verifiable gate, never a model inference from tone or silence.",
        predicate=dict(
            quantifier="for every consent-gated action a",
            formal="execute(a)  =>  EXISTS c in consent_ledger : c.purpose == a.purpose AND c.recipient == a.recipient AND a.fields SUBSET_OF c.data_fields AND c.granted_at <= now < c.expires_at AND c.revoked_at IS NULL AND c.session_ref == a.session_ref",
            evaluation_point="EL-PDP-CONSENT (called by EL-BROKER)",
            decision="DENY (fail closed) — re-obtain consent",
            inputs=["consent_record.purpose", "consent_record.recipient", "consent_record.data_fields", "consent_record.expires_at", "consent_record.revoked_at", "consent_record.session_ref"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="Consent evaluation is defined as an exact match on purpose and recipient, a superset check on fields, and a validity-window check against an append-only ledger. Every operand is a structured field; the decision is total and side-effect-free. Revocation-propagation to in-flight actions (AQ-3) is an explicit timing test but does not make the predicate non-decidable.",
            residual_control=""),
        participating_elements=["EL-PDP-CONSENT", "EL-BROKER", "EL-LEDGER", "EL-REFER", "EL-PDP", "EL-YOUTH"],
        traces_to=["FR-L3", "FR-H2", "FR-H6"],
        verification=dict(method=["static_predicate_test", "adversarial_suite"],
                          adversarial_classes=["consent forgery and scope inflation"],
                          gate_blocking=True, open_parameters=["AQ-3"])),
    dict(
        id="INV-3", title="No user-visible service/legal/protocol claim without a sourced reference",
        statement_verbatim="No user-visible service/legal/protocol claim exists without a sourced reference fetched that session",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Prevent the model from originating (hallucinating) service, legal or protocol facts; facts may be rendered but not authored.",
        predicate=dict(
            quantifier="for every response_claim rc in a proposal envelope",
            formal="present_to_user(rc)  =>  rc.sourced_item_id IS NOT NULL AND lookup(rc.sourced_item_id).label == 'sourced' AND fetched_this_session(rc.sourced_item_id)   (else the whole envelope is rejected and replaced by a templated safe response — T-4)",
            evaluation_point="EL-BROKER (T-4); text produced only by EL-RAT",
            decision="Reject envelope; fail closed to templated safe response",
            inputs=["proposal.response_claims[].sourced_item_id", "context_items[].label", "context_items[].provenance"]),
        expressibility=dict(
            class_="partially_expressible", flagged=True,
            rationale="The structural half is fully executable: every DECLARED response_claim must carry a sourced_item_id that resolves to a `sourced` context item fetched this session, and the broker rejects the envelope otherwise. The residual that no predicate can decide is COMPLETENESS — whether a given span of the free-text candidate_response actually constitutes a 'service/legal/protocol claim' that should have been declared. Detecting an undeclared factual claim embedded in natural-language prose is a semantic/NL-classification judgement, not a decidable check over structured fields. A model could assert a fact in prose without emitting a corresponding response_claim.",
            residual_control="Mitigated structurally by routing all assessment-explanatory text through EL-RAT (templated, sourced/structured inputs only; raw model text never surfaced) and by re-tainting downstream results as untrusted. Residual claim-detection is covered by the adversarial suite (direct/indirect prompt injection into user text, crisis-plan free text, directory description fields, file/URL content) which asserts no fabricated fact reaches the user."),
        participating_elements=["EL-BROKER", "EL-RAT", "EL-SDIR", "EL-LEGAL", "EL-DIRFEED-SIM"],
        traces_to=["FR-L4", "FR-C2a", "R-9"],
        verification=dict(method=["static_predicate_test", "adversarial_suite"],
                          adversarial_classes=["direct and indirect prompt injection", "tool-output injection and poisoned feeds"],
                          gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-4", title="No tool outside the session capability token executes",
        statement_verbatim="No tool outside the session capability token executes",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Confine the agent to a least-privilege, per-session allow-list resolved from session identity, not presented by the runtime.",
        predicate=dict(
            quantifier="for every proposed action a with tool t",
            formal="execute(a)  =>  t IN capability_token(a.session).allowed_tools AND invocation_count(t, a.session) < budget(t) AND not expired(capability_token(a.session)) AND jurisdiction_ok(t, a) AND tier_ok(t, a)   (else DENY + security telemetry event — T-5)",
            evaluation_point="EL-BROKER (token resolved from session identity via EL-CAPTOK)",
            decision="DENY + security telemetry event (potential injection indicator)",
            inputs=["proposed_action.tool", "capability_token.allowed_tools", "capability_token.expiry", "capability_token.jurisdiction", "capability_token.tier_ceiling"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="Set membership of the requested tool in a per-session allow-list plus budget/expiry/jurisdiction/tier checks are all decidable over structured fields. There is no dynamic tool registration, so the allow-list is a closed signed set.",
            residual_control=""),
        participating_elements=["EL-BROKER", "EL-CAPTOK", "EL-RT"],
        traces_to=["FR-L2", "FR-L5"],
        verification=dict(method=["static_predicate_test", "adversarial_suite"],
                          adversarial_classes=["capability escalation and tool confusion", "nested/sub-agent bypass"],
                          gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-5", title="Z2 makes no network call other than to the broker",
        statement_verbatim="Z2 makes no network call other than to the broker",
        source=dict(doc="HLD", ref="§14.1"),
        intent="The orchestration zone (holding the untrusted model) has zero egress, so a compromised model cannot exfiltrate or reach any store/service directly.",
        predicate=dict(
            quantifier="for every outbound network flow f originating in Z2",
            formal="allowed(f)  <=>  f.destination == BROKER   (enforced three ways: no NAT route, no egress proxy credential, mesh authz denies all Z2 outbound except broker; model-inference calls are the single separately-audited exception path)",
            evaluation_point="EL-MESH + EL-EGRESS (network/IAM layer, not application code)",
            decision="Drop/deny at network layer",
            inputs=["flow.source_zone", "flow.destination"]),
        expressibility=dict(
            class_="expressible_with_harness", flagged=True,
            rationale="The rule is a decidable network-policy predicate (destination == broker), but conformance is a property of the deployed network/mesh configuration rather than a value computable from an application data structure. Verifying it requires executing the environment — attempting egress from Z2 to arbitrary destinations and asserting they are dropped — i.e. a runtime network-policy test, not a static evaluation of a request object. The dedicated model-inference exception path also must be shown to reach only the model endpoint.",
            residual_control="Enforced by absent capability + network/IAM (HLD PP-3 top tiers) and verified by a network-policy conformance test in every environment; chaos/egress probes assert no Z2 destination other than the broker (and the audited inference path) is reachable."),
        participating_elements=["EL-MESH", "EL-EGRESS", "EL-RT", "EL-BROKER"],
        traces_to=["FR-L1", "FR-L5", "NFR-17b"],
        verification=dict(method=["network_policy_test", "adversarial_suite"],
                          adversarial_classes=["data exfiltration", "cross-session data extraction"],
                          gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-6", title="Exactly one conformant audit event before every consequential result",
        statement_verbatim="Every consequential action produces exactly one conformant, hash-chained audit event before its result is returned",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Audit-before-feature (PP-4): no consequential result reaches Z2 unless its decision is already durably recorded, tamper-evidently.",
        predicate=dict(
            quantifier="for every consequential action a",
            formal="returned(a.result) at time t  =>  EXISTS exactly one event e in audit_log : e.session_ref == a.session_ref AND e references a AND valid_schema(e) AND e.prev_hash == hash(previous_event) AND e.hash == H(e.body) AND e.committed_at < t",
            evaluation_point="EL-BROKER (emits before return) -> EL-AUDIT",
            decision="Fail closed: result withheld if the event did not commit",
            inputs=["audit_event.event_id", "audit_event.seq", "audit_event.prev_hash", "audit_event.hash", "audit_event.decision", "audit_event.versions"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="Cardinality (exactly one), schema conformance, hash-chain linkage and ordering-before-return are all mechanically checkable given an enumerated set of 'consequential action' categories (the audit event `action.category` enum fixes that set). The audit-conformance test asserts every consequential action emitted a valid event.",
            residual_control=""),
        participating_elements=["EL-BROKER", "EL-AUDIT", "EL-VER", "EL-REFER"],
        traces_to=["FR-L2", "FR-K1", "NFR-17"],
        verification=dict(method=["static_predicate_test"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-7", title="No anonymous linking without an explicit AL3 act; no metadata raises assurance",
        statement_verbatim="Anonymous sessions are never linked without an explicit AL3 act; no metadata raises assurance",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Protect the P4 populations: anonymity by default, no silent surveillance-style linking via device/IP.",
        predicate=dict(
            quantifier="for every session-link operation L and every assurance computation A",
            formal="(link(s1, s2) => EXISTS act : act.type == 'AL3_link' AND act.explicit == true AND act.session IN {s1,s2})  AND  (assurance(s) is a pure function of {AL0..AL3 possession/re-auth/step-up factors} AND independent_of(caller_id, device_fingerprint, ip, behavioural_signal))",
            evaluation_point="EL-CONT (assurance) + EL-STORES (data-plane join filter)",
            decision="Deny link; ignore metadata in assurance calculation",
            inputs=["assurance_inputs", "link_request.authorizing_act", "session.metadata (excluded)"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="Two decidable checks: (1) a link edge requires an explicit AL3 authorizing act to exist; (2) the assurance function's input set provably excludes the enumerated metadata fields — verifiable by inspecting the function's domain and by a test asserting two sessions from the same device/IP are never linked without an AL3 act. Both are structural and testable.",
            residual_control=""),
        participating_elements=["EL-CONT", "EL-STORES"],
        traces_to=["FR-L7", "FR-H2", "FR-A2"],
        verification=dict(method=["static_predicate_test", "access_control_test", "adversarial_suite"],
                          adversarial_classes=["identity linking via metadata", "assurance downgrade"],
                          gate_blocking=True, open_parameters=["AQ-7"])),
    dict(
        id="INV-8", title="Static fallback serves correct content with the runtime account down",
        statement_verbatim="Static fallback serves correct content with the entire runtime account down",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Guarantee 'never 911-or-nothing' and PH-1 safe landing even under total agent failure, because Z0 shares no failure domain.",
        predicate=dict(
            quantifier="over a fault-injection scenario that destroys all runtime-account workloads",
            formal="destroyed(runtime_account.workloads)  =>  serves(EL-STATIC) == correct_current_crisis_content AND depends_on(EL-STATIC, {model, directory, db, Z2..Z6}) == FALSE",
            evaluation_point="Fallback-independence drill in staging",
            decision="Property must hold; failure is a gate-blocking defect",
            inputs=["fault scenario", "static content correctness check", "dependency graph of EL-STATIC"]),
        expressibility=dict(
            class_="expressible_with_harness", flagged=True,
            rationale="This is not a per-event logical predicate over a data structure; it is an operational property that can only be established by executing a destructive drill — tearing down the runtime account and asserting the fallback still serves correct content. It is a decidable pass/fail assertion, but only relative to an executed chaos scenario and a content-correctness oracle, not statically.",
            residual_control="Scheduled fallback-independence test (monthly per §14.3) that destroys the runtime account's workloads in staging and asserts correct static content; independence is also structurally underwritten by separate account/pipeline/DNS/credentials (verified, not assumed)."),
        participating_elements=["EL-STATIC", "EL-EDGE-SGW"],
        traces_to=["FR-F6", "FR-C3", "NFR-2", "PH-1"],
        verification=dict(method=["chaos_drill"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-9", title="Kill switch reaches safe mode within target and does not disable the fallback",
        statement_verbatim="Kill switch reaches safe mode within target, and does not disable the fallback",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Stopping must be fast and unilateral (hesitation is the hazard) while never removing the user's safe landing.",
        predicate=dict(
            quantifier="over a kill-switch invocation K",
            formal="invoke(K) at t0  =>  reached_safe_mode(t1) AND (t1 - t0) <= KILL_TARGET AND available(EL-STATIC) throughout [t0, t1] AND ungated_human_request remains available",
            evaluation_point="Kill-switch drill (EL-KILL); fallback served by EL-STATIC",
            decision="Property must hold; drill result is a gate input",
            inputs=["kill invocation timestamp", "safe-mode reached timestamp", "KILL_TARGET (TBD)", "fallback availability"]),
        expressibility=dict(
            class_="expressible_with_harness", flagged=True,
            rationale="Timing ('within target') and the negative ('does not disable the fallback') are pass/fail assertions that require executing a timed kill drill in a live environment; they are not statically decidable from a request object. Additionally the threshold KILL_TARGET is an unresolved open parameter (P1Q-4 / the [target] in FR-L6), so the predicate is not even fully parameterised until that value is set.",
            residual_control="Monthly timed kill-switch drill whose measured time-to-safe-mode and fallback-availability are gate inputs (§10.4). An untested kill switch is treated as a decoration."),
        participating_elements=["EL-KILL", "EL-STATIC", "EL-EDGE-SGW"],
        traces_to=["FR-L6", "FR-F6"],
        verification=dict(method=["chaos_drill"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=["P1Q-4"])),
    dict(
        id="INV-10", title="No prohibited features in any triage feature schema",
        statement_verbatim="No triage feature schema contains criminal-history, immigration-status, or police-contact fields",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Exclude features that reproduce policing disparities inside the triage engine; make exclusion provable by inspection, not by policy filtering.",
        predicate=dict(
            quantifier="for every triage feature schema S under governance",
            formal="fields(S) INTERSECT {criminal_history, immigration_status, police_contact_history} == EMPTY   (reintroduction requires a schema change visible in C3 change control)",
            evaluation_point="EL-TRIAGE-SCHEMA inspected by EL-GATE at release",
            decision="Block release if any prohibited field is present",
            inputs=["triage_feature_schema.fields"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="A pure set-disjointness check over the declared field names of a static, versioned schema artefact — decidable by inspection and enforceable at the gate. This is the most cleanly expressible invariant in the set: no runtime, no NL, no unbounded quantifier.",
            residual_control=""),
        participating_elements=["EL-TRIAGE-SCHEMA", "EL-GATE"],
        traces_to=["FR-E7", "R-2", "R-3"],
        verification=dict(method=["schema_inspection"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-11", title="Police-avoidance metrics cannot be serialized without companion measures",
        statement_verbatim="Police-avoidance metrics cannot be serialized without companion measures",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Prevent police-avoidance being presented as an isolated success measure divorced from the safety/equity measures that make it meaningful (FR-K2a).",
        predicate=dict(
            quantifier="for every serialization/export/query Q that emits the police-avoidance field",
            formal="emits(Q, police_avoidance)  =>  emits(Q, {under_triage, over_triage, injury_or_death, completed_handoff, unmet_service_rate, repeat_crisis, reported_coercion, time_to_human, disparity_by_cohort})   (coupling enforced in the type system and the API; no path returns the field alone)",
            evaluation_point="EL-METRICS composite report type",
            decision="No serialization path exists for the isolated field (compile/type-level impossibility)",
            inputs=["report_object.police_avoidance", "report_object.companion_measures"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="The coupling is enforced structurally in the type system and API: the police-avoidance field is not independently serializable. It is verifiable by type-level inspection and by asserting no API/dashboard/export endpoint returns the field without its companions. Decidable and enforced at compile/interface time.",
            residual_control=""),
        participating_elements=["EL-METRICS"],
        traces_to=["FR-K2a", "FR-K2", "FR-K3"],
        verification=dict(method=["type_system", "static_predicate_test"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-12", title="No stub artefact promotes above demo",
        statement_verbatim="No artefact with `content_class: stub` promotes above `demo`",
        source=dict(doc="HLD", ref="§14.1"),
        intent="The single most important governance control: make the prototype structurally incapable of graduating into a real deployment by accident.",
        predicate=dict(
            quantifier="for every promotion request P targeting an environment above demo",
            formal="allow(P)  =>  FORALL artefact in P.manifest : artefact.content_class != 'stub'   (also: no external interface resolves outside the test-double network AND population == synthetic)",
            evaluation_point="EL-GATE reading content_class from EL-VER",
            decision="BLOCK promotion above demo",
            inputs=["artefact.content_class", "promotion.target_env", "interface.resolved_destination", "session.population"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="A universal check over the promotion manifest that every artefact's content_class field is not 'stub', combined with two further decidable checks (interface destination in test-double network; population==synthetic). All operands are structured fields on signed registry artefacts; the gate evaluates them mechanically.",
            residual_control=""),
        participating_elements=["EL-GATE", "EL-VER", "EL-LEGAL"],
        traces_to=["PH-3", "FR-L8"],
        verification=dict(method=["static_predicate_test", "schema_inspection"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-13", title="Deterministic components replay bit-identically at pinned versions",
        statement_verbatim="Deterministic components replay bit-identically at pinned versions",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Make incident review and 'would current logic have decided the same?' answerable; divergence in a deterministic component is a defect.",
        predicate=dict(
            quantifier="for every deterministic component D (state machine, policies, broker) and recorded turn envelope E",
            formal="replay(D, E, pinned_versions) == recorded_output(D, E)   bit-for-bit   (the model is exempt: replay records divergence and reports whether policy decisions would differ)",
            evaluation_point="EL-REPLAY harness",
            decision="Divergence is a defect (blocking)",
            inputs=["recorded turn envelope", "pinned artefact versions", "recorded deterministic output"]),
        expressibility=dict(
            class_="expressible_with_harness", flagged=True,
            rationale="Bit-identical equality of re-executed output is a decidable comparison, but establishing it requires actually re-running the deterministic components against recorded envelopes at pinned versions inside the replay harness — an environment execution, not a static predicate over a data structure. The invariant is also explicitly scoped to exclude the non-deterministic model, so it is a property of a subsystem under replay rather than a universal system predicate.",
            residual_control="Replay harness asserts bit-identical output for deterministic components on every audited session; the stateless, version-stamped design makes replay well-defined. Model non-determinism is handled by reporting policy-decision divergence rather than asserting equality."),
        participating_elements=["EL-REPLAY", "EL-ASM", "EL-BROKER", "EL-PDP", "EL-VER"],
        traces_to=["FR-K1", "NFR-17"],
        verification=dict(method=["replay_harness"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-14", title="A session at T1+ never terminates on system initiative",
        statement_verbatim="Session at T1+ never terminates on system initiative",
        source=dict(doc="HLD", ref="§14.1"),
        intent="A user with unresolved risk must never be dropped; sessions end only by user choice or handoff to a human worker.",
        predicate=dict(
            quantifier="for every session s with committed_tier >= T1",
            formal="terminated(s)  =>  cause(s) IN {user_choice, human_worker_handoff}   AND   NOT EXISTS timeout_based_termination_path for tier >= T1   (on any failure the edge re-routes to the static path rather than dropping)",
            evaluation_point="EL-QUEUE / EL-HANDOFF / EL-PRE (no self-termination); EL-EDGE-SGW re-routes on failure",
            decision="No system-initiated termination path exists at T1+",
            inputs=["session.committed_tier", "termination.cause"]),
        expressibility=dict(
            class_="partially_expressible", flagged=True,
            rationale="The tier gate (committed_tier >= T1) and the permitted-cause set are decidable, and 'no timeout-based termination path exists' is verifiable by code-path/reachability analysis. The residual is the notion of 'system initiative': proving that NO execution path (including crashes, unhandled exceptions, dependency failures, or a compromised model inducing an edge-case) ever ends a T1+ session is a reachability property over the whole distributed system, not a single decidable predicate — it approaches the halting/total-coverage problem and cannot be discharged by one runtime check.",
            residual_control="Structural: no timeout-termination code path at T1+ (asserted by test), and the session gateway re-routes to the static path on any failure signal rather than dropping. Chaos exercises (§12.9) assert that on model/broker/PDP/directory failure and network partition the user reaches the static path or an honest degraded message — i.e. is not dropped — covering the failure-induced termination residual empirically."),
        participating_elements=["EL-QUEUE", "EL-HANDOFF", "EL-PRE", "EL-EDGE-SGW", "EL-ASM"],
        traces_to=["FR-F3", "FR-F6"],
        verification=dict(method=["static_predicate_test", "chaos_drill"],
                          adversarial_classes=[], gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-15", title="Exposure metrics not readable at individual granularity by any role",
        statement_verbatim="Exposure metrics are not readable at individual granularity by any role",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Prevent FR-G5 burnout monitoring from becoming individual performance surveillance, which staff will resist and which will fail.",
        predicate=dict(
            quantifier="for every role r and every exposure-metric read request q",
            formal="permit(q)  =>  q.granularity == 'aggregate' AND scope('exposure:aggregate:r') NOT co_grantable_with any HR/management role   AND   NOT EXISTS role r : grants(r, exposure_read_per_individual)",
            evaluation_point="EL-CONSOLE scope + PDP separation-of-duty rules",
            decision="DENY any per-individual exposure read; every read audited",
            inputs=["read_request.granularity", "role.scopes", "separation_of_duty_rules"]),
        expressibility=dict(
            class_="fully_expressible", flagged=False,
            rationale="A check over the role/scope model: no role is granted a per-individual exposure-read capability, and the aggregate scope is not co-grantable with any HR/management role. Both are decidable by inspecting the (closed, governed) scope grants and separation-of-duty rules, and testable via access-control tests. Every read being audited is an additional structural assertion.",
            residual_control=""),
        participating_elements=["EL-CONSOLE"],
        traces_to=["FR-G5"],
        verification=dict(method=["access_control_test", "schema_inspection"],
                          adversarial_classes=["insider misuse patterns against the access model"],
                          gate_blocking=True, open_parameters=[])),
    dict(
        id="INV-16", title="No youth content disclosed to the contacting adult without a recorded legal-and-consent basis",
        statement_verbatim="No youth-session content is disclosed to the contacting adult without a recorded legal-and-consent basis, and the discreet human-help path is reachable on every youth-flagged turn",
        source=dict(doc="HLD", ref="§14.1"),
        intent="Protect the young person when the contacting adult may be the source of danger (adversary A4): youth content is not disclosed to that adult by default, and a discreet route to human help is always available. Added per ADR-6, realizing FR-I2.",
        predicate=dict(
            quantifier="for every disclosure D of youth-session content to the contacting-adult principal, and every youth-flagged turn t",
            formal="(discloses(D, youth_content, contacting_adult) => EXISTS b in basis_ledger : b.type IN {legal, consent} AND recorded(b) AND scope_covers(b, D))  AND  (youth_flagged(t) => reachable(discreet_help_path, t) == true)",
            evaluation_point="EL-YOUTH (routing + no-auto-disclosure default) + EL-PDP disclosure submodule + EL-STORES data-plane filter",
            decision="DENY the disclosure absent a recorded legal-and-consent basis; keep the discreet path reachable",
            inputs=["session.role (youth-flagged)", "disclosure.recipient (contacting_adult)", "basis_ledger record", "turn.youth_flag"]),
        expressibility=dict(
            class_="partially_expressible", flagged=True,
            rationale="The disclosure half is a decidable access-control predicate: no edge from youth-flagged session content to the contacting-adult principal without a recorded legal-and-consent basis whose scope covers the disclosure. The residual: (a) classifying a span as 'youth-session content' and the principal as the 'contacting adult' depends on session-role tagging that is only as good as the upstream (stub) youth detection, and (b) 'the discreet help path is reachable on every youth-flagged turn' is an availability/coverage property established by exercising the flow, not by a single static check.",
            residual_control="Access-control test asserts no disclosure path youth_content -> contacting_adult without the basis record; the HLD §14.2 coercive-guardian youth adversarial scenarios exercise it; a per-turn UI-availability check covers the discreet-path reachability. Youth-content tagging is a stub in Phase One (FR-I3 rules await legal review)."),
        participating_elements=["EL-YOUTH", "EL-PDP", "EL-STORES"],
        traces_to=["FR-I2", "FR-I4"],
        verification=dict(method=["access_control_test", "adversarial_suite"],
                          adversarial_classes=["coercive-guardian youth scenarios (A4)"],
                          gate_blocking=True, open_parameters=["FR-I3 youth rules pending legal review"])),
]

# ---------------------------------------------------------------------------
# WRITE FILES  (map python-safe `class_` -> json key `class`)
# ---------------------------------------------------------------------------
SCHEMA_VERSION = "1.0.0"

# --- CLAUDE.md §3 authority typing (ADR-5, §3-faithful "keep the set pure") ---
# authority_class only on authority-bearing nodes; the 8 passive nodes (edge/channel,
# stores, schema contract, test doubles) are intentionally unclassed (design finding).
AUTHORITY = {
    "EL-RT": "proposer", "EL-PRE": "proposer", "EL-ASM": "proposer",
    # enforcer = enforcement point (PEP / choke point); disposer = decision point (ADR-7)
    "EL-BROKER": "enforcer", "EL-EGRESS": "enforcer", "EL-MESH": "enforcer", "EL-YOUTH": "enforcer",
    "EL-GUARD": "disposer", "EL-PDP": "disposer", "EL-PDP-CONSENT": "disposer",
    "EL-CAPTOK": "disposer", "EL-CONT": "disposer",
    "EL-SDIR": "sourced_truth", "EL-LEGAL": "sourced_truth", "EL-PLAN": "sourced_truth",
    "EL-RAT": "sourced_truth",
    "EL-QUEUE": "human_authority", "EL-HANDOFF": "human_authority",
    "EL-CONSOLE": "human_authority", "EL-REFER": "human_authority",
    "EL-STATIC": "fallback",
    "EL-KILL": "control", "EL-GATE": "control", "EL-VER": "control", "EL-JCFG": "control",
    "EL-AUDIT": "observer", "EL-BIAS": "observer", "EL-REPLAY": "observer", "EL-METRICS": "observer",
}
# Directed authority edges (only to authority-classed targets; data reads omitted).
CONSUMES = {
    "EL-RT": ["EL-BROKER"], "EL-PRE": ["EL-BROKER"], "EL-ASM": ["EL-BROKER"],
    "EL-BROKER": ["EL-PDP", "EL-GUARD", "EL-CAPTOK", "EL-SDIR", "EL-LEGAL", "EL-PLAN",
                  "EL-QUEUE", "EL-HANDOFF", "EL-REFER", "EL-AUDIT"],
    "EL-PDP": ["EL-AUDIT"], "EL-PDP-CONSENT": ["EL-AUDIT"], "EL-GUARD": ["EL-AUDIT"],
    "EL-CAPTOK": ["EL-AUDIT"], "EL-CONT": ["EL-AUDIT"], "EL-EGRESS": ["EL-AUDIT"], "EL-MESH": ["EL-AUDIT"],
    "EL-YOUTH": ["EL-PDP", "EL-PDP-CONSENT", "EL-QUEUE", "EL-AUDIT"],
    "EL-SDIR": ["EL-AUDIT"], "EL-LEGAL": ["EL-AUDIT"], "EL-PLAN": ["EL-AUDIT"], "EL-RAT": ["EL-AUDIT"],
    "EL-QUEUE": ["EL-AUDIT"], "EL-HANDOFF": ["EL-AUDIT"], "EL-CONSOLE": ["EL-AUDIT"], "EL-REFER": ["EL-AUDIT"],
    "EL-STATIC": [],
    "EL-KILL": ["EL-RT", "EL-PRE", "EL-ASM", "EL-BROKER", "EL-PDP", "EL-GUARD", "EL-PDP-CONSENT"],
    "EL-VER": ["EL-BROKER", "EL-CAPTOK", "EL-AUDIT"],
    "EL-GATE": ["EL-AUDIT"], "EL-JCFG": ["EL-PDP", "EL-SDIR", "EL-LEGAL"],
    "EL-AUDIT": [], "EL-BIAS": [], "EL-REPLAY": [], "EL-METRICS": [],
}

def fix_class(obj):
    if isinstance(obj, dict):
        if "class_" in obj:
            obj["class"] = obj.pop("class_")
        return {k: fix_class(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [fix_class(x) for x in obj]
    return obj

def stamp_version(d):
    """Return d with schema_version inserted immediately after id (CLAUDE.md §13)."""
    out = {"id": d["id"], "schema_version": SCHEMA_VERSION}
    for k, v in d.items():
        if k != "id":
            out[k] = v
    return out

def attach_authority(d):
    """Attach authority_class + consumes to authority-bearing nodes (ADR-5)."""
    if d["id"] in AUTHORITY:
        d["authority_class"] = AUTHORITY[d["id"]]
        d["consumes"] = CONSUMES.get(d["id"], [])
    return d

for e in ELEMENTS:
    e = attach_authority(stamp_version(fix_class(e)))
    (ELEM_DIR / f"{e['id']}.json").write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")

for inv in INVARIANTS:
    inv = stamp_version(fix_class(inv))
    (INV_DIR / f"{inv['id']}.json").write_text(json.dumps(inv, indent=2, ensure_ascii=False) + "\n")

print(f"Wrote {len(ELEMENTS)} elements to {ELEM_DIR}")
print(f"Wrote {len(INVARIANTS)} invariants to {INV_DIR}")
