# CARE-Link — Software Architecture Document

**Crisis Alternative Response & Escalation Link**
*Architecture for an agentic mental-health crisis-response system in Canada*

| Field | Value |
|---|---|
| Document ID | CARE-LINK-SAD-001 |
| Version | 0.1 (Initial architecture draft for review) |
| Status | Draft — for discovery and architecture review only. Inherits the source FRS status: **not approved for safety-critical build**. |
| Date | 21 July 2026 |
| Traces to | CARE-LINK-FRS-001 v1.1 (20 July 2026) |
| Owner | *[Solution Architect — to be assigned]* |
| Review bodies | Clinical Safety Committee; Lived Experience & Equity Advisory Council; Privacy Office; Security; Indigenous Data Governance partner |

> This document describes *how* the system is structured to satisfy the functional and non-functional requirements in the FRS. It does not restate the requirements; it references them by identifier (e.g. FR-L1). Where the FRS leaves a value open (`[TBD]`), this document leaves the corresponding architectural parameter open and lists it in Section 14.

---

## Table of contents

1. [Architectural goals and drivers](#1-architectural-goals-and-drivers)
2. [Architectural principles](#2-architectural-principles)
3. [System context (C4 level 1)](#3-system-context-c4-level-1)
4. [Container and layer view (C4 level 2)](#4-container-and-layer-view-c4-level-2)
5. [The safety core: containing the language model](#5-the-safety-core-containing-the-language-model)
6. [Component architecture by layer](#6-component-architecture-by-layer)
7. [Key runtime flows](#7-key-runtime-flows)
8. [Degraded-mode and fallback architecture](#8-degraded-mode-and-fallback-architecture)
9. [Data architecture](#9-data-architecture)
10. [Consent and identity architecture](#10-consent-and-identity-architecture)
11. [Security architecture](#11-security-architecture)
12. [Observability, audit and evaluation](#12-observability-audit-and-evaluation)
13. [Configuration, deployment and residency](#13-configuration-deployment-and-residency)
14. [Traceability: architecture to requirements](#14-traceability-architecture-to-requirements)
15. [Architecture decision records](#15-architecture-decision-records)
16. [Open architectural questions](#16-open-architectural-questions)

---

## 1. Architectural goals and drivers

The FRS makes the dominant architectural forces unusually explicit. The architecture is shaped primarily by these, in priority order.

| Driver | Source | Architectural consequence |
|---|---|---|
| A probabilistic model must never have final authority over a consequential action | FR-L1, FR-B6, FR-J6 | A hard trust boundary between an LLM *proposer* and deterministic *policy services* that dispose. |
| The system must never leave a user with "911 or nothing," and must keep working when its own parts fail | FR-C3, FR-F6, NFR-2 | An independent static crisis path that shares no runtime dependency with the model or the directory. |
| No machine-initiated police/EMS contact during pilot and initial GA | FR-F4, §3.2 | Autonomous emergency contact is not merely disabled in policy — the tool capability does not exist in the deployed permission set. |
| Consent is a gate, not an inference | FR-L3, FR-H2 | A consent ledger and a policy service that fails closed; the model cannot assert consent from tone or silence. |
| Service, legal, and protocol facts must be sourced, never generated | FR-L4, FR-C2a | Sourced-truth services with provenance and freshness; the model may phrase but not originate these facts. |
| Anonymous by default; no silent linking | FR-A2, FR-H2, FR-L7 | Identity is an opt-in overlay; continuation is an explicit expiring token, never device/IP inference. |
| Equity is a measurable, governed property | FR-E5, FR-E7 | Triage features are lineage-controlled; a bias-audit pipeline is first-class infrastructure, not reporting glue. |
| Behaviour differs by province/territory and community without code changes | NFR-18, NFR-19, FR-E2 | A jurisdiction configuration plane; triage logic and content are versioned artefacts loaded at runtime. |
| Everything consequential is reconstructable after the fact | FR-K1, NFR-17, NFR-17a | Per-turn version stamping and an immutable audit event store spanning model, prompt, policy, tool, and directory versions. |

The single most important structural idea in this architecture is the first row: **the language model is an untrusted, replaceable component inside a deterministic safety envelope.** Everything else follows from taking that seriously.

---

## 2. Architectural principles

- **AP-1 — Propose/dispose separation.** The LLM and any model-driven reasoning may *propose* text, tool calls, and provisional conclusions. Deterministic, versioned policy services hold *final authority* over triage commitment, consent validity, lawful disclosure, identity linking, referral transmission, and emergency contact. (FR-L1)
- **AP-2 — Fail safe, fail visible.** Any failure of the model, a tool, the directory, or connectivity degrades to a pre-approved static crisis path rather than to silence or a fabricated answer, and the user is told what happened. (FR-F6, FR-C2, NFR-2)
- **AP-3 — Human authority over consequential action.** High-acuity outcomes and all emergency-service contact are human-initiated or human-authorized. The agent's role at the top of the acuity range is to connect and stay present, not to act. (FR-F2, FR-F4)
- **AP-4 — Consent and authorization fail closed.** Absent a valid, scoped, unexpired consent record, a consent-gated action does not execute. Silence is not consent. (FR-L3, FR-H2)
- **AP-5 — Sourced truth.** Facts about services, law, protocols, and emergency contacts originate only from approved versioned sources. The model may format them; it may not invent them. (FR-L4)
- **AP-6 — Anonymous by default.** No function required for the core objective is gated behind identity. Linking an anonymous session to an identified record requires an explicit user act. (FR-A2, FR-H2, FR-L7)
- **AP-7 — Jurisdiction as configuration.** Legal rules, service directories, consent language, and triage parameters are data loaded per jurisdiction, not branches in code. (NFR-18, NFR-19)
- **AP-8 — Everything versioned and auditable.** Every turn records the exact model, prompt, policy, triage-logic, and directory versions that produced it. (NFR-17, FR-K1)
- **AP-9 — Equity by construction.** Prohibited triage inputs are excluded at the data-lineage level and provable by inspection; disparity is measured continuously. (FR-E7, FR-E5)
- **AP-10 — Data sovereignty.** All data resides in Canada; Indigenous data is governed under the applicable Nation/community framework, not a single global default. (FR-H3, FR-H1, §8.2)

---

## 3. System context (C4 level 1)

```mermaid
graph TB
    Carer([Carer])
    PID([Person in Distress])
    Worker([Human Crisis Worker])
    Supervisor([Supervisor])
    Auditor([Independent Auditor / Equity Council])

    subgraph CARELINK[CARE-Link System]
        SYS[Agentic crisis-support platform<br/>+ deterministic safety core]
    end

    MCRT[[Mobile Crisis Teams]]
    Lines[[988 / Provincial crisis lines]]
    Indig[[Indigenous-led services]]
    EMS[[EMS / 911]]
    Police[[Police services]]
    Interp[[Interpretation service]]
    Dir211[[211 / Health-authority directory feeds]]
    Telco[[Telephony / SMS carriers]]

    Carer --> SYS
    PID --> SYS
    Worker --> SYS
    Supervisor --> SYS

    SYS -->|warm transfer| Lines
    SYS -->|consent-gated referral| MCRT
    SYS -->|matched routing| Indig
    SYS -.->|user-initiated / human-authorized only| EMS
    SYS -->|minimized de-escalation brief| Police
    SYS -->|live interpretation| Interp
    SYS <-->|verified, provenance-tagged| Dir211
    SYS <--> Telco
    SYS -->|aggregate + audit export| Auditor

    classDef ext fill:#eee,stroke:#999;
    class MCRT,Lines,Indig,EMS,Police,Interp,Dir211,Telco ext;
```

Two edges in this diagram carry disproportionate risk and are drawn deliberately.

- The **EMS/911** edge is dashed and annotated *user-initiated / human-authorized only*. Architecturally there is no path from the autonomous agent loop to this edge (Section 5.4). This is the physical realization of FR-F4.
- The **Police** edge carries only a minimized, per-field-consented de-escalation brief, generated when police involvement is already unavoidable, and it never represents brief generation as confirmed receipt (FR-C6).

---

## 4. Container and layer view (C4 level 2)

The system is organized into nine planes. The boundary between the **Orchestration plane** (where the model runs) and the **Deterministic safety core** (where authority lives) is the primary trust boundary of the whole system.

```mermaid
graph TB
    subgraph EDGE[1. Edge / Channel plane]
        TG[Telephony & SMS gateway]
        BFF[Web / Mobile BFF]
        A11Y[Accessibility & relay adapters<br/>TTY / IP-relay / plain-language]
        IB[Interpretation bridge]
        SGW[Session gateway<br/>channel-agnostic event stream]
    end

    subgraph ORCH[2. Orchestration plane -- UNTRUSTED for authority]
        PRE[Turn pre-processor<br/>immediate-hazard screen FR-B0]
        RT[Agent conversation runtime<br/>LLM proposer]
        ASM[Assessment state machine<br/>structured intake FR-B1]
    end

    subgraph CORE[3. Deterministic safety core -- TRUST BOUNDARY]
        TRIAGE[Triage policy service<br/>versioned tier logic FR-B2]
        ESC[Confidence & escalation policy<br/>FR-B7 / FR-F2]
        CONS[Consent policy service<br/>FR-L3]
        DISC[Disclosure & authorization policy<br/>FR-H4]
        BROKER[Tool broker / policy enforcement point<br/>FR-L2]
        GUARD[Emergency-action guard<br/>FR-F4]
    end

    subgraph KNOW[4. Knowledge & sourced-truth plane]
        SDIR[Service directory service<br/>FR-C1/C2/C2a/C2b]
        LEGAL[Legal & protocol content<br/>FR-D6 / FR-L4]
        PLAN[Crisis plan service<br/>FR-D4]
        RAT[Controlled rationale assembler<br/>FR-B4]
    end

    subgraph HUMAN[5. Human & workforce plane]
        QUEUE[Escalation & queue service<br/>FR-F2/F7/F8 / FR-G4]
        HANDOFF[Warm-transfer orchestrator<br/>FR-C5]
        REFER[Referral & brief transmission<br/>FR-C4 / FR-C6]
        CONSOLE[Worker console backend<br/>FR-G2/G3 / FR-F5]
    end

    subgraph DATA[6. Data, consent & identity plane]
        LEDGER[(Consent ledger)]
        STORES[(Session / PID / Carer stores)]
        AUDIT[(Immutable audit event store)]
        CONT[Continuation-token service<br/>FR-L7]
    end

    subgraph FALLBACK[7. Safety fallback plane -- INDEPENDENT]
        STATIC[Static crisis-path service<br/>FR-F6]
        KILL[Kill switch & control plane<br/>FR-L6]
    end

    subgraph OBS[8. Observability & evaluation plane]
        TEL[Telemetry & metrics FR-K]
        BIAS[Bias-audit pipeline FR-E5]
        SHADOW[Shadow / A-B harness FR-K6]
        INC[Incident management FR-K4]
    end

    subgraph CFG[9. Configuration & control plane]
        JCFG[Jurisdiction config service NFR-18]
        CHG[Change control & release gating FR-L8]
        VER[Version registry NFR-17]
    end

    EDGE --> SGW --> PRE --> RT
    RT --> ASM
    RT -->|every consequential request| BROKER
    ASM --> TRIAGE
    BROKER --> TRIAGE & ESC & CONS & DISC & GUARD
    TRIAGE --> RAT
    BROKER --> KNOW
    BROKER --> HUMAN
    HUMAN --> DATA
    CORE --> DATA
    KNOW --> DATA
    EDGE -. on any failure .-> STATIC
    KILL --> ORCH & CORE & KNOW & HUMAN
    JCFG --> CORE & KNOW
    VER -.stamps.-> AUDIT
```

Reading guide:

- Everything in the **Orchestration plane** is treated as untrusted with respect to *authority*. It can compose language and *ask* for actions; it cannot *perform* them.
- Every consequential request from the runtime passes through the **Tool broker** (the policy enforcement point). The broker calls the relevant policy services and either returns an authorized, schema-valid result or a typed denial. There is no side door.
- The **Safety fallback plane** is drawn detached on purpose. Its only inbound dependency is the Edge plane, and it depends on neither the model nor the directory. This is what lets it survive their failure (NFR-2, FR-F6).
- The **Control plane** (kill switch) reaches into every runtime plane but not into the fallback plane, so a kill action can disable the agent while leaving static crisis contacts reachable (FR-L6 + FR-F6 together).

---

## 5. The safety core: containing the language model

This section is the architectural heart of the system. It exists to satisfy FR-L1 concretely rather than aspirationally.

### 5.1 Proposer / disposer split

```mermaid
sequenceDiagram
    participant U as User (channel)
    participant RT as Agent runtime (LLM)
    participant BR as Tool broker (PEP)
    participant PS as Policy services
    participant KN as Sourced-truth services
    participant AU as Audit store

    U->>RT: message
    RT->>RT: compose candidate response + proposed action
    RT->>BR: request action(type, params, session)
    BR->>BR: allow-list + schema validation (FR-L2)
    BR->>PS: evaluate(policy, params, consent, jurisdiction)
    PS-->>BR: PERMIT / DENY / REQUIRE_HUMAN (+ reason)
    alt permitted and needs facts
        BR->>KN: fetch sourced facts (FR-L4)
        KN-->>BR: versioned, provenance-tagged data
    end
    BR->>AU: record(actor, purpose, inputs, decision, versions)
    BR-->>RT: authorized result OR typed denial
    RT->>U: response assembled from authorized results only
```

The runtime never touches a store, an external service, or an emergency channel directly. It emits *intent*; the broker and policy services decide whether that intent becomes an action. A prompt-injection payload that convinces the model to "transmit this referral now" produces, at most, a broker request that fails closed because no matching consent record exists (FR-L3, FR-L5).

### 5.2 What the model is *never* the authority for

Enforced by deterministic services, not by prompt instructions (FR-L1):

- Triage tier *commitment* (the model may propose a provisional tier; the Triage policy service assigns and stamps the authoritative tier against a versioned tier set — FR-B2).
- Consent validity (Consent policy service — FR-L3).
- Lawful disclosure decisions (Disclosure policy service — FR-H4).
- Identity linking (Continuation-token service — FR-L7).
- Referral transmission (Referral service, gated by consent — FR-C4).
- Emergency-service contact (Emergency-action guard — FR-F4).
- Involuntary-committal or apprehension influence — structurally impossible: no such capability, tool, or output field exists (FR-J6).

### 5.3 Controlled rationale, not exposed model reasoning

FR-B4 requires a user-facing rationale, but FR-B6 forbids presenting model reasoning as a clinical determination. The **Controlled rationale assembler** resolves this: it builds the explanation from the *structured assessment record* and *policy outputs* (reported factors, missing information, uncertainty, recommended next action), templated and labelled as decision support. Free-form model chain-of-thought is never surfaced to the user or to a referral. This keeps the explanation faithful to what actually drove the decision and prevents plausible-but-invented justifications.

### 5.4 Making autonomous emergency contact impossible

FR-F4 is not implemented as a rule the model is asked to follow. It is implemented as an *absent capability*:

- The deployed tool allow-list for pilot/initial-GA contains no tool that can dial or message EMS/911 autonomously.
- The Emergency-action guard exists as a defence-in-depth check: any request whose target resolves to an emergency service is denied unless the actor is a human worker with a recorded authorization, and the denial is audited.
- All emergency-service contact is therefore either user-initiated (the agent helps the user dial and stays present) or human-authorized (a worker acts), and every instance logs the authorizing actor.

This is the architectural expression of design tension §13.1: the system accepts slightly higher theoretical under-response risk to eliminate machine-initiated police/EMS contact as a routine event.

### 5.5 Immediate-hazard interrupt (FR-B0)

FR-B0 requires that a possible medical emergency, active violence, fire, or loss of safe engagement be detected on *every* turn, within 5 seconds, *before* non-essential assessment. Architecturally this is the **Turn pre-processor**, placed ahead of the main runtime on the inbound path:

- It runs a fast, deterministic-plus-classifier hazard screen on each inbound message independently of the conversational model's slower reasoning.
- On a positive screen it short-circuits normal flow: it triggers the applicable emergency guidance and the human-escalation protocol immediately, and the fuller assessment continues afterward rather than blocking it.
- It is latency-budgeted separately (NFR-6: immediate-hazard recognition ≤ 5 s) and monitored per channel.

Placing this ahead of, and independent from, the main runtime means a slow or degraded model cannot delay hazard recognition.

---

## 6. Component architecture by layer

### 6.1 Edge / Channel plane

Normalizes voice, SMS, web, and mobile into a single channel-agnostic session event stream so that all downstream logic is channel-independent (FR-A1). Key components:

- **Telephony & SMS gateway** — Canadian-carrier and TTY/IP-relay capable (INT-1, FR-A5). Handles voice/DTMF, STT/TTS, and SMS-only low-bandwidth operation so that full triage and pathway recommendation are achievable over SMS alone (FR-A5).
- **Web / Mobile BFF** — a backend-for-frontend per client; WCAG 2.2 AA obligations (FR-A5) are met at the presentation tier but the *crisis-path completability* (Grade-6 reading level, NFR-11) is enforced in content, not layout.
- **Accessibility & relay adapters** and **plain-language mode** as first-class modes, not add-ons.
- **Interpretation bridge** (INT-6) — brings a live human interpreter into voice/chat for the languages required by FR-A4, including Indigenous languages where local services exist.
- **Session gateway** — issues/binds the session, applies the continuation token (Section 10), and forwards the normalized event to the Orchestration plane. This is also the point that, on any downstream failure signal, re-routes the user to the Static crisis-path service (Section 8).

A design rule from §5.1 of the FRS ("usable in the worst realistic condition") is enforced here: every channel adapter must pass the NFR-10 stressed-usability suite, and SMS is treated as a fully capable channel, not a fallback.

### 6.2 Orchestration plane

- **Turn pre-processor** — immediate-hazard screen (FR-B0), covered in Section 5.5.
- **Agent conversation runtime** — the LLM-driven multi-turn loop. It holds no authority (Section 5). It is stateless with respect to durable data; all state lives in the Session store and is passed in per turn, which is what makes model/prompt rollback (FR-L6) and shadow evaluation (FR-K6) clean.
- **Assessment state machine** — drives the structured assessment (FR-B1): tracks which safety-critical elements are captured, explicitly unknown, or deferred because FR-B0 fired; supports provisional tiering before completion; and re-triggers on new risk-relevant information and on a defined interval (FR-B5). It is the component that keeps "missing safety-critical elements visible" rather than letting the conversation drift past them.

### 6.3 Deterministic safety core

Each service below is a versioned, independently testable policy component. They are deployed as the trust boundary; the runtime can only reach them through the broker.

- **Triage policy service** — loads the clinician-authored, versioned tier set (T0–T4, §6.2.1) as a controlled artefact separable from code (NFR-19). Assigns the authoritative tier, records the tier-set version used (FR-B2), and never emits determinative/diagnostic language (FR-B6). Enforces the FR-E7 feature exclusion at the *input contract* level: criminal-history, immigration-status, and police-contact features are not present in the triage feature schema, so they cannot be reintroduced by model tuning without a schema change that shows up in change control (FR-L8, §13.2).
- **Confidence & escalation policy service** — evaluates the FR-F2 escalation triggers (tier ≥ T2; suicidal intent with plan; low confidence; minor; complexity/duration limits) and the FR-B7 low-confidence-escalates-rather-than-guesses rule. Escalation is a policy output, not a model choice.
- **Consent policy service** — see Section 10. Fails closed (FR-L3).
- **Disclosure & authorization policy service** — encodes jurisdiction-specific confidentiality limits and mandatory-reporting duties (FR-H4, §6.8 note) as configuration; produces the plain-language confidentiality statement content that FR-A7 delivers; every compelled disclosure is logged and, where lawful, surfaced to the user.
- **Tool broker / policy enforcement point** — allow-listing, least privilege, schema validation of both parameters and outputs, authentication, rate-limiting, and full audit of every invocation (FR-L2, FR-L5). The single choke point through which the runtime reaches anything consequential.
- **Emergency-action guard** — Section 5.4.

### 6.4 Knowledge & sourced-truth plane

- **Service directory service** — the FRS's most detailed data requirement. Each record carries per-field provenance: authoritative source, verification owner and method, last-verified time, freshness class, and correction pathway (FR-C2a). It models directory *states* explicitly — normal, temporary closure, regional outage, holiday hours, severe weather, API failure, conflicting sources (FR-C2b) — and never infers availability: unknown or stale availability is shown as unknown (FR-C2). Four freshness classes (structural, operational, near-real-time, event-specific) have separate rules. Critical inaccuracies can be suspended within a target window (FR-C2a). Feeds come from 211 and health-authority sources plus manual verification (INT-7), all provenance-tagged.
- **Legal & protocol content service** — jurisdiction-correct Mental Health Act, rights, and "what happens if police attend" content (FR-D6), plus clinical protocols, versioned and legally reviewed. Source of truth for FR-L4; the model may render but not author.
- **Crisis plan service** — stores the per-PID crisis plan (FR-D4) as a set of *information assertions*, each retaining author, date, consent status, verification status, and disputed status (§8.1). This is how the system keeps carer-authored data from being mistaken for PID wishes or verified clinical fact (R-13): conflicting factual reports stay attributed rather than silently resolved, and safety-relevant conflicts trigger human review. Retrieval is latency-budgeted at ≤ 10 s p99 (NFR-7, FR-D4).
- **Controlled rationale assembler** — Section 5.3.

### 6.5 Human & workforce plane

- **Escalation & queue service** — implements the FR-F8 operating states (normal, elevated, severe-load, partner-unavailable, regional-outage), each defining user messaging, maximum stated wait, re-triage frequency, queue priority, mutual-aid routes, supervisor alerts, and fallback. It never represents a human as imminently available when partner status is unknown (FR-F8, R-12). It also manages the queue-side re-triage (FR-G4) so deterioration during a wait promotes position.
- **Warm-transfer orchestrator** — performs warm transfer where the receiving service supports it, confirms the handoff succeeded, and returns the user to an active supported session if it fails — never a dead end (FR-C5). Handoff outcome is recorded for 100% of transfers.
- **Referral & brief transmission service** — transmits the consent-gated structured referral (FR-C4) and generates/transmits the minimized de-escalation brief (FR-C6). Generation, transmission attempt, channel, and confirmed receipt (where supported) are logged separately; the system never represents generation as receipt. Each optional brief field is individually consent-gated.
- **Worker console backend** — assembles the context pack before/at connection so the caller does not retell their story (FR-G3), provides auto-generated summaries and referral drafts the worker edits rather than authors (FR-G2), and supports supervisor observation with interrupt/take-over (FR-F5). Exposure metrics for FR-G5 are produced here under the hard constraint that they are **not** available for individual performance management — enforced in access control (FR-G5 constraint).

### 6.6 Cross-cutting planes

Data/consent/identity (Section 9–10), safety fallback (Section 8), observability/evaluation (Section 12), and configuration/control (Section 13) are described in their own sections because they are cross-cutting rather than layer-local.

---

## 7. Key runtime flows

### 7.1 Consent-gated structured referral (UC-1, FR-C4 + FR-L3)

```mermaid
sequenceDiagram
    participant U as Carer
    participant RT as Agent runtime
    participant BR as Tool broker
    participant CO as Consent policy
    participant LE as Consent ledger
    participant SD as Service directory
    participant RF as Referral service
    participant MC as MCRT intake

    RT->>U: propose MCRT pathway + police-risk statement (FR-E3)
    U->>RT: "yes, share my details"
    RT->>BR: transmit_referral(recipient=MCRT, fields=[...], session)
    BR->>CO: validate(purpose=referral, recipient, fields, session)
    CO->>LE: lookup consent record
    LE-->>CO: record(scope, expiry)
    alt scope + recipient + fields match, unexpired
        CO-->>BR: PERMIT
        BR->>SD: confirm service current + accepts integrated intake (FR-C2)
        SD-->>BR: current, schema OK
        BR->>RF: transmit(payload)
        RF->>MC: structured referral
        MC-->>RF: accepted
        RF-->>BR: transmitted + outcome logged
        BR-->>RT: success
    else missing / expired / scope mismatch
        CO-->>BR: DENY (fail closed)
        BR-->>RT: denied — re-obtain consent
    end
```

The referral cannot be sent on the strength of the model's belief that the carer agreed; it is sent only against a machine-verifiable consent record whose scope, recipient, and fields match (FR-L3). This is the same pattern for every consent-gated action (disclosure, session linking, data export).

### 7.2 Escalation to a human at T2+ (FR-F2, FR-F7, FR-F8)

1. Assessment state machine reports a provisional or committed T2 to the Triage policy service, which commits the tier (FR-B2).
2. The Confidence & escalation policy service evaluates FR-F2 triggers → PERMIT_ESCALATION (mandatory at T2).
3. The Escalation & queue service selects the operating-state behaviour (FR-F8), places the contact, and makes the escalation state visible to the user — that a human is requested, expected wait, and that the agent remains present (FR-F7).
4. The runtime does **not** terminate while risk is unresolved (FR-F3); the queue service re-triages during the wait (FR-G4).
5. On connection, the Worker console backend delivers the pre-built context pack (FR-G3).

### 7.3 "Get me a human," ungated (FR-F1)

The ungated human command is recognized at the Turn pre-processor (so it works even under model degradation) and routed straight to the Escalation & queue service with no gating, confirmation friction, or re-triage precondition, in every language and channel.

---

## 8. Degraded-mode and fallback architecture

FR-F6 and NFR-2 require the crisis path to survive partial failure and to degrade to static, pre-approved crisis contacts rather than nothing. The architecture achieves this with an **independent Static crisis-path service**.

```mermaid
graph LR
    IN[Inbound turn] --> HC{Runtime / tools / model healthy?}
    HC -->|yes| NORMAL[Normal agentic flow]
    HC -->|no| STATIC[Static crisis-path service]
    DIR{Directory healthy?} --- HC
    NORMAL --> DIRq[Directory-backed recommendation]
    STATIC --> SC[Serve pre-approved static contacts<br/>+ ungated human request + 'what to do now']
    KILL[Kill switch fires] -.-> STATIC
```

Properties that make the fallback trustworthy:

- **No shared runtime dependency.** The Static crisis-path service does not call the model, the orchestration plane, or the service directory. Its content is a small, independently deployed, pre-approved dataset (national and per-jurisdiction crisis lines, the ungated human request, and plain "what to do now" guidance). This is what lets NFR-2's ≥ 99.99% degraded-mode availability exceed the full-system 99.95% (NFR-1).
- **Reachable from the Edge plane directly.** The Session gateway can route to it without any healthy downstream plane.
- **Kill-switch compatible.** When the control plane disables the agent (FR-L6), the fallback remains up because the kill switch does not reach it (Section 4). Operators can disable affected capabilities within the target window without removing fallback access.
- **Chaos-tested.** FR-F6 acceptance is validated by chaos testing that kills the model and directory and confirms static content still serves.

The directory's own internal degradation (FR-C2b states) is distinct from whole-system fallback: an unavailable service produces an honest "unknown/unavailable + named alternative" (FR-C3), not a fallback to static content, unless the directory service itself is down.

---

## 9. Data architecture

### 9.1 Store topology

All stores reside in Canadian regions (FR-H3), encrypted in transit and at rest, behind role-based access with complete, immutable access logging.

| Store | Contents | Sensitivity | Notes |
|---|---|---|---|
| Session store | Session state, channel, jurisdiction, role, tiers, pathway recommended/taken, outcome, version stamps | High | Holds transient conversation state; enables clean model/prompt rollback and shadow eval because the runtime is stateless. |
| PID / Carer stores | Optional identifiers, self-declared demographics, relationship, burnout indicators | Highest / High | Demographics optional and never required for access (FR-E1). |
| Crisis plan store | Information assertions (Section 6.4) | Highest | Retained until deleted by PID (§8.1). |
| Service directory store | Records + provenance + history | Low | Current + history; freshness-checked (NFR-20). |
| Consent ledger | Subject, actor, purpose, recipient, fields, basis, timestamp, expiry, revocation | Highest | The authority for every consent-gated action. Append-only. |
| Referral store | Consent reference, payload, recipient, transmission outcome | Highest | Retention `[TBD]`. |
| Audit event store | Actor, action, timestamp, session ref, version stamps | High | Immutable, ≥ 7 years, independently auditable (FR-K1). |

### 9.2 Governance rules realized in the model

- **Anonymous by default** — identity attributes are a nullable overlay, not a required key (FR-A2, §8.2).
- **Purpose-bound** — every collected element carries the purpose that justified it; the consent ledger links data to purpose so that data-minimization and retention-by-class (FR-H7) can be enforced automatically.
- **Attributed conflict** — the *information assertion* type (§8.1) is the mechanism that keeps conflicting reports attributed and surfaces safety-relevant conflicts for human review rather than silently resolving them (R-13, FR-D4).
- **Indigenous data sovereignty** — data classified as First Nations, Inuit, Métis, urban Indigenous, or community-specific is tagged with its governing framework and routed to storage/access policy accordingly; OCAP® is applied where appropriate to First Nations data and does not stand in for the others (§8.2).
- **No secondary use without consent** — training pipelines exclude conversation content by default; inclusion requires a per-user opt-in record (FR-H6), enforced at the pipeline boundary, not by policy alone.

### 9.3 Retention

Retention values are `[TBD]` in the FRS (§8.1) and remain open architectural parameters (Section 14). The architecture enforces *whatever* schedule the Privacy Officer approves via an automated retention engine keyed on data class and purpose (FR-H7); it does not hard-code durations.

---

## 10. Consent and identity architecture

### 10.1 Consent as a machine-verifiable gate

The **Consent ledger** stores granular, revocable, per-purpose consent (FR-H2) with scope, recipient, data fields, and expiry. The **Consent policy service** answers a single question for the broker: *is there a valid, unexpired record whose scope covers this purpose, recipient, and field set for this session?* Anything less fails closed (FR-L3). The model never writes to the ledger and never infers consent from tone or silence.

### 10.2 Anonymity and continuation

```mermaid
graph TB
    ANON[Anonymous session] -->|explicit user action only| LINK[Linked / identified session]
    ANON --> RESUME[Resume via expiring continuation token FR-L7/FR-A8]
    META[Caller ID / device fingerprint / IP] -. NEVER establishes identity .-> ANON
```

Cross-channel continuity (FR-A1) and returning-user resume (FR-A8) use an **explicit, expiring continuation token** issued by the Continuation-token service. Caller ID, device fingerprint, and IP are never used to establish identity or silently link anonymous sessions (FR-L7). Assurance levels are defined separately per operation — resuming a session, viewing vs editing a crisis plan, sharing data, and export/deletion — so that a low-friction resume does not grant plan-editing rights (FR-L7, Q-15).

### 10.3 Youth safeguarding (FR-I)

Youth handling is a distinct policy path, not a parameter tweak:

- Minor detection/uncertainty routes to a jurisdiction-appropriate youth safeguarding protocol and human worker; age uncertainty is recorded, not guessed (FR-I1).
- The architecture assumes the contacting adult *may be the source of danger*: a discreet path lets the young person request private human help where the channel permits, and youth content is never auto-disclosed to the contacting adult (FR-I2).
- Guardian access to a youth crisis plan, location, or conversation requires a documented legal + consent basis; every disclosure decision and basis is logged (FR-I4).
- Youth consent, mature-minor, parental-access, and mandatory-reporting rules are jurisdiction configuration under legal review before youth service is enabled (FR-I3).

---

## 11. Security architecture

Security is scoped by the FRS's own threat list (NFR-17b): malicious false reports, coercive carers, intimate-partner surveillance, account takeover, location spoofing, fabricated crisis-plan content, prompt injection, poisoned service feeds, swatting, insider access, compelled disclosure, DoS, and discriminatory summaries.

- **Trust boundary enforcement** — the propose/dispose split (Section 5) is itself the primary control against prompt injection and tool-output injection: a compromised model cannot exceed the broker's allow-list or the policy services' fail-closed gates (FR-L1, FR-L5).
- **Tool broker controls** — allow-list, least privilege, schema validation of parameters *and* outputs, auth, rate-limiting, full audit (FR-L2). Output validation is what defends against tool-output and poisoned-feed injection reaching a user-facing response.
- **Sourced-truth integrity** — service/legal/protocol facts come only from approved versioned sources (FR-L4), so a poisoned directory feed produces a suspended/flagged record (FR-C2a) rather than a confidently fabricated referral (R-9).
- **Anti-swatting / anti-surveillance** — no autonomous emergency contact (FR-F4) removes the machine-initiated swatting vector; anonymity + no silent linking (FR-L7) and youth safeguarding (FR-I2) address intimate-partner surveillance and coercive carers; human verification sits in the loop for consequential responses (R-11).
- **Kill switch and rollback** — immediate kill, model/prompt/policy rollback, feature-level disablement, and safe mode that preserves the static path (FR-L6).
- **Red-team gating** — pre-release and annual red-team suites cover each attack class; critical findings block release (FR-L5, NFR-13).
- **Cross-session isolation** — the stateless runtime plus per-session token scoping prevents cross-session data leakage (FR-L5).
- **Change control** — high-risk changes to triage logic, thresholds, consent rules, emergency workflows, or tool permissions follow classified change control with clinical/equity/privacy/security/operational approvals and recorded shadow results and rollback triggers (FR-L8).

---

## 12. Observability, audit and evaluation

This plane is first-class infrastructure because FR-K and FR-E5 require independent reproduction of reported metrics, not dashboards alone.

- **Per-turn version stamping** — every turn records model, prompt, policy, triage-logic, and directory versions (NFR-17) into the immutable audit store, enabling forensic reconstruction (FR-K1).
- **Coupled metrics** — the metrics layer structurally prevents police-avoidance from being reported in isolation: FR-K2a's companion measures (under-/over-triage, injury/death, completed handoff, unmet-service rate, repeat crisis, user-reported coercion, time-to-human, disparity) are bound to the same report object, so no dashboard or internal target can show police avoidance alone.
- **Bias-audit pipeline** — computes tier-assignment, escalation-to-police-recommendation, and referral-quality disparity across race, Indigenous identity, language, immigration status, disability, and neighbourhood income (FR-E5); runs at least quarterly; disparity above threshold triggers a tracked remediation workflow. Methodology is Equity-Council-approved and the threshold is a governed policy value, not a hyperparameter (§13.2).
- **Shadow / A-B harness** — evaluates triage-logic changes without exposing users to unvalidated logic in live T2+ sessions (FR-K6); the stateless runtime makes shadow execution against real traffic clean.
- **Incident management** — mandatory root-cause and post-incident review of any death, serious injury, or police-involved outcome, initiated within the target window and tracked to corrective action (FR-K4).
- **Independent auditor access** — a dedicated audit export interface (INT-9) lets an external auditor reproduce reported metrics (FR-K1).

---

## 13. Configuration, deployment and residency

### 13.1 Jurisdiction as configuration

The **Jurisdiction config service** (NFR-18) supplies per-province/territory and per-community: legal/confidentiality rules, service directories, consent language, triage parameters, and youth rules — all as data loaded at runtime, changeable without code deployment. **Triage logic is a versioned, reviewable artefact** separable from application code (NFR-19), which is what makes clinical authorship (Q-3), shadow evaluation (FR-K6), and rollback (FR-L6) tractable.

Deployment into a jurisdiction is gated (§5.4 constraint): no deployment without a mapped, verified non-police pathway, a contracted 24/7 human escalation partner (AS-3), documented overload/outage procedures, and tested fallback routes.

### 13.2 Availability and residency

- **Multi-region within Canada** for data residency (FR-H3) and to meet NFR-1 (≥ 99.95% monthly, 24/7/365) with no maintenance window that removes the crisis path (NFR-3).
- **Independent availability tier for degraded mode** — the Static crisis-path service is deployed and scaled independently to meet NFR-2 (≥ 99.99%), precisely because it shares no dependency with the model or directory.
- **RTO ≤ 5 min, RPO ≤ 1 min for session state** (NFR-4) — session state replication is prioritized so a mid-crisis user is not dropped on failover.
- **Latency budgets** (NFR-5–8) are allocated per hop: first response ≤ 2 s p95, first safety step ≤ 5 s p95, hazard recognition ≤ 5 s, crisis-plan retrieval ≤ 10 s p99, human-escalation initiation ≤ 10 s p95. Full assessment duration is monitored but deliberately not capped to a universal maximum (NFR-6).

### 13.3 External interfaces

Each interface in INT-1…INT-9 requires an Interface Control Document, a defined failure mode, and a fallback consistent with FR-F6 before deployment. The EMS interface (INT-4) is explicitly user-initiated or human-authorized only, with no autonomous agent initiation during pilot or initial GA.

---

## 14. Traceability: architecture to requirements

| Architecture element | Primary requirements satisfied |
|---|---|
| Propose/dispose trust boundary; Tool broker (PEP) | FR-L1, FR-L2, FR-L5, FR-B6, FR-J6 |
| Emergency-action guard + absent capability | FR-F4, §3.2, R-11 |
| Turn pre-processor (hazard interrupt) | FR-B0, NFR-6 |
| Triage policy service (versioned tier set) | FR-B2, FR-B3, FR-B6, NFR-19 |
| Triage feature input contract (exclusions) | FR-E7, §13.2 |
| Confidence & escalation policy service | FR-B7, FR-F2 |
| Consent policy service + consent ledger | FR-L3, FR-H2, FR-H6 |
| Disclosure & authorization policy service | FR-H4, FR-A7 |
| Controlled rationale assembler | FR-B4, FR-B6 |
| Service directory service (provenance/states/freshness) | FR-C1, FR-C2, FR-C2a, FR-C2b, NFR-20, R-9 |
| Legal & protocol content service | FR-D6, FR-L4, R-10 |
| Crisis plan service (information assertions) | FR-D4, R-13, NFR-7 |
| Escalation & queue service (operating states) | FR-F7, FR-F8, FR-G4, R-12 |
| Warm-transfer orchestrator | FR-C5 |
| Referral & brief transmission service | FR-C4, FR-C6 |
| Worker console backend | FR-G2, FR-G3, FR-F5, FR-G5 |
| Static crisis-path service (independent) | FR-F6, NFR-2, FR-C3 |
| Kill switch & control plane | FR-L6, FR-L8 |
| Continuation-token service | FR-A1, FR-A8, FR-L7 |
| Youth safeguarding path | FR-I1–FR-I5 |
| Immutable audit store + version stamping | FR-K1, NFR-17, NFR-17a |
| Coupled-metrics reporting | FR-K2, FR-K2a, FR-K3 |
| Bias-audit pipeline | FR-E5, R-3 |
| Shadow / A-B harness | FR-K6 |
| Incident management | FR-K4 |
| Jurisdiction config service | NFR-18, FR-A3, FR-A4, FR-E2 |
| Edge/channel plane + accessibility adapters | FR-A1, FR-A4, FR-A5, FR-A6, FR-A7, NFR-10, NFR-11 |
| Canadian multi-region + independent fallback tier | FR-H3, NFR-1–NFR-4 |

---

## 15. Architecture decision records

Condensed ADRs for the decisions with the largest downstream consequences.

**ADR-1 — The LLM is an untrusted proposer behind a deterministic policy core.**
*Context:* FR-L1 requires that the model never hold final authority over consequential actions. *Decision:* Split the system into an orchestration plane (model) and a deterministic safety core (policy services), with a single tool broker as the only path between them. *Consequences:* Prompt injection cannot escalate privilege; the model becomes swappable and rollback-safe; adds a broker hop to every consequential action (accepted latency cost, within NFR budgets). *Alternatives rejected:* prompt-only guardrails (not robust to injection, not auditable).

**ADR-2 — Autonomous emergency contact is realized as an absent capability, not a disabled rule.**
*Context:* FR-F4, §13.1. *Decision:* Ship no autonomous EMS/911 tool in pilot/GA; add the Emergency-action guard as defence in depth. *Consequences:* Machine-initiated police/EMS contact is structurally impossible; accepts marginally higher theoretical under-response risk (a governed trade-off per §13.1); any future capability is a separately approved product change. *Alternatives rejected:* autonomous contact with a confidence gate (reproduces the exact harm the system exists to prevent).

**ADR-3 — An independent static crisis path with no model or directory dependency.**
*Context:* FR-F6, NFR-2, FR-C3. *Decision:* Deploy a small, independently scaled service reachable directly from the edge. *Consequences:* Enables degraded-mode availability above full-system availability; guarantees "never 911-or-nothing" even under total agent failure; requires maintaining a separate pre-approved content set. *Alternatives rejected:* graceful degradation within the same stack (shared failure domains defeat the purpose).

**ADR-4 — Consent is a fail-closed ledger lookup, never a model inference.**
*Context:* FR-L3, FR-H2. *Decision:* All consent-gated actions require a matching, unexpired, scoped ledger record; the model cannot write consent or infer it. *Consequences:* Referrals/disclosures fail closed by default; strong audit story; adds friction when a valid record is missing (intended). *Alternatives rejected:* treating conversational agreement as consent (unverifiable, unsafe, non-compliant).

**ADR-5 — Prohibited triage inputs are excluded at the feature schema, not just at policy.**
*Context:* FR-E7, §13.2, R-3. *Decision:* Criminal-history, immigration-status, and police-contact features are absent from the triage input contract; reintroduction requires a schema change visible in change control. *Consequences:* Data-lineage review can *prove* exclusion; blocks silent reintroduction during tuning; accepts a deliberate sensitivity trade-off made explicit and governed. *Alternatives rejected:* filtering these features in policy only (too easy to bypass in model tuning).

**ADR-6 — Crisis-plan and reported facts are stored as attributed information assertions.**
*Context:* FR-D4, R-13, §8.2. *Decision:* Every fact retains author, source, verification, consent, effective date, and dispute status; conflicts stay attributed and safety-relevant ones trigger human review. *Consequences:* Carer-authored data is never mistaken for PID wishes or verified fact; richer data model and UI. *Alternatives rejected:* last-write-wins fact storage (silently resolves conflicts, unsafe).

**ADR-7 — Identity is opt-in; continuation uses explicit expiring tokens.**
*Context:* FR-A2, FR-H2, FR-L7. *Decision:* Anonymous by default; linking requires explicit action; no caller-ID/device/IP-based identity. *Consequences:* Protects the P4 populations the system exists to serve; per-operation assurance levels required; slightly more friction on resume. *Alternatives rejected:* metadata-based session linking (silent surveillance risk).

---

## 16. Open architectural questions

These inherit or extend the FRS's open items (§13.3) and must be resolved before the corresponding build phase.

| ID | Question | Depends on FRS item | Needed by |
|---|---|---|---|
| AQ-1 | Concrete triage-logic artefact format and the runtime contract between the Assessment state machine and the Triage policy service | Q-3, Q-5 | Before build |
| AQ-2 | Hazard-screen implementation for the Turn pre-processor and its false-negative budget within the 5 s constraint | FR-B0, Q-4 | Before build |
| AQ-3 | Consent-ledger schema, expiry semantics, and revocation propagation across in-flight actions | Q-10, FR-L3 | Before build |
| AQ-4 | Service-directory freshness-class thresholds and critical-correction suspension SLA (the `[target]` in FR-C2a) | Q-13 | Before build |
| AQ-5 | Static crisis-path content ownership, per-jurisdiction dataset, and independent deploy pipeline | FR-F6 | Before pilot |
| AQ-6 | Escalation operating-state thresholds, mutual-aid routing, and maximum-wait representations | Q-14, FR-F8 | Before pilot |
| AQ-7 | Per-operation assurance levels for continuation, plan access/edit, referral, export, deletion | Q-15, FR-L7 | Before build |
| AQ-8 | Referral schema and per-partner adapter model with at least one MCRT | Q-8, FR-C4 | Before pilot |
| AQ-9 | De-escalation brief format and confirmed-receipt handling per police service | Q-9, FR-C6 | Before pilot |
| AQ-10 | Retention engine rules per data class and jurisdiction | Q-10, FR-H7 | Before build |
| AQ-11 | Indigenous-data classification tagging and framework-specific storage/access routing | §8.2, FR-E2 | Before build |
| AQ-12 | SaMD classification and its effect on the change-control and validation architecture | Q-7, NFR-14 | Before build |
| AQ-13 | Classified change-control matrix wired to the release-gating pipeline | Q-16, FR-L8 | Before build |
| AQ-14 | Whether/how a future autonomous emergency-contact capability could ever be architected under independent approval | Q-17, §13.1 | Post-pilot only |

---

*End of document. Version 0.1 — Initial architecture draft. Traces to CARE-LINK-FRS-001 v1.1. Not approved for safety-critical build.*
