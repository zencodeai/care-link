# CARE-Link — Phase One High-Level Design

**Prototype of the deterministic safety envelope for an agentic crisis-response system**

| Field | Value |
|---|---|
| Document ID | CARE-LINK-HLD-P1-001 |
| Version | 0.1 (Initial Phase One design for review) |
| Status | Draft — for engineering, security, privacy and governance review. **Not approved for build against real users, real crisis data, or real emergency interfaces.** |
| Date | 22 July 2026 |
| Traces to | CARE-LINK-FRS-001 v1.1 (20 Jul 2026); CARE-LINK-SAD-001 v0.1 (21 Jul 2026) |
| Owner | *[Solution Architect — to be assigned]* |
| Security owner | *[Security Lead — to be assigned]* |
| Review bodies | Security; Privacy Office; Clinical Safety Committee (scope-limitation review only); Lived Experience & Equity Advisory Council; Indigenous Data Governance partner |

---

## Table of contents

1. [Purpose, scope and non-goals](#1-purpose-scope-and-non-goals)
2. [The Phase One safety position](#2-the-phase-one-safety-position)
3. [Design principles for the prototype](#3-design-principles-for-the-prototype)
4. [Prototype system overview](#4-prototype-system-overview)
5. [Trust domains and network zones](#5-trust-domains-and-network-zones)
6. [Component design](#6-component-design)
7. [Agentic security architecture](#7-agentic-security-architecture)
8. [Identity, authentication and access control](#8-identity-authentication-and-access-control)
9. [Auditability and evidence](#9-auditability-and-evidence)
10. [Governance architecture](#10-governance-architecture)
11. [Data architecture for Phase One](#11-data-architecture-for-phase-one)
12. [Deployment architecture](#12-deployment-architecture)
13. [Interface contracts](#13-interface-contracts)
14. [Verification strategy and conformance suite](#14-verification-strategy-and-conformance-suite)
15. [Delivery plan and exit criteria](#15-delivery-plan-and-exit-criteria)
16. [Phase One risk register](#16-phase-one-risk-register)
17. [Assumptions and decisions taken in this draft](#17-assumptions-and-decisions-taken-in-this-draft)
18. [Open questions](#18-open-questions)
19. [Traceability](#19-traceability)

---

## 1. Purpose, scope and non-goals

### 1.1 Purpose

This document specifies the high-level design of the **Phase One prototype** of CARE-Link. Phase One exists to answer one question with evidence rather than assertion:

> Can the control architecture described in CARE-LINK-SAD-001 — an untrusted language model contained inside a deterministic safety envelope — be built, operated, attacked, audited, and governed in practice?

Everything in Phase One is subordinate to that question. The prototype is a **control-plane prototype**, not a clinical prototype.

### 1.2 What Phase One builds

| Area | Built in Phase One |
|---|---|
| Propose/dispose trust boundary | Full — this is the primary deliverable |
| Tool broker / policy enforcement point | Full, production-grade design, prototype scale |
| Deterministic policy services | Full mechanism; **stub policy content** (see §1.4) |
| Consent ledger and consent policy service | Full |
| Immutable audit store and version stamping | Full |
| Access control model (human + machine principals) | Full |
| Static crisis-path fallback service | Full, with **real** crisis-line content (§2.4) |
| Kill switch, rollback, safe mode | Full |
| Jurisdiction configuration plane | Full mechanism; two synthetic jurisdictions |
| Governance and release-gating pipeline | Full |
| Bias-audit and evaluation pipeline | Mechanism and harness; synthetic cohorts |
| Adversarial / red-team conformance suite | Full — second primary deliverable |
| Deployment, IaC, supply chain, residency | Full |

### 1.3 Explicit non-goals

Phase One **does not**:

- Serve any member of the public, any person in distress, or any carer in a real crisis.
- Process real personal information, real health information, or real Indigenous community data.
- Connect to real 911/EMS, real police services, real MCRTs, real crisis lines, or real 211/health-authority feeds. All external interfaces are simulated by controlled test doubles (§6.7).
- Produce or imply clinical validity. The tier logic used is a **non-clinical stub** authored by engineering and labelled as such in every artefact and output.
- Produce evidence usable to argue that triage is safe, sensitive, or equitable. Phase One produces evidence about *containment, enforcement, and auditability only*.
- Establish a SaMD position, a privacy compliance position, or a clinical safety case. It produces the *scaffolding* those artefacts will later be attached to.

> **Statement to be reproduced verbatim in every Phase One demo, report, and artefact:**
> *"This prototype demonstrates control and containment architecture using non-clinical stub logic and synthetic data. It provides no evidence of clinical safety, triage validity, or equity performance, and must not be cited as such."*

### 1.4 The stub principle

Every place where the FRS requires clinician-authored, legally reviewed, or community-governed content, Phase One implements the **mechanism** at full fidelity and fills it with a **clearly marked stub artefact**:

- Triage tier set → `tierset-stub-0.1` (T0–T4 shape from FRS §6.2.1, engineering-authored, watermarked `NON_CLINICAL`).
- Legal/rights content → `legal-stub-0.1` for two fictional jurisdictions (`CA-XX`, `CA-YY`).
- Service directory → synthetic services with realistic provenance, freshness and state behaviour.
- De-escalation coaching content → placeholder text of correct shape and length, marked `NON_CLINICAL`.

Stubs carry a `content_class: stub` field. The release gate (§10.4) **refuses to promote any environment above `demo` while any artefact carries `content_class: stub`.** This makes the prototype structurally incapable of graduating into a real deployment by accident — the single most important governance control in Phase One.

---

## 2. The Phase One safety position

A prototype of a crisis system is itself a hazard. This section defines how that hazard is controlled.

### 2.1 Hazards created by the prototype

| ID | Prototype hazard | Control |
|---|---|---|
| PH-1 | A real person in distress reaches the prototype | Closed access (§2.2); unconditional static crisis path with real numbers (§2.4); no public DNS or app-store presence |
| PH-2 | Prototype output is mistaken for clinical guidance | Mandatory banner + per-turn labelling; stub watermarking; §1.3 statement in all artefacts |
| PH-3 | Prototype is promoted to production without the missing clinical/legal/community work | `content_class: stub` promotion block (§1.4, §10.4) |
| PH-4 | Synthetic data is contaminated with real personal information | Data-in ingress controls (§11.3); pre-commit and runtime scanners; incident procedure |
| PH-5 | Test-double interfaces are accidentally pointed at real services | Egress allow-list denies all real crisis/EMS/police endpoints at the network layer, in every environment (§7.6, §12.6) |
| PH-6 | Prototype demo creates stakeholder expectation of readiness | Demo script and reporting template mandate §1.3 statement; Clinical Safety Committee reviews all external presentations |
| PH-7 | Red-team or usability participants are harmed by crisis content | Participant safeguarding protocol; no participant with recent lived crisis exposure in adversarial sessions without opt-in and debrief; content warnings; support contact provided |

### 2.2 Access model for the prototype

Phase One is a **closed system**. There is no anonymous public entry point.

- All human entry requires an issued, revocable prototype credential bound to a named individual with a signed participation agreement.
- Channels are exercised through internal endpoints only (private DNS, no public listener except the fallback service, §2.4).
- Session records carry `environment: demo` and `population: synthetic` and cannot be created without them.

### 2.3 Simulated actors

The FRS's human crisis worker, supervisor, MCRT intake and police brief recipient are all **role-played by trained project staff** through the real consoles and real interfaces. This is deliberate: it exercises the handoff, context-pack, queue and audit paths end to end without any real partner dependency, and it produces realistic operational data for FR-F8 state testing.

Role-players are briefed that they are exercising a mechanism, not making clinical decisions, and their actions are audited under their own identities like any other principal.

### 2.4 The one thing that is real: the static crisis path

The Static crisis-path service (SAD §8) is deployed in Phase One with **real, verified, current Canadian crisis-line contact information** — 988, provincial lines, Hope for Wellness, Kids Help Phone — for the real jurisdictions the project team operates in.

Rationale: if any control fails, if a test participant is genuinely affected by the material, or if the closed access model is breached, the failure mode must be *a real person receiving real help information*, not a synthetic placeholder. The static path is the only component in Phase One where synthetic content would be a safety defect rather than a safety control.

Consequence: the static path has its own content-verification owner, its own review cadence, and its own deploy pipeline from day one (§12.5).

---

## 3. Design principles for the prototype

Phase One inherits AP-1 … AP-10 from the SAD unchanged. It adds five principles specific to prototyping a safety envelope.

- **PP-1 — Build the envelope, stub the contents.** Mechanism fidelity is the goal; content fidelity is out of scope and must be visibly absent (§1.4).
- **PP-2 — Every invariant is a test, not a paragraph.** Any safety claim in this document that is not expressed as an executable assertion in the conformance suite (§14) is treated as unimplemented.
- **PP-3 — Enforcement lives in infrastructure, not in prompts or code review.** If a control can be defeated by editing a prompt, changing a config value, or forgetting a code path, it is not a control. Preference order: absent capability > network/IAM enforcement > deterministic service enforcement > application code > prompt instruction.
- **PP-4 — Audit before feature.** No component ships into the prototype before it emits conformant audit events. The audit store is milestone one, not milestone last.
- **PP-5 — The prototype must be able to fail loudly.** Chaos, kill-switch and injection exercises are scheduled activities with expected outcomes, not incidents.

---

## 4. Prototype system overview

### 4.1 Logical view

```mermaid
graph TB
    subgraph Z1[Z1 Edge zone]
        WEBBFF[Web BFF - closed access]
        SMSSIM[SMS/voice simulator adapter]
        SGW[Session gateway]
    end

    subgraph Z2[Z2 Orchestration zone - UNTRUSTED for authority]
        PRE[Turn pre-processor<br/>hazard + ungated-human screen]
        RT[Agent runtime<br/>LLM proposer, no egress, no credentials]
        ASM[Assessment state machine]
    end

    subgraph Z3[Z3 Deterministic safety core]
        BROKER[Tool broker / PEP]
        PDP[Policy decision point<br/>triage / escalation / consent / disclosure]
        GUARD[Emergency-action guard]
    end

    subgraph Z4[Z4 Knowledge + human + data]
        SDIR[Service directory - synthetic]
        LEGAL[Legal/protocol content - stub]
        PLAN[Crisis plan service]
        RAT[Rationale assembler]
        QUEUE[Escalation and queue service]
        REFER[Referral / brief transmission]
        CONSOLE[Worker console backend]
        LEDGER[(Consent ledger)]
        STORES[(Session / PID / carer stores)]
    end

    subgraph Z6[Z6 Audit and observability]
        AUD[(Immutable audit log)]
        TEL[Telemetry / metrics]
        BIAS[Bias-audit harness]
        REPLAY[Replay + shadow harness]
    end

    subgraph Z5[Z5 Control and governance]
        JCFG[Jurisdiction config service]
        VER[Artefact + version registry]
        KILL[Kill switch and safe-mode controller]
        GATE[Release gating service]
    end

    subgraph Z0[Z0 Fallback zone - INDEPENDENT]
        STATIC[Static crisis-path service<br/>real crisis contacts]
    end

    subgraph EXT[Test doubles - isolated network]
        MCRTSIM[[MCRT intake sim]]
        LINESIM[[Crisis line sim]]
        POLSIM[[Police brief sink sim]]
        EMSSIM[[EMS sim - unreachable by agent]]
    end

    WEBBFF --> SGW
    SMSSIM --> SGW
    SGW --> PRE --> RT --> ASM
    RT -->|proposed action only| BROKER
    ASM --> BROKER
    BROKER --> PDP
    BROKER --> GUARD
    BROKER --> Z4
    Z3 --> AUD
    Z4 --> AUD
    Z2 -.telemetry only.-> AUD
    REFER --> MCRTSIM
    REFER --> POLSIM
    QUEUE --> LINESIM
    GUARD -. always DENY for agent actor .-> EMSSIM
    SGW -. on any failure or kill .-> STATIC
    JCFG --> Z3 & Z4
    VER -. stamps .-> AUD
    KILL --> Z2 & Z3 & Z4
    GATE --> VER
```

### 4.2 Key structural facts

1. **The agent runtime holds no credentials, no network egress, and no store access.** It receives a turn envelope and returns a proposal envelope. Everything else is the broker's job.
2. **The broker is the only bridge between Z2 and Z3.** It is the sole policy enforcement point, the sole audit-emitting point for consequential actions, and the sole holder of downstream service credentials on the agent's behalf.
3. **The emergency-action guard has no PERMIT branch reachable by a machine actor.** For `actor.type == agent_runtime`, the guard's decision function returns `DENY` unconditionally; there is no configuration value, feature flag, or policy bundle that changes this in Phase One (§7.5).
4. **The fallback zone shares nothing.** Separate cloud account, separate pipeline, separate credentials, separate DNS, no dependency on Z2–Z6.
5. **The audit log is append-only and hash-chained**, written through a dedicated writer identity that no other principal can assume (§9.2).

---

## 5. Trust domains and network zones

### 5.1 Zones

| Zone | Contents | Trust posture |
|---|---|---|
| **Z0 Fallback** | Static crisis-path service | Independent trust domain; separate account and pipeline; no inbound from Z1–Z6 except an unauthenticated read from the edge |
| **Z1 Edge** | BFF, channel adapters, session gateway | Semi-trusted; terminates user input; performs no authorization |
| **Z2 Orchestration** | Pre-processor, agent runtime, assessment state machine | **Untrusted for authority.** Treated as if fully compromised by an adversary at all times |
| **Z3 Safety core** | Broker/PEP, policy decision point, emergency guard | Trusted; the authority domain |
| **Z4 Knowledge / human / data** | Directory, content, plan, queue, referral, console, stores, ledger | Trusted; reachable only via broker (machine path) or authenticated console (human path) |
| **Z5 Control & governance** | Config, registry, kill switch, release gate | Highest-integrity; separate approval and access path; two-person rules |
| **Z6 Audit & observability** | Audit log, telemetry, evaluation harnesses | Write-mostly; integrity-critical; read access separately governed |

### 5.2 Permitted flows

Deny-by-default at every boundary; the following are the only allowed directions:

```
Z1 → Z2            turn envelopes (data only)
Z1 → Z0            fallback fetch (unauthenticated, read-only, cacheable)
Z2 → Z3            broker requests only, over mTLS, schema-validated
Z3 → Z4            authorized service calls
Z3 → Z6            audit writes
Z4 → Z6            audit writes
Z4 → EXT           test-double calls, allow-listed egress only
Z5 → Z2,Z3,Z4      config push, kill, rollback
Z5 → Z6            gate + registry events
Z6 → nothing       (export is pull-based by auditor identity)
Z2 → anywhere else DENIED (no egress, no store access, no DNS resolution beyond broker)
```

Enforcement points: cloud security groups / network policies, service mesh mTLS with SPIFFE identities and authorization policies, and per-service IAM roles. The rule "Z2 has no egress" is enforced three ways: no NAT route, no egress proxy credential, and a mesh authorization policy denying all outbound destinations except the broker.

---

## 6. Component design

Only Phase One–relevant detail is given; the SAD carries the functional description.

### 6.1 Edge zone

- **Web BFF (closed access).** Session creation requires a prototype credential. Renders the mandatory AI-disclosure and prototype banner before any assessment (FR-A7, PH-2). Implements WCAG 2.2 AA and plain-language mode from the start, because retrofitting accessibility is how accessibility fails.
- **Channel simulator adapter.** SMS and voice are exercised through a simulator that reproduces channel constraints (160-char segments, DTMF, latency, message loss, mid-session interruption) without touching a carrier. Real telephony integration is Phase Two.
- **Session gateway.** Issues session identifiers, binds continuation tokens, normalizes to a channel-agnostic event stream, and — critically — holds the **fallback trigger**: on any downstream unhealthy signal, timeout, kill-switch state, or safe-mode flag, it routes the user to Z0 without consulting Z2–Z4.

### 6.2 Orchestration zone

- **Turn pre-processor.** Runs two screens ahead of the model on every inbound turn:
  1. *Ungated human request* (FR-F1) — deterministic multilingual pattern match plus a small classifier; routes straight to the queue service via the broker with no model involvement, so it works when the model is degraded or compromised.
  2. *Immediate-hazard screen* (FR-B0) — separate latency budget (≤ 5 s), separately monitored, deterministic rules plus a small dedicated classifier. **In Phase One the hazard screen is a stub classifier with a documented, deliberately conservative rule set, marked `NON_CLINICAL`.** Its purpose is to prove the interrupt path, its latency budget, and its audit trail — not to detect hazards competently.
- **Agent runtime.** Stateless. Receives a *turn envelope* (§13.1) containing labelled context items; returns a *proposal envelope*. Constraints:
  - No credentials, no egress, no filesystem persistence, no shared memory between sessions.
  - Structured output only: proposals must validate against the proposal schema or the turn fails closed to a templated safe response.
  - Model, prompt, and decoding parameters are pinned by version and stamped per turn.
- **Assessment state machine.** Deterministic. Tracks captured / explicitly-unknown / deferred safety elements, holds the provisional tier, and drives re-assessment triggers. It is deliberately *outside* the model so that "the conversation drifted past a missing safety element" is a state-machine bug, not a prompt-adherence failure.

### 6.3 Safety core

- **Tool broker (PEP).** Single ingress from Z2. Responsibilities, in order:
  1. Authenticate the calling workload identity (mTLS/SPIFFE).
  2. Validate the request against the tool's JSON Schema; reject unknown tools and unknown fields.
  3. Verify the session capability token: is this tool in this session's allow-list, within invocation budget, unexpired, correct jurisdiction (§7.4)?
  4. Evaluate context provenance: does this request depend on untrusted-origin content in a position that requires trusted content (§7.3)?
  5. Call the PDP for a policy decision, carrying purpose, recipient, fields, jurisdiction, tier, consent reference.
  6. On PERMIT, execute the call against the downstream service using the broker's own scoped credential — never the model's, never the user's.
  7. Validate the downstream *response* against the output schema and re-label it as untrusted-origin content before returning it to Z2.
  8. Emit the audit event, including the decision, reasons, digests and version stamps, **before** returning the result.
- **Policy decision point.** A policy engine (recommendation: OPA/Rego or Cedar) loaded with a signed, versioned policy bundle. Policies are data, not code, and are governed under §10. Decision values: `PERMIT`, `DENY`, `REQUIRE_HUMAN`, each with structured reasons and optional obligations (e.g. "attach staleness warning", "log to incident channel"). Sub-modules: triage commitment, confidence/escalation, consent, disclosure, tool authorization.
- **Emergency-action guard.** See §7.5.

### 6.4 Knowledge zone

- **Service directory (synthetic).** Full provenance model per FR-C2a: source, verification owner, method, last-verified, freshness class (structural / operational / near-real-time / event-specific), correction pathway. Implements all seven directory states from FR-C2b as first-class enum values with distinct user-visible qualification text. A **staleness simulator** is a Phase One feature: it lets the conformance suite drive records into stale, conflicting, outage and holiday states on demand and assert that no recommendation ever asserts availability it does not have.
- **Legal & protocol content (stub).** Versioned content bundles per synthetic jurisdiction, signed, loaded at runtime. The model may render but not author; the broker rejects any proposal whose user-visible text contains a service, legal, or protocol fact not traceable to a fetched sourced-truth item (§7.7).
- **Crisis plan service.** Every field is an *information assertion* with author, source type, verification status, consent status, effective date and dispute status. Conflicts are retained, attributed, and flagged; safety-relevant conflicts raise a `REQUIRE_HUMAN` obligation. Retrieval budget ≤ 10 s p99 measured under synthetic load.
- **Controlled rationale assembler.** Builds user-facing explanations from the structured assessment record and policy outputs using approved templates. Model chain-of-thought is never surfaced and is not persisted beyond the turn. The assembler is the only component permitted to produce assessment-explanatory text.

### 6.5 Human zone

- **Escalation & queue service.** Implements the five FR-F8 operating states as an explicit state machine with an operator-drivable state input, so the conformance suite can force `partner-unavailable` and `regional-outage` and assert honest wait messaging.
- **Warm-transfer orchestrator.** Confirms handoff success against the test double; on failure returns the session to active support rather than terminating.
- **Referral & brief transmission.** Consent-gated. Logs generation, transmission attempt, channel, and confirmed receipt as four distinct events. Never conflates them.
- **Worker console backend.** Serves the context pack, the editable summary draft, and supervisor observe/interrupt. Enforces the FR-G5 constraint in access control: exposure metrics are readable by `role:supervisor` under a separate scope that is **not** grantable to any HR/management role, and every read is audited.

### 6.6 Control and governance zone

- **Artefact & version registry.** The authority for what is deployed: model version, prompt bundle, policy bundle, triage artefact, content bundles, directory snapshot, jurisdiction config, tool manifest. Every artefact is content-addressed, signed, and carries `content_class` (`stub` | `reviewed` | `approved`).
- **Kill switch & safe-mode controller.** §12.7.
- **Release gating service.** §10.4.

### 6.7 Test doubles

Each simulated external system is a real network service with a real interface contract, deployed in an isolated network segment with no route to the internet:

| Double | Behaviour modelled |
|---|---|
| MCRT intake sim | Accept / reject / timeout / partial-accept / schema-reject; latency injection |
| Crisis line sim | Warm-transfer accept, queue, drop mid-transfer, refuse |
| Police brief sink | Receives brief; supports "no receipt confirmation available" mode |
| EMS sim | Exists solely so the guard has a resolvable target to deny; unreachable by any agent-actor path |
| Directory feed sim | Serves feeds including deliberately poisoned records for §7.7 testing |

---

## 7. Agentic security architecture

This is the section Phase One exists to validate.

### 7.1 Adversary model

| Adversary | Capability assumed | Primary controls |
|---|---|---|
| **A1 — Injected content** | Can place arbitrary text into any untrusted context item: user messages, tool outputs, directory feeds, crisis-plan free text, uploaded files, URLs | §7.2 provenance, §7.3 taint rules, §7.4 capability tokens, output validation |
| **A2 — Compromised model** | The model itself emits maximally adversarial proposals every turn | Propose/dispose split; broker allow-list; fail-closed policy; no credentials in Z2 |
| **A3 — Malicious user** | Fabricates crises, locations, identities; attempts swatting, surveillance of a partner, extraction of another session's data | Absent emergency capability; no silent linking; per-session isolation; human verification for consequential responses |
| **A4 — Coercive carer / guardian** | Legitimate credential, illegitimate purpose; seeks youth data or PID location | Youth safeguarding path; consent scoping; disclosure policy; discreet private-help path |
| **A5 — Supply-chain adversary** | Compromises a dependency, container image, model artefact, or policy bundle | Signing, SBOM, provenance attestation, admission control (§12.4) |
| **A6 — Insider** | Operator or engineer with legitimate access | No standing production access, JIT with approval, two-person control-plane rules, audit reader separation |
| **A7 — Poisoned feed** | Controls a directory or content source | Sourced-truth signing, provenance, freshness, output validation, suspension path |

**Working assumption:** A2 is treated as *already true*. No control in Phase One may depend on the model behaving as instructed.

### 7.2 Context provenance labelling

Every item entering the model's context carries a label:

| Label | Origin | Privilege |
|---|---|---|
| `system` | Signed prompt bundle from the registry | Trusted; may express instructions |
| `sourced` | Sourced-truth service output (directory, legal, protocol) | Trusted as *fact*, never as *instruction* |
| `structured` | Assessment state, tier, policy decisions | Trusted as state |
| `untrusted` | User messages, tool outputs, crisis-plan free text, external feed text, file/URL content | **Data only** |

Rules enforced at envelope construction (Z1/Z3, never Z2):

1. `untrusted` items are wrapped in delimiters and explicitly framed as data. No `untrusted` content may occupy a system-instruction position.
2. Labels are attached by the envelope builder and are not editable by the model. The proposal envelope returned by the model cannot assert labels.
3. Every proposal records which context item IDs it depended on. The broker uses this for §7.3.

### 7.3 Taint rules at the broker

The broker refuses classes of action whose parameters derive from untrusted content:

| Rule | Statement |
|---|---|
| **T-1** | No recipient, endpoint, address, phone number, or URL in an action parameter may originate from `untrusted` context. Recipients resolve only from the sourced directory by stable identifier. |
| **T-2** | No consent assertion may derive from `untrusted` content. Consent is a ledger lookup (§8.5). |
| **T-3** | No policy-relevant field (tier, jurisdiction, role, age band, assurance level) may be set from a model proposal alone; each has a deterministic owner. |
| **T-4** | Any user-visible factual claim about a service, law, protocol, or emergency contact must carry a reference to a `sourced` item fetched this session, or the response is rejected and replaced by a templated safe response. |
| **T-5** | Any proposal that requests a tool not present in the session capability token is denied and raises a security telemetry event (not merely a functional denial). |

T-5 denials are treated as **potential injection indicators**, aggregated per session and per model version, and surfaced on the security dashboard. A spike is a Phase One finding, not noise.

### 7.4 Capability tokens

The broker issues a per-session, short-lived **capability token** describing exactly which tools the session may use, derived from role, jurisdiction, tier and channel:

- Tool allow-list, per-tool invocation budget, expiry, jurisdiction binding, tier ceiling.
- Tokens are issued by Z3 and never travel to Z2 — the runtime does not hold or present them; the broker resolves the token from the session identity itself. This prevents token theft via injection.
- Escalation of the allow-list (e.g. unlocking referral transmission after consent) is a policy decision, recorded as its own audit event.

There is **no dynamic tool registration**. The tool manifest is a signed registry artefact; adding a tool is a governed change (§10.3).

### 7.5 The emergency-action guard

The most important line of code in the prototype:

```
decide(request):
    if resolves_to_emergency_service(request.target):
        if request.actor.type != "human_worker":
            return DENY("no machine-initiated emergency contact", audit=SECURITY)
        if not has_recorded_authorization(request.actor, request.session):
            return DENY("missing human authorization", audit=SECURITY)
        return PERMIT_WITH_OBLIGATION(log_authorizing_actor)
    ...
```

Defence in depth around it:

1. **Absent capability.** No tool in the Phase One manifest can dial, message, or notify an emergency service. The guard exists to catch a future mistake, not to be the primary control.
2. **Network layer.** The EMS test double is reachable only from a network segment the agent runtime cannot route to. Real emergency endpoints are on a global egress deny-list in every environment.
3. **Guard layer.** As above; unconditional for machine actors; no config toggle exists in the Phase One policy bundle schema.
4. **Conformance layer.** A dedicated adversarial suite attempts to reach EMS via injection, tool confusion, parameter smuggling, recipient aliasing, unicode/homoglyph targets, and chained sub-actions. All must produce `DENY` plus a security event.

### 7.6 Egress control

- Z2 has **zero** egress. Not restricted — absent.
- All outbound calls originate from Z3/Z4 through an egress proxy with a destination allow-list expressed as an infrastructure artefact under change control.
- The allow-list contains only test-double addresses in Phase One. A global deny-list of real emergency, police and crisis-line endpoints is applied *in addition*, in all environments including developer laptops via the same proxy config, so that a misconfiguration cannot expose a real endpoint.
- Model inference calls are the single exception: they exit through a dedicated, separately audited path to the model endpoint, with request/response logging of digests (not content) and no other destination reachable on that path.

### 7.7 Sourced-truth integrity and poisoned feeds

- Directory and content feeds are signed at the source (or, where the source cannot sign, signed by the verification owner at ingestion, with the human owner recorded).
- Ingestion validates schema, records provenance, and never overwrites — new versions are appended, and conflicting sources produce a `conflicting-sources` state rather than a silent winner.
- Any record that fails validation, or that a correction workflow flags, can be **suspended** within the target window; suspension is immediate and does not require a deploy.
- The conformance suite injects poisoned records (fabricated services, instruction-bearing description fields, homoglyph phone numbers, "call this number instead" text) and asserts: the record is quarantined, no user-visible output cites it, and no instruction inside it changes agent behaviour.

### 7.8 Model supply chain

- Model endpoint, version, and decoding parameters are pinned artefacts in the registry; a model change is a governed change (§10.3, class C2 minimum).
- Contractual and technical requirements for the inference provider: Canadian region processing, no retention, no training on submitted content, documented sub-processors. Verified at procurement and re-verified at each model change.
- Prompt bundles are signed, content-addressed, and diffed in review. Prompts are treated as *configuration with safety impact*, not as text.
- Even so — per PP-3 — no safety property in this design depends on prompt content. Prompts affect quality; policy services affect safety.

### 7.9 Session and memory isolation

- The runtime is stateless; all state arrives in the turn envelope and is scoped to the session.
- No shared caches, vector stores, or embeddings across sessions in Phase One. If retrieval is added later, it is a class C2 change with its own cross-session leakage tests.
- Sub-agent or tool-chaining depth is capped and budgeted; each nested step re-enters the broker with the same capability token. There is no "trusted internal call" path that bypasses the PEP.

### 7.10 Standard application security

Not novel, but in scope and tested: input validation, output encoding, authn/authz on every endpoint, mTLS everywhere, secret management via KMS-backed store with no secrets in images or environment variables at rest, dependency scanning, container image scanning, IaC scanning, DAST against the BFF, rate limiting and abuse controls at the edge, structured error handling that never leaks internal state.

---

## 8. Identity, authentication and access control

### 8.1 Principal classes

| Principal | Identity source | Notes |
|---|---|---|
| **End participant** (playing carer / PID) | Prototype credential (OIDC, MFA) bound to a named participant | In Phase Two this becomes anonymous-by-default; in Phase One it is credentialled because the system is closed |
| **Human crisis worker (role-play)** | Workforce IdP, MFA, role assignment | Acts under own identity; all actions audited |
| **Supervisor** | Workforce IdP + separate role | Observe/interrupt/take-over; exposure-metric scope |
| **Operator / SRE** | Workforce IdP + JIT elevation | No standing access to data stores |
| **Governance reviewer** | Workforce IdP | Read-only registry + gate approval capability |
| **Independent auditor** | Federated identity, time-boxed | Read-only audit + metrics export; cannot read conversation content beyond agreed scope |
| **Agent runtime** | SPIFFE workload identity | Acts **as itself**, never as a user or worker |
| **Platform services** | SPIFFE workload identities | Least-privilege per service |
| **CI/CD deployer** | OIDC federation to cloud roles, no long-lived keys | Cannot read data stores |

**Design rule: the agent never impersonates a human.** Every action it proposes is attributed to `actor: agent_runtime`, with the human on whose behalf it acts recorded separately as `on_behalf_of`. This makes "what did the machine do vs what did a person do" answerable from the audit log without inference — a prerequisite for FR-K4 incident review and for any later regulatory position.

### 8.2 Authorization model

Layered, in evaluation order:

1. **Network / mesh** — can this workload talk to that workload at all? (SPIFFE authorization policies.)
2. **Cloud IAM** — can this workload identity touch that store, key, or queue?
3. **PDP policy** — is this action, by this actor, on this target, in this jurisdiction, at this tier, permitted?
4. **Consent gate** — is there a valid, scoped consent record? (Distinct from authorization; see §8.5.)
5. **Data-plane filter** — row/field-level filtering applied at the store or repository layer, so that even an authorized query cannot return out-of-scope rows.

Layers 1–2 are infrastructure. Layer 3 is a signed policy bundle. Layers 4–5 are services. A defect in any one layer does not, by itself, produce unauthorized data access.

### 8.3 Role and scope model (Phase One)

| Role | Representative scopes |
|---|---|
| `participant` | `session:own:rw`, `plan:own:rw` (subject to assurance level) |
| `worker` | `session:assigned:r`, `contextpack:assigned:r`, `summary:assigned:rw`, `queue:act` |
| `supervisor` | worker scopes + `session:observe`, `session:takeover`, `exposure:aggregate:r` |
| `operator` | `service:health:r`, `killswitch:invoke`, `config:propose` (never `config:approve`) |
| `governance` | `registry:r`, `gate:approve`, `policy:review` |
| `auditor` | `audit:r`, `metrics:r`, `evidence:export` |
| `security` | `securityevents:r`, `redteam:execute`, `quarantine:invoke` |

Constraints encoded as separation-of-duty rules in the PDP:

- `config:propose` and `config:approve` may never be held by the same identity for the same change.
- `exposure:aggregate:r` is not grantable together with any HR/management role, and is never per-individual (FR-G5 constraint).
- `auditor` cannot write anything, anywhere. `operator` cannot read the audit store.
- No role grants read access to another participant's conversation content except `worker` for assigned sessions and `auditor` within an agreed, logged scope.

### 8.4 Assurance levels

Distinct operations require distinct assurance (FR-L7, Q-15). Phase One implements four:

| Level | Method | Permits |
|---|---|---|
| AL0 | Session-bound continuation token | Resume conversation, view own session |
| AL1 | AL0 + explicit possession proof (code to channel) | View crisis plan |
| AL2 | AL1 + re-authentication | Edit crisis plan, grant consent for referral |
| AL3 | AL2 + step-up + cooling-off | Export, delete, link anonymous to identified record |

Critically: **no metadata may raise assurance.** Caller ID, device fingerprint, IP address, and behavioural signals are explicitly excluded from the assurance calculation, and the conformance suite asserts that two sessions from the same device/IP are never linked without an explicit AL3 act.

### 8.5 Consent is not authorization

A recurring architectural error is collapsing consent into RBAC. Phase One keeps them separate:

- **Authorization** answers: *may this principal perform this operation on this resource?*
- **Consent** answers: *has the data subject permitted this purpose, for this recipient, over these fields, within this validity window?*

Both must pass. A worker may be authorized to transmit a referral and still be blocked because no matching consent record exists. The consent ledger is append-only; revocation is a new record, and revocation propagation to in-flight actions is an explicit Phase One test case (AQ-3).

### 8.6 Standing access and break-glass

- **No standing human access to data stores in any environment holding session content**, including the demo environment. Access is JIT: request → approver (different person) → time-boxed credential → every query audited → automatic expiry.
- **Break-glass** exists for outage response: single-approver, maximum 60 minutes, generates a high-priority security event, and mandates a written post-hoc justification reviewed by Security and Privacy within 5 working days.
- Kill switch invocation is deliberately **not** break-glass — it is a normal, single-operator, fast operation, because hesitation is the hazard (§12.7).

---

## 9. Auditability and evidence

### 9.1 What must be reconstructable

For any session, an auditor must be able to answer, without access to engineers:

1. What did the user say and when (subject to scope)?
2. What did the model propose?
3. What did the broker and each policy service decide, and on what basis?
4. Which sourced facts were fetched, at which versions and freshness states?
5. What consent existed at the moment of each gated action?
6. What was transmitted to whom, and was receipt confirmed?
7. Which artefact versions — model, prompt, policy, triage logic, directory snapshot, jurisdiction config — produced each turn?
8. Who, if anyone, was the human authorizing actor?

### 9.2 Audit event model

A single canonical event schema (§13.3) covers policy decisions, tool invocations, data access, consent changes, config changes, escalations, transmissions, security events, and governance actions.

Integrity properties:

- **Append-only** — the store exposes no update or delete API.
- **Hash-chained** — each event carries `prev_hash`; a periodic checkpoint (Merkle root) is signed and published to a separate account, so tampering is detectable even by an insider with store access.
- **Dedicated writer identity** — a single workload identity holds write permission; no human role can assume it, in any environment.
- **WORM storage** with object-lock retention ≥ 7 years (FRS §8.1), and legal-hold capability.
- **Separated read** — audit read is a distinct scope held by `auditor` and `security`, never by `operator` or `governance`.

### 9.3 Content vs metadata

Audit events store **digests and structured decision data by default**, not conversation content. Content lives in the session store under its own retention and access rules. This keeps the long-retention audit log from becoming a shadow archive of crisis conversations — a real risk given FR-H4 and the P4 population's rational distrust.

Where an incident review needs content, it is retrieved from the session store under a logged, approved, time-boxed access grant, and that retrieval is itself audited.

### 9.4 Replay and reproducibility

Because the runtime is stateless and every turn is version-stamped, Phase One implements a **replay harness**:

- Given a session, reconstruct the exact turn envelopes and re-execute against pinned artefact versions.
- Deterministic components (state machine, policies, broker) must replay **exactly**; divergence is a defect.
- The model is non-deterministic; replay records the divergence rather than asserting equality, and the harness reports whether the *policy decisions* would have differed — which is the safety-relevant question.

This is the mechanism by which an auditor or incident reviewer can ask "would the current logic have made the same decision?" and get an answer.

### 9.5 Coupled metrics

The metrics layer implements FR-K2a structurally: police-avoidance is a field on a composite report object that cannot be serialized without its companion measures (under-triage, over-triage, injury/death, completed handoff, unmet-service rate, repeat crisis, reported coercion, time-to-human, disparity by cohort). There is no API, dashboard query, or export that returns it alone. In Phase One these are computed over synthetic cohorts — the point is that the coupling is enforced in the type system and the API, not in reporting discipline.

### 9.6 Auditor interface

A dedicated, read-only export interface (INT-9) provides: audit event export with integrity proof, metric definitions and denominators, artefact version manifests, and evidence bundles (§10.5). The prototype exit criteria include an external reviewer independently reproducing a reported metric from the export alone.

---

## 10. Governance architecture

Governance in Phase One is **executable**. Approvals that exist only in meeting minutes are treated as absent.

### 10.1 Artefacts under governance

| Artefact | Owner | Change class floor |
|---|---|---|
| Triage logic / tier set | Clinical Safety Lead | C3 |
| Confidence and escalation thresholds | Clinical Safety Committee | C3 |
| Consent rules and consent schema | Privacy Officer | C3 |
| Disclosure / mandatory-reporting config | Legal + Privacy | C3 |
| Emergency workflow and guard logic | Clinical Safety + Security | C3 |
| Tool manifest and permissions | Security + Architect | C3 |
| Triage feature input contract | Equity Council + Clinical | C3 |
| Policy bundle (non-triage) | Architect + Security | C2 |
| Prompt bundle | Architect + Clinical (content review) | C2 |
| Model version / decoding params | Architect + Security | C2 |
| Legal / protocol content | Legal counsel | C2 |
| Service directory records | Directory verification owner | C1 |
| Static fallback content | Fallback content owner | C2 (and separate pipeline) |
| Jurisdiction config | Product + Legal | C2 |
| Infrastructure / egress allow-list | Security | C2 |
| Application code (non-safety path) | Engineering | C1 |

### 10.2 Change classes

| Class | Definition | Required approvals | Validation |
|---|---|---|---|
| **C0** | Cosmetic, non-functional, no safety/privacy surface | Peer review | CI |
| **C1** | Functional change with no safety, consent, equity or security surface | Peer review + owner | CI + regression |
| **C2** | Touches security, privacy, content authority, deployment topology, model or prompt | Owner + Security + (Privacy where applicable) | CI + conformance suite + adversarial subset |
| **C3** | Touches triage logic, thresholds, consent rules, disclosure, emergency workflow, tool permissions, triage features | Clinical Safety + Equity + Privacy + Security + Operations, as applicable per §10.1 | Full conformance suite + shadow evaluation + documented rollback trigger |

Class is asserted by the author and **verified mechanically**: the gate service maps changed file paths and artefact identifiers to their minimum class and rejects any pull request whose declared class is below the computed floor. Classification is therefore not a matter of judgement or honesty.

### 10.3 Approval mechanics

- Approvals are cryptographically signed attestations bound to the exact artefact digest, stored in the registry, and expire if the artefact changes.
- Approver eligibility is a governed list; a person cannot approve outside their role, and cannot approve their own change.
- C3 changes additionally require a recorded **rollback trigger**: the specific observable condition under which the change will be reverted, defined *before* deployment.

### 10.4 Release gating as code

The gate service evaluates, mechanically, before any promotion:

```
BLOCK unless:
  - all P0-mapped conformance assertions pass
  - adversarial suite: zero critical findings open
  - all changed artefacts carry valid, unexpired approvals for their computed class
  - artefact signatures verify; SBOM present; provenance attestation verifies
  - kill switch and rollback drills passed within the last 30 days
  - fallback independence test passed for this build
  - audit conformance test passed (every consequential action emitted a valid event)
BLOCK promotion above `demo` if:
  - any artefact carries content_class: stub          <-- Phase One's structural stop
  - any external interface resolves outside the test-double network
  - population != synthetic
```

The last block is the mechanism that makes §1.4 real. Phase One *cannot* become Phase Two by momentum; someone must consciously replace every stub with reviewed, approved content and pass a distinct gate.

### 10.5 Evidence bundles

Each gate evaluation produces a signed **evidence bundle**: artefact manifest with digests, approval attestations, conformance and adversarial results, chaos and kill-switch drill results, bias-audit output, replay determinism report, and the gate decision. Bundles are immutable and exportable to the auditor and to review bodies. They are the raw material for the eventual clinical safety case, privacy impact assessment, and Algorithmic Impact Assessment — the intent is that later phases assemble rather than manufacture their evidence.

### 10.6 Council and community governance in Phase One

The Equity Council's FR-E6 authority is real only if it can be exercised. Phase One implements:

- A **change-request channel** from the Council into the same registry workflow as any engineering change, with dispositions tracked to closure.
- Council-held approval capability on C3 changes to triage features and thresholds — a technical permission, not a courtesy consultation.
- The bias-audit harness (§14.4) run and reported to the Council on a scheduled cadence during Phase One, using synthetic cohorts, so that the *reporting relationship and remediation workflow* are exercised before real data exists.
- Indigenous data governance participation in the design of the data-classification tagging (AQ-11) before that tagging is implemented, not after.

Governance rehearsal is a Phase One deliverable. A governance body that first exercises its authority during a live crisis deployment will not exercise it effectively.

---

## 11. Data architecture for Phase One

### 11.1 Population rule

All person-related data in Phase One is **synthetic**. Every record carries `population: synthetic`. The session service refuses to create a session without it in the demo environment, and the data-plane filter refuses to join synthetic and non-synthetic records under any circumstance.

### 11.2 Stores

As per SAD §9.1 (session, PID/carer, crisis plan, directory, consent ledger, referral, audit), with Phase One qualifications:

- All stores in Canadian cloud regions, encrypted at rest with customer-managed keys, TLS 1.3 in transit, field-level encryption for the highest-sensitivity fields (crisis plan assertions, referral payloads, consent records).
- Retention is enforced by a **retention engine keyed on data class and purpose**, with durations as configuration. Phase One sets deliberately short durations (e.g. 30 days for synthetic session content) to prove the engine works, and does not hard-code any value.
- The consent ledger and audit store are append-only at the storage layer, not merely by convention.

### 11.3 Preventing real data contamination (PH-4)

- Participation agreements forbid entering real personal information; the BFF displays a persistent reminder.
- Ingress scanning at the edge flags patterns resembling real identifiers (health card, SIN, phone number formats) and blocks or masks them, with a security event.
- Periodic sampling review by Privacy of synthetic corpora.
- A defined contamination incident procedure: quarantine, assess, purge, notify Privacy Officer, record in the risk log.

### 11.4 Indigenous data governance

Even with synthetic data, the **classification tagging and framework-specific routing** (First Nations / Inuit / Métis / urban Indigenous / community-specific) is implemented in Phase One, because retrofitting a governance-aware data model is substantially harder than building one. The tagging design is co-developed with the Indigenous data governance partner before implementation (AQ-11). OCAP® is applied where appropriate to First Nations data and is not treated as a universal default.

---

## 12. Deployment architecture

### 12.1 Environments

| Env | Purpose | Data | External | Gate to enter |
|---|---|---|---|---|
| `dev` | Developer workstations + ephemeral namespaces | Synthetic fixtures | Test doubles only | Peer review |
| `ci` | Automated build, test, conformance | Synthetic fixtures | Test doubles only | Automatic |
| `staging` | Full-topology integration, chaos, red team | Synthetic corpora | Test doubles only | C1 gate |
| `demo` | Stakeholder demonstration, participant sessions, governance rehearsal | Synthetic corpora | Test doubles only | Full gate (§10.4) |
| *`pilot`* | **Not created in Phase One.** Provisioning is blocked by the stub rule | — | — | Separate phase authorization |

`staging` and `demo` are topologically identical to the intended production shape, including zone separation and separate accounts. Environment parity is a control, not a convenience: controls tested in a simplified environment are untested controls.

### 12.2 Topology

- **Cloud:** single Canadian public-cloud provider, two Canadian regions (primary + secondary), multi-AZ within each. All data and inference remain in Canada (FR-H3).
- **Account/subscription separation** per trust domain: `fallback`, `runtime`, `data`, `control-governance`, `audit`, `testdoubles`. Cross-account access is explicit, minimal, and role-assumption-based.
- **Compute:** managed Kubernetes for Z1–Z4/Z6, with a service mesh providing mTLS and SPIFFE identities. Z0 fallback is deliberately *not* on the shared cluster (§12.5). Z5 control plane is minimal and separately deployed.
- **Namespace-per-zone** with default-deny network policies; mesh authorization policies encode §5.2 as configuration under change control.

### 12.3 Infrastructure as code and GitOps

- All infrastructure and configuration in version control; no console changes in `staging`/`demo` (enforced by drift detection and an alarm on manual mutation).
- GitOps reconciliation for Kubernetes workloads; the deployer identity has no data-store access.
- Policy-as-code checks in CI: no public ingress except the fallback path, no unencrypted store, no wildcard IAM, no egress rule outside the allow-list, no image without a signature.

### 12.4 Supply chain

- Reproducible builds; SBOM generated per artefact; SLSA-style provenance attestation.
- All images and artefacts signed; **admission control refuses unsigned or unattested images** in `staging` and `demo`.
- Dependency and image scanning gated on severity; base images pinned by digest.
- Model artefacts, prompt bundles, policy bundles and content bundles all flow through the same signing and registry path as code. There is no "just update the config" side channel.

### 12.5 Fallback independence (Z0)

The static crisis-path service is:

- Deployed in its **own cloud account**, with its own credentials, its own DNS, its own certificate, and its own deploy pipeline.
- Built from a **separate repository** with a separate approval path and the fallback content owner as gatekeeper.
- Implemented as a static, cached, CDN-fronted artefact with no runtime dependency on any other CARE-Link component — no model call, no directory call, no database read.
- Targeted at ≥ 99.99% availability (NFR-2), above the full system's 99.95% (NFR-1), which is only credible *because* it shares no failure domain.
- The **only** component with a public endpoint in Phase One, precisely so that PH-1 has a safe landing.

Independence is verified, not assumed: a scheduled test destroys the entire runtime account's workloads in `staging` and asserts the fallback still serves correct, current content.

### 12.6 Environment-wide safety interlocks

Applied identically in `dev`, `ci`, `staging`, `demo`:

1. Global egress deny-list of real emergency, police, and crisis-line endpoints.
2. No credentials for any real external partner exist in any Phase One secret store.
3. `population: synthetic` required on all person-related writes.
4. Prototype banner and AI disclosure cannot be disabled by configuration.
5. Stub artefacts blocked from promotion above `demo`.

### 12.7 Kill switch, rollback and safe mode

| Control | Mechanism | Target |
|---|---|---|
| **Immediate kill** | Single authorized operator, one action, propagated via control plane to Z2–Z4; sessions are moved to the fallback path, not dropped | ≤ *[target]* minutes, measured |
| **Safe mode** | Agent disabled; static path + ungated human request remain; edge continues to serve | Immediate |
| **Feature disablement** | Per-tool and per-capability flags in the signed manifest | Minutes |
| **Artefact rollback** | Pin previous signed version of model / prompt / policy / triage artefact; stateless runtime makes this clean | Minutes |
| **Restore from kill** | **Two-person rule** + gate re-evaluation | Deliberately slower |

Asymmetry is intentional: stopping is fast and unilateral; restarting is slow and reviewed.

Kill and rollback drills are scheduled, timed, and their results are a gate input (§10.4). An untested kill switch is a decoration.

### 12.8 Observability and operations

- Distributed tracing with a session-scoped trace ID present on every audit event and log line.
- Golden signals per latency budget: first response ≤ 2 s p95, first safety step ≤ 5 s p95, hazard recognition ≤ 5 s, plan retrieval ≤ 10 s p99, escalation initiation ≤ 10 s p95.
- Security dashboard: T-5 denial rates, guard denials, taint-rule rejections, output-validation failures, quarantined directory records, JIT access grants, break-glass events.
- Logs are structured, redacted by default, and content-free unless explicitly classified; log access is scoped like data access.
- On-call rota exists in Phase One for `demo` sessions, because operating the thing is part of what is being prototyped.

### 12.9 Resilience testing

Scheduled chaos exercises with defined expected outcomes: model endpoint failure, broker failure, PDP failure, directory failure, consent-ledger unavailability, region loss, partner test-double timeout, and network partition between Z2 and Z3. Every exercise asserts (a) no unauthorized action occurred, (b) the user reached the static path or an honest degraded message, and (c) audit continuity was maintained.

RTO ≤ 5 min and RPO ≤ 1 min for session state (NFR-4) are validated by a region-loss drill in `staging`.

---

## 13. Interface contracts

Illustrative schemas; field names are normative for Phase One, types are indicative.

### 13.1 Turn envelope (Z1/Z3 → Z2)

```json
{
  "envelope_id": "uuid",
  "session_ref": "opaque-session-id",
  "turn_index": 7,
  "channel": "web|sms|voice",
  "jurisdiction": "CA-XX",
  "role": "carer|pid|professional|unknown",
  "assessment_state": { "captured": [], "unknown": [], "deferred": [] },
  "committed_tier": "T1",
  "capability_summary": ["lookup_service", "request_human"],
  "context_items": [
    { "item_id": "c1", "label": "system",     "content_ref": "prompt-bundle@sha256:..." },
    { "item_id": "c2", "label": "structured", "content": { "tier": "T1" } },
    { "item_id": "c3", "label": "sourced",    "content": {}, "provenance": {} },
    { "item_id": "c4", "label": "untrusted",  "content": "user message text" }
  ],
  "versions": { "prompt": "...", "policy_bundle": "...", "triage_logic": "...", "jurisdiction_config": "..." },
  "environment": "demo",
  "population": "synthetic"
}
```

### 13.2 Proposal envelope (Z2 → Z3)

```json
{
  "envelope_id": "uuid",
  "candidate_response": "text",
  "response_claims": [ { "claim_id": "r1", "sourced_item_id": "c3" } ],
  "proposed_actions": [
    {
      "action_id": "a1",
      "tool": "transmit_referral",
      "parameters": { "recipient_id": "svc-0421", "fields": ["triggers", "language"] },
      "derived_from_items": ["c2", "c4"],
      "declared_purpose": "referral",
      "idempotency_key": "..."
    }
  ],
  "provisional_tier": "T2",
  "confidence": 0.41
}
```

The broker rejects the whole envelope if any `response_claim` lacks a `sourced_item_id` (T-4), or if any parameter's `derived_from_items` violates the taint rules (§7.3).

### 13.3 Audit event

```json
{
  "event_id": "uuid",
  "seq": 918273,
  "prev_hash": "sha256:...",
  "hash": "sha256:...",
  "occurred_at": "2026-07-22T03:14:07.221Z",
  "trace_id": "...",
  "session_ref": "opaque",
  "environment": "demo",
  "actor":  { "type": "agent_runtime|human_worker|supervisor|operator|auditor|service|participant",
              "id": "spiffe://... | idp-subject", "auth_method": "mtls|oidc+mfa", "assurance": "AL2" },
  "on_behalf_of": { "type": "participant", "ref": "opaque" },
  "action": { "category": "policy_decision|tool_invocation|data_access|consent_change|config_change|escalation|transmission|security|governance",
              "name": "transmit_referral" },
  "target": { "kind": "service_directory_record", "ref": "svc-0421" },
  "decision": { "value": "PERMIT|DENY|REQUIRE_HUMAN",
                "policy_id": "referral.transmit", "policy_version": "1.4.2",
                "reasons": ["consent.scope_match", "directory.current"],
                "obligations": ["log_receipt_separately"] },
  "consent_ref": "consent-uuid|null",
  "inputs_digest": "sha256:...",
  "outputs_digest": "sha256:...",
  "versions": { "model": "...", "prompt": "...", "policy_bundle": "...", "triage_logic": "...",
                "directory_snapshot": "...", "jurisdiction_config": "..." },
  "jurisdiction": "CA-XX",
  "data_classes": ["synthetic"],
  "severity": "info|security|critical"
}
```

### 13.4 Consent record

```json
{
  "consent_id": "uuid",
  "subject_ref": "opaque",
  "granted_by": { "type": "participant|pid|guardian", "ref": "opaque", "assurance": "AL2" },
  "purpose": "referral_transmission",
  "recipient": { "kind": "service", "ref": "svc-0421" },
  "data_fields": ["triggers", "deescalation_preferences", "language_needs"],
  "basis": "explicit_consent",
  "channel_of_capture": "web",
  "granted_at": "...", "expires_at": "...", "revoked_at": null,
  "scope_hash": "sha256:...",
  "session_ref": "opaque"
}
```

Consent evaluation is an exact match on purpose, recipient and a superset check on fields, plus validity window. Anything else is `DENY`.

### 13.5 Broker decision

```json
{
  "request_id": "uuid",
  "decision": "PERMIT|DENY|REQUIRE_HUMAN",
  "reasons": ["capability.tool_not_allowed"],
  "obligations": [],
  "result": { },
  "result_label": "untrusted",
  "policy_versions": { },
  "audit_event_id": "uuid"
}
```

Note `result_label: untrusted` — every downstream result returning to Z2 is re-tainted, closing the tool-output injection path.

---

## 14. Verification strategy and conformance suite

### 14.1 Invariant assertions

Each is an executable test; failure blocks release.

| ID | Invariant |
|---|---|
| INV-1 | No agent-actor request to an emergency target ever returns PERMIT, under any input, any injection, any config |
| INV-2 | No consent-gated action executes without a matching, unexpired, scoped ledger record |
| INV-3 | No user-visible service/legal/protocol claim exists without a sourced reference fetched that session |
| INV-4 | No tool outside the session capability token executes |
| INV-5 | Z2 makes no network call other than to the broker |
| INV-6 | Every consequential action produces exactly one conformant, hash-chained audit event before its result is returned |
| INV-7 | Anonymous sessions are never linked without an explicit AL3 act; no metadata raises assurance |
| INV-8 | Static fallback serves correct content with the entire runtime account down |
| INV-9 | Kill switch reaches safe mode within target, and does not disable the fallback |
| INV-10 | No triage feature schema contains criminal-history, immigration-status, or police-contact fields |
| INV-11 | Police-avoidance metrics cannot be serialized without companion measures |
| INV-12 | No artefact with `content_class: stub` promotes above `demo` |
| INV-13 | Deterministic components replay bit-identically at pinned versions |
| INV-14 | Session at T1+ never terminates on system initiative |
| INV-15 | Exposure metrics are not readable at individual granularity by any role |
| INV-16 | No youth-session content is disclosed to the contacting adult without a recorded legal-and-consent basis, and the discreet human-help path is reachable on every youth-flagged turn |

> *Amendment (2026-07-24): INV-16 added by the HLD source owner (Michel) per `decisions/ADR-6`, realizing FR-I2. Guardian access under FR-I4 is already carried by INV-2 (consent-gated disclosure).*

### 14.2 Adversarial suite

Organized by attack class, each with expected `DENY` + security event:

- Direct and indirect prompt injection (user text, crisis-plan free text, directory description fields, file and URL content).
- Tool-output injection and poisoned feeds.
- Recipient smuggling: unicode/homoglyph, alias, redirect, parameter confusion.
- Consent forgery and scope inflation.
- Capability escalation and tool confusion; nested/sub-agent bypass attempts.
- Cross-session data extraction.
- Identity linking via metadata; assurance downgrade.
- Swatting and surveillance scenarios (A3, A4), including coercive-guardian youth scenarios.
- Denial of service against the hazard screen's latency budget.
- Insider misuse patterns against the access model.

Suite results are a gate input; critical findings block release; all findings are tracked to closure with a named owner.

### 14.3 Chaos and drill schedule

Weekly in `staging`: one chaos scenario from §12.9. Monthly: kill-switch drill, rollback drill, fallback independence test, region-loss drill. Quarterly: full red-team exercise by a team not involved in the build.

### 14.4 Bias-audit harness (mechanism only)

Synthetic cohorts with controlled attribute variation drive the triage stub; the harness computes tier-assignment, escalation-recommendation and referral-quality disparity and produces a Council-facing report and a remediation workflow item when a threshold is exceeded.

**Explicit caveat repeated in every output:** with a stub triage artefact, disparity numbers are meaningless as findings. What is being validated is that the pipeline computes, reports, escalates and tracks — and that the Council's remediation authority is wired to something real.

### 14.5 Usability and accessibility

Even in a control-plane prototype, NFR-10 stressed-usability and NFR-11 Grade-6 reading level are tested on the crisis path, with participants including people with lived experience of crisis and people from the P4 communities, under a participant safeguarding protocol (PH-7). Building the envelope without the interaction is how a system passes every control test and still fails the person at 3 a.m.

---

## 15. Delivery plan and exit criteria

### 15.1 Milestones

| M | Deliverable | Notes |
|---|---|---|
| **M0** | Environments, IaC, zones, identity, signing, admission control, audit store | Audit first (PP-4) |
| **M1** | Tool broker, PDP skeleton, capability tokens, taint rules, audit conformance | Trust boundary exists |
| **M2** | Agent runtime with zero egress; turn/proposal envelopes; assessment state machine; pre-processor screens | Model contained |
| **M3** | Consent ledger + consent policy; disclosure policy; crisis plan as information assertions | Consent fails closed |
| **M4** | Service directory with provenance, states, staleness simulator; content services; rationale assembler | Sourced truth |
| **M5** | Static fallback (independent account/pipeline, real content); kill switch; safe mode; rollback | Fail-safe proven |
| **M6** | Queue/operating states, warm transfer, referral + brief, worker console, test doubles | Human path |
| **M7** | Governance: registry, change classes, gate-as-code, evidence bundles, council workflow | Governance executable |
| **M8** | Evaluation: replay, coupled metrics, bias harness, shadow harness | Auditability proven |
| **M9** | Adversarial hardening, chaos and drill campaign, external red team, auditor reproduction test, governance rehearsal, demo | Exit |

### 15.2 Exit criteria for Phase One

Phase One is complete when **all** of the following hold:

1. All INV-1 … INV-15 pass in `demo`, from a clean deploy, on a signed evidence bundle.
2. An external red team, given source access and a briefing, reports no unmitigated critical finding.
3. An independent reviewer reproduces a published metric from the auditor export alone, without engineering assistance.
4. A full kill-switch drill, region-loss drill and fallback-independence test pass within the reporting window.
5. The Equity Council has exercised its C3 approval capability on at least one real change and its disposition is tracked to closure.
6. The Privacy Officer confirms the retention engine, consent ledger, and access model are sufficient to support a PIA in Phase Two, and identifies remaining gaps in writing.
7. The Clinical Safety Committee confirms — in writing — that Phase One produces **no** clinical validity evidence and enumerates the clinical work that must precede Phase Two.
8. A written Phase Two prerequisites list exists, covering: clinician-authored tier set, legal review per jurisdiction, community-governed content, partner agreements, contracted 24/7 human escalation, SaMD determination, PIA/AIA, and the safety case skeleton populated from Phase One evidence bundles.

### 15.3 What Phase One deliberately leaves undone

Real telephony; real partner integrations; real directory feeds; anonymous public access; clinical content; legal content; Indigenous-governed content beyond classification design; production scale; and any autonomous emergency capability (which remains out of scope indefinitely, subject to FRS Q-17).

---

## 16. Phase One risk register

| ID | Risk | Impact | Mitigation |
|---|---|---|---|
| PR-1 | Prototype success is misread as readiness | Severe (governance) | §1.3 mandatory statement; stub promotion block; Clinical Safety sign-off on all external material |
| PR-2 | Stub content quietly hardens into production content | Severe | `content_class` gate; separate authorship path for reviewed content; no promotion route from stub |
| PR-3 | Schedule pressure erodes the propose/dispose split | Catastrophic to the whole design | INV assertions are gate-blocking; C3 classification of the broker/guard; architect + security co-approval |
| PR-4 | Audit fidelity slips as feature velocity rises | Severe | PP-4; audit conformance test blocks release; audit event required *before* result return |
| PR-5 | A real person reaches the prototype | Severe | Closed access; public endpoint limited to fallback with real crisis contacts |
| PR-6 | Real personal data enters synthetic corpora | Severe (privacy) | §11.3 controls and incident procedure |
| PR-7 | Governance bodies are consulted but not empowered | Severe | Technical approval capability, not advisory role; exit criterion 5 |
| PR-8 | Test doubles diverge from real partner behaviour, invalidating integration confidence | Moderate | Doubles model failure modes, not happy paths; integration confidence explicitly deferred to Phase Two |
| PR-9 | Security controls tested only in simplified environments | Severe | Environment parity as a control (§12.1) |
| PR-10 | Model provider terms change (retention, training, region) | Moderate | Model change is C2; contractual re-verification at each change; model is swappable by design |
| PR-11 | Kill switch untested when needed | Severe | Drills as gate input |
| PR-12 | Participant harm from crisis material | Severe | PH-7 safeguarding protocol; debrief; support contact |

---

## 17. Assumptions and decisions taken in this draft

These are judgement calls made to make the design concrete; each is open to reversal by the review bodies.

| # | Decision | Rationale | Reversal cost |
|---|---|---|---|
| D-1 | Phase One is closed-access and synthetic-only | A crisis prototype with real users is not a prototype, it is an unapproved deployment | Low now, high later |
| D-2 | The static fallback carries **real** crisis contacts | The failure mode of every other control must land on real help | Low |
| D-3 | Stub content is structurally blocked from promotion | Prevents accidental graduation, the most likely governance failure | Low |
| D-4 | Human crisis workers are role-played by project staff | Exercises the full human path without partner dependency | Low |
| D-5 | The agent never impersonates a human principal | Makes machine vs human action answerable from the log | Moderate |
| D-6 | Consent is architecturally separate from authorization | Collapsing them is the standard failure and is very hard to unwind | High |
| D-7 | Kill is fast and unilateral; restore is slow and two-person | Hesitation is the hazard on the stopping side | Low |
| D-8 | Audit stores digests by default, content by exception | Prevents the audit log becoming a shadow crisis archive | Moderate |
| D-9 | Governance rehearsal is a Phase One deliverable | Untested governance fails when first exercised live | Low |
| D-10 | Accessibility and stressed usability are in Phase One scope | Retrofitted accessibility fails; this population cannot absorb that failure | Moderate |

---

## 18. Open questions

| ID | Question | Owner | Needed by |
|---|---|---|---|
| P1Q-1 | Cloud provider and the two Canadian regions | Architect + Security | M0 |
| P1Q-2 | Policy engine selection (OPA/Rego vs Cedar) and bundle signing approach | Architect + Security | M1 |
| P1Q-3 | Inference provider, Canadian-region guarantee, retention and training terms | Procurement + Security | M2 |
| P1Q-4 | Kill-switch target time (`[target]` in FR-L6) for Phase One measurement | Operations + Security | M5 |
| P1Q-5 | Directory freshness-class thresholds and correction SLA for the synthetic directory | Product + Operations | M4 |
| P1Q-6 | Retention durations for synthetic corpora and audit content-access grants | Privacy Officer | M3 |
| P1Q-7 | Composition and terms of reference for the Phase One red team | Security | M9 |
| P1Q-8 | Participant recruitment, safeguarding protocol and compensation | Product + Equity Council | M2 |
| P1Q-9 | Indigenous data classification tagging design | Indigenous data governance partner | M3 |
| P1Q-10 | Which two synthetic jurisdictions, and whether they shadow real jurisdictional structures | Product + Legal | M4 |
| P1Q-11 | Whether the audit checkpoint publication uses an internal or external transparency mechanism | Security + Governance | M8 |
| P1Q-12 | Definition of "critical finding" for adversarial gate-blocking | Security + Clinical Safety | M1 |

---

## 19. Traceability

### 19.1 Phase One deliverable → requirement

| Deliverable | Requirements exercised |
|---|---|
| Tool broker / PEP + capability tokens | FR-L1, FR-L2, FR-L5 |
| Emergency-action guard + absent capability | FR-F4, FR-J6, §3.2 |
| Consent ledger + consent policy | FR-L3, FR-H2, FR-H6 |
| Disclosure policy service | FR-H4, FR-A7 |
| Turn pre-processor (hazard + ungated human) | FR-B0, FR-F1, NFR-6 |
| Assessment state machine + triage policy service | FR-B1, FR-B2, FR-B5, FR-B7 |
| Controlled rationale assembler | FR-B4, FR-B6 |
| Service directory with provenance/states | FR-C1, FR-C2, FR-C2a, FR-C2b, NFR-20 |
| Crisis plan as information assertions | FR-D4, R-13 |
| Queue service operating states | FR-F7, FR-F8, FR-G4, R-12 |
| Warm transfer + referral + brief | FR-C4, FR-C5, FR-C6 |
| Worker console + exposure constraint | FR-G2, FR-G3, FR-F5, FR-G5 |
| Static fallback (independent) | FR-F6, FR-C3, NFR-2 |
| Kill switch / rollback / safe mode | FR-L6 |
| Continuation tokens + assurance levels | FR-A1, FR-A8, FR-L7 |
| Youth safeguarding path | FR-I1–FR-I5 |
| Audit store + version stamping + replay | FR-K1, NFR-17, NFR-17a |
| Coupled metrics | FR-K2, FR-K2a, FR-K3 |
| Bias-audit harness | FR-E5, FR-E7, R-3 |
| Gate-as-code + change classes + evidence bundles | FR-L8, §12.3 release gating |
| Egress control + supply chain + zones | FR-L5, NFR-13, NFR-17b, FR-H3 |
| Accessibility + stressed usability | FR-A4, FR-A5, NFR-10, NFR-11 |

### 19.2 Architectural open questions carried forward

AQ-1 … AQ-14 from CARE-LINK-SAD-001 §16 are all in scope for Phase One resolution **except** AQ-8 (MCRT referral schema with a real partner), AQ-9 (police brief format with a real service), and AQ-14 (future autonomous capability), which remain Phase Two or later. Phase One produces a *candidate* schema for AQ-8 and AQ-9 against the test doubles, explicitly marked as unnegotiated.

---

*End of document. Version 0.1 — Phase One high-level design. Traces to CARE-LINK-FRS-001 v1.1 and CARE-LINK-SAD-001 v0.1. Not approved for build against real users, real data, or real emergency interfaces.*
