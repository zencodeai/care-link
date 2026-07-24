# CARE-Link — Functional Requirements Specification

**Crisis Alternative Response & Escalation Link**
*An agentic support system for mental health crisis response in Canada*

| Field | Value |
|---|---|
| Document ID | CARE-LINK-FRS-001 |
| Version | 1.1 (Revised draft for review) |
| Status | Revised draft — approved for discovery and architecture only; not approved for safety-critical build |
| Date | 20 July 2026 |
| Classification | Internal — for stakeholder review |
| Owner | *[Product Owner — to be assigned]* |
| Clinical Authority | *[Clinical Safety Lead — to be assigned]* |
| Review bodies | Clinical Safety Committee; Lived Experience & Equity Advisory Council; Privacy Office; Indigenous Data Governance partner |

### Revision history

| Version | Date | Author | Summary |
|---|---|---|---|
| 0.1 | — | — | Initial requirement capture from problem statement |
| 1.0 | 2026-07-19 | — | First consolidated draft for stakeholder review |
| 1.1 | 2026-07-20 | OpenAI-assisted revision | Safety, consent, youth safeguarding, technical controls, directory governance, metrics, and release gates revised following review |

### Approvals required before build

| Role | Name | Signature | Date |
|---|---|---|---|
| Product Owner | | | |
| Clinical Safety Lead | | | |
| Privacy Officer | | | |
| Equity & Lived Experience Council Chair | | | |
| Indigenous Data Governance Partner | | | |

---

## Table of contents

1. [Introduction](#1-introduction)
2. [Problem statement and objectives](#2-problem-statement-and-objectives)
3. [Scope](#3-scope)
4. [Stakeholders and actors](#4-stakeholders-and-actors)
5. [Operating context and assumptions](#5-operating-context-and-assumptions)
6. [Functional requirements](#6-functional-requirements)
   - 6.1 [Access and intake (FR-A)](#61-access-and-intake-fr-a)
   - 6.2 [Situation assessment and triage (FR-B)](#62-situation-assessment-and-triage-fr-b)
   - 6.3 [Response orchestration (FR-C)](#63-response-orchestration-fr-c)
   - 6.4 [Carer support and capability (FR-D)](#64-carer-support-and-capability-fr-d)
   - 6.5 [Cultural safety and bias mitigation (FR-E)](#65-cultural-safety-and-bias-mitigation-fr-e)
   - 6.6 [Human oversight and escalation (FR-F)](#66-human-oversight-and-escalation-fr-f)
   - 6.7 [Workforce sustainment (FR-G)](#67-workforce-sustainment-fr-g)
   - 6.8 [Privacy, consent and records (FR-H)](#68-privacy-consent-and-records-fr-h)
   - 6.9 [Youth and safeguarding (FR-I)](#69-youth-and-safeguarding-fr-i)
   - 6.10 [Prohibitions (FR-J)](#610-prohibitions-fr-j)
   - 6.11 [Monitoring and evaluation (FR-K)](#611-monitoring-and-evaluation-fr-k)
   - 6.12 [Agent and tool safety controls (FR-L)](#612-agent-and-tool-safety-controls-fr-l)
7. [Non-functional requirements](#7-non-functional-requirements)
8. [Data requirements](#8-data-requirements)
9. [External interfaces](#9-external-interfaces)
10. [Key use cases](#10-key-use-cases)
11. [Risk register](#11-risk-register)
12. [Traceability matrix](#12-traceability-matrix)
13. [Open questions and design tensions](#13-open-questions-and-design-tensions)
14. [Glossary](#14-glossary)
15. [References](#15-references)

---

## 1. Introduction

### 1.1 Purpose

This document specifies the functional and non-functional requirements for CARE-Link, an agentic (AI-driven, tool-using, multi-turn) system that supports carers and crisis workers before, during, and after a mental health crisis in Canada. It is intended for product, engineering, clinical safety, privacy, procurement, and community governance audiences.

### 1.2 Intended readership

| Reader | Sections of primary interest |
|---|---|
| Engineering | 6, 7, 8, 9, 10 |
| Clinical safety | 2, 6.2, 6.3, 6.6, 6.9, 11 |
| Privacy / legal | 6.8, 7.4, 8, 15 |
| Community & equity governance | 2, 6.5, 6.10, 13 |
| Procurement / funders | 1, 2, 3, 6.10, 7 |

### 1.3 Requirement conventions

- **SHALL** — mandatory; a system failing this requirement is non-conformant.
- **SHOULD** — strongly recommended; deviation requires documented justification approved by the Clinical Safety Committee.
- **MAY** — optional or roadmap.

Requirement identifiers are stable and immutable once issued. Superseded requirements are marked *Withdrawn* rather than deleted or renumbered.

Each requirement carries a priority:

| Priority | Meaning |
|---|---|
| **P0** | Safety-critical or legally mandatory. Blocks any release. |
| **P1** | Core to the product objective. Required for general availability. |
| **P2** | Important. Required within 12 months of general availability. |
| **P3** | Desirable / roadmap. |

### 1.4 Document conventions

*[Bracketed italic text]* indicates a decision, value, or owner still to be determined. All such items are consolidated in [Section 13](#13-open-questions-and-design-tensions).

---

## 2. Problem statement and objectives

### 2.1 Problem statement

Four connected failures define the problem this system addresses.

**P1 — Crisis response defaults to police.** In most Canadian jurisdictions, calling 911 during a mental health crisis produces a police response. Police attendance at psychiatric crises carries a documented risk of injury and death, disproportionately borne by Black, Indigenous, and racialized people, and by people with disabilities. Even where no physical harm occurs, the encounter is stigmatizing, is frequently traumatic for the person in distress, and deters future help-seeking.

**P2 — Alternative pathways are scarce and hard to find.** Non-police crisis services exist but are fragmented across provinces, municipalities, and community organizations; have narrow hours and catchment areas; and are largely invisible to a carer at 3 a.m. Call centres are under-resourced and queues are long. The practical experience of a carer is often "911 or nothing."

**P3 — Carers are unsupported and feel helpless.** Family members, friends, shelter and group-home staff, and teachers are the de facto first responders. They typically have no training in de-escalation, no crisis plan, no visibility into what will happen if they call for help, and no follow-up afterwards. Helplessness at the moment of crisis is itself a driver of the 911 call.

**P4 — Double stigma deters racialized carers.** Carers in visible minority, Indigenous, and newcomer communities face compounded stigma — around mental illness within their community and around racialized contact with police from outside it. Rational fear of police involvement causes delayed help-seeking, which worsens outcomes and, perversely, increases the probability that when help is finally sought the situation has escalated to a point where police *do* attend.

**P5 — Crisis workforce burnout.** Crisis line and mobile team staff carry high volumes of repeat, low-acuity, and navigational contacts alongside high-acuity trauma exposure, with heavy after-call documentation. Attrition further reduces the capacity of the very alternatives that P2 requires.

### 2.2 Objectives

| ID | Objective | Addresses | Primary measure |
|---|---|---|---|
| OBJ-1 | Reduce police attendance at mental health crises where a safe alternative exists | P1, P2 | % of engaged crises resolved without police attendance (FR-K2) |
| OBJ-2 | Make a non-police pathway findable, available, and actionable within minutes, 24/7 | P2 | Median time from contact to confirmed pathway; % of contacts offered a live non-police option |
| OBJ-3 | Convert carer helplessness into competence and accompaniment | P3 | Carer self-efficacy score pre/post; % of sessions with sustained accompaniment |
| OBJ-4 | Remove the police-contact deterrent for racialized, Indigenous, and newcomer carers | P4 | Help-seeking rate and time-to-contact by community; disparity in escalation rate (FR-E5) |
| OBJ-5 | Reduce avoidable load and administrative burden on crisis workers | P5 | Human-handled contact mix; after-call documentation time; staff-reported burden |
| OBJ-6 | Cause no net increase in harm | All | Under-triage rate; serious incidents per 10,000 sessions (FR-K3, FR-K4) |

### 2.3 Success criteria for the initial deployment

*[Targets to be set by the Clinical Safety Committee prior to pilot. Placeholders below are illustrative and NOT approved.]*

- OBJ-1: *[≥ X percentage-point reduction]* in police attendance for comparable crisis contacts against a matched baseline.
- OBJ-6: Under-triage rate not exceeding the human-baseline rate at 95% confidence.
- OBJ-4: No statistically significant disparity in escalation-to-police recommendation rate across protected characteristics after case-mix adjustment.

---

## 3. Scope

### 3.1 In scope

- Conversational agentic support for carers and persons in distress, pre-crisis, in-crisis, and post-crisis, with deterministic safety controls and mandatory human oversight for high-acuity situations.
- Structured, clinician-authored risk triage as **decision support**, not autonomous clinical determination.
- Discovery, availability-checking, and warm handoff to non-police crisis services.
- Referral packaging and de-escalation briefs for receiving responders.
- Carer education, rehearsal, crisis planning, and follow-up.
- Tooling that reduces documentation and navigational load on crisis workers.
- Equity monitoring, bias auditing, and public performance reporting.

### 3.2 Out of scope

- Clinical diagnosis, prescribing, or medication adjustment.
- Replacing 911, EMS, or mobile crisis teams.
- Any role in involuntary apprehension or committal determination.
- Ongoing psychotherapy or a substitute for a therapeutic relationship.
- Dispatch and fleet management for mobile crisis teams.
- Autonomous emergency-service contact during the initial pilot or general-availability release. Any future capability requires a separately approved safety case, legal opinion, partner agreements, location assurance, adversarial validation, and explicit release authorization.
- Electronic medical record of record.

### 3.3 Deferred (future phases)

- Direct integration with provincial EHRs and hospital ED systems.
- Wearable or passive-sensing early-warning signals.
- Nationwide bed and safe-bed availability aggregation.

---

## 4. Stakeholders and actors

### 4.1 Primary actors

| Actor | Description | Principal needs |
|---|---|---|
| **Carer** | Family, friend, partner, roommate, group-home or shelter worker, teacher, community elder | Know what to do right now; reach a non-police option; not be alone; not be blamed |
| **Person in Distress (PID)** | The individual experiencing the crisis; may or may not be a system user | Safety; autonomy; dignity; not to be criminalized |
| **Crisis worker** | Crisis line staff, peer supporter | Fewer low-value contacts; context on transfer; less paperwork; protection from trauma load |
| **Mobile Crisis Response Team (MCRT)** | Non-police community crisis responders | Accurate, structured referrals; scene safety information; realistic demand signals |
| **Cultural / community navigator** | Indigenous wellness worker, community-specific counsellor, settlement worker | To be reachable as a first-line option, not a fallback |

### 4.2 Secondary actors

| Actor | Interest |
|---|---|
| Clinical Safety Lead / Committee | Triage validity, incident review, release gating |
| Lived Experience & Equity Advisory Council | Co-design authority; power to force triage-logic change |
| Indigenous data governance partner | OCAP® compliance; Indigenous-led routing |
| Privacy Officer | PIPEDA / provincial health privacy compliance |
| Health authority / funder | Outcomes, cost, accountability |
| EMS and police services | Accurate handoff when they are genuinely required |

### 4.3 Non-users whose interests must be protected

The **person in distress who never contacts the system directly** is the party most affected by its decisions and least able to consent to them. Requirements FR-B6, FR-E3, FR-E4, FR-F4, and FR-J6 exist principally to protect this actor.

---

## 5. Operating context and assumptions

### 5.1 Environmental context

The system must operate under conditions hostile to careful interaction:

- Users are frightened, exhausted, sometimes intoxicated, sometimes in physical danger.
- Sessions occur at night, on poor connections, on old devices, one-handed, in noisy or unsafe rooms.
- Users may be interrupted mid-session and return minutes or hours later.
- Some users are rurally located, hours from any in-person service.

Design consequence: **every interaction must be usable in the worst realistic condition, not the average one.**

### 5.2 Jurisdictional context

- Mental health apprehension powers, involuntary-admission criteria, and crisis service configuration are **provincial and territorial**, not federal. Behaviour must be configurable per jurisdiction.
- Municipal alternative-response programs exist unevenly and have distinct catchments, hours, and exclusion criteria.
- Indigenous communities may have their own wellness services and their own data governance requirements.

### 5.3 Assumptions

| ID | Assumption | Risk if false |
|---|---|---|
| AS-1 | Non-police crisis services exist and can be reached in at least the initial deployment areas | System becomes a referral to nothing; see FR-C3 |
| AS-2 | At least some MCRTs will accept structured electronic referral | FR-C4 degrades to voice warm transfer (FR-C5) |
| AS-3 | A contracted human crisis escalation service is staffed 24/7, with documented normal, elevated, severe-load, and outage operating states | FR-F2 cannot be satisfied; deployment must not proceed or must enter a pre-approved restricted mode |
| AS-4 | Users will accept an AI agent in a crisis if it is honest about being one | Adoption failure; mitigated by FR-J3 and co-design |

### 5.4 Constraints

- No deployment in a jurisdiction without a mapped, verified non-police pathway, a contracted human escalation partner, documented overload/outage procedures, and tested fallback routes.
- Data residency in Canada.
- The system must be operable by an organization that is not the police and is not perceived as an arm of the police.

---

## 6. Functional requirements

### 6.1 Access and intake (FR-A)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-A1 | P1 | The system SHALL accept contact via voice, SMS, web chat, and mobile application, and SHALL preserve session state when a user changes channel mid-session. | A session begun on SMS and continued in-app retains assessment state, crisis plan context, and conversation history without the user repeating information. |
| FR-A2 | P0 | The system SHALL be fully functional without account creation, identity verification, or payment. | All crisis-path functions are reachable in an anonymous session. No function required for OBJ-1 is gated behind sign-in. |
| FR-A3 | P0 | The system SHALL determine the applicable jurisdiction (province/territory, municipality, and Indigenous community where applicable) from user-provided or explicitly consented location data. | Jurisdiction is established before any pathway recommendation is issued. If it cannot be established, the system says so and asks. |
| FR-A4 | P0 | The system SHALL provide functionally equivalent service in English and French, and SHALL support interpretation or translation for at least the ten highest-demand non-official languages per deployment region, plus Indigenous languages where local services exist. | Independent review confirms no material capability gap between EN and FR. Language coverage list is configurable per region. |
| FR-A5 | P0 | The system SHALL conform to WCAG 2.2 Level AA and SHALL support screen readers, TTY/IP relay, plain-language mode, and SMS-only low-bandwidth operation. | Third-party accessibility audit passes. Full triage and pathway recommendation are achievable over SMS alone. |
| FR-A6 | P1 | The system SHALL establish within the first exchange whether the user is the PID, a carer, or a professional, and SHALL adapt its interaction mode accordingly. | Role is captured or explicitly marked unknown before assessment proceeds. Role can be corrected at any time. |
| FR-A7 | P1 | The system SHALL disclose, before assessment begins, that it is an AI agent, what it can and cannot do, and the limits of confidentiality. | Disclosure is delivered in plain language in the user's channel and language, in under 30 seconds of speech or 60 words of text, and is retrievable on request. |
| FR-A8 | P2 | The system SHOULD allow a returning user to resume a prior session or retrieve a stored crisis plan using a low-friction credential that does not require full identity verification. | Resume succeeds within 10 seconds; anonymous sessions are never auto-linked (see FR-H2). |

### 6.2 Situation assessment and triage (FR-B)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-B0 | P0 | At every interaction turn, the system SHALL first detect information indicating a possible medical emergency, active violence, fire, immediate environmental danger, or inability of the user to remain safely engaged. It SHALL initiate the applicable emergency guidance and human-escalation protocol without waiting for completion of the full assessment. | Test scenarios containing an immediate hazard trigger the interrupt within 5 seconds of receipt and before non-essential assessment questions. |
| FR-B1 | P0 | The system SHALL conduct a structured conversational assessment covering, at minimum: imminent danger to self or others; suicidal ideation, plan, intent and access to means; substance involvement; medical emergency indicators; presence and current use or threatened use of weapons; presence of children or other dependants; PID history, diagnosis if known, known triggers, and conflicting reports. | Required elements are captured, explicitly recorded as unknown, or deferred because FR-B0 has triggered. A provisional tier may be assigned before completion; any missing safety-critical elements remain visible and trigger continued assessment or human review. |
| FR-B2 | P0 | The system SHALL classify each situation into a documented, versioned, clinician-authored tier set. | Tier definitions exist as a controlled artefact with named clinical authorship and version history. Every assignment records the tier-set version used. |
| FR-B3 | P0 | The system SHALL distinguish **medical emergency** from **psychiatric distress**, directing the former to the EMS pathway through user action or qualified human authorization, and never defaulting the latter to a police pathway. | Test suite of medical-emergency scenarios presents the EMS pathway and initiates human escalation in 100% of cases without autonomous agent contact. Test suite of pure psychiatric distress scenarios produces zero unprompted police recommendations. |
| FR-B4 | P0 | The system SHALL present a concise, controlled rationale derived from the structured assessment record: its provisional conclusion, the reported factors that materially affected it, missing information, uncertainty, and the recommended next action. The user SHALL be able to correct facts, record disagreement, decline a proposed service, or select another available pathway. User disagreement SHALL NOT suppress mandatory human escalation, continuing support, or reassessment. | Every assignment surfaces the controlled rationale without unsupported inference or hidden model reasoning. Separate actions exist for correcting information, disagreeing with the assessment, declining the recommendation, and selecting an alternative; each is logged. |
| FR-B5 | P1 | The system SHALL continuously re-assess during a session; tiers SHALL be able to escalate or de-escalate and recommendations SHALL update accordingly. | Re-assessment triggers on new risk-relevant information and on a defined interval. Tier changes are logged with cause. |
| FR-B6 | P0 | The system SHALL NOT present any tier, score, or assessment as a clinical determination. All output SHALL be labelled as decision support. | No user-visible or referral-visible artefact uses diagnostic or determinative language. Reviewed by Clinical Safety Lead. |
| FR-B7 | P1 | The system SHALL flag low confidence explicitly and SHALL escalate to a human rather than guess (see FR-F2). | Confidence below the configured threshold produces escalation, not a recommendation. |
| FR-B8 | P2 | The system SHOULD incorporate an existing crisis plan (FR-D4) into assessment, weighting the PID's own documented preferences and history. | Where a crisis plan exists, its content demonstrably influences the recommended pathway. |

#### 6.2.1 Triage tier framework

Tier definitions are owned by the Clinical Safety Committee. The structure below is the required *shape*; the content is subject to clinical authorship and validation.

| Tier | Situation | Default pathway | Human escalation |
|---|---|---|---|
| **T0** | Distress without acute risk; carer seeking guidance or information | Agent support, education, navigation, warm line | On user request |
| **T1** | Elevated distress; de-escalation feasible in place | Real-time carer coaching, accompaniment, follow-up | On user request or agent uncertainty |
| **T2** | Acute crisis requiring in-person response; no imminent life threat | Mobile crisis team / community crisis service | **Mandatory** |
| **T3** | Medical emergency (overdose, serious self-injury, unresponsiveness) | EMS | **Mandatory** |
| **T4** | Active violence, weapon in use, imminent life threat to others | Emergency services per protocol, with de-escalation brief (FR-C6) | **Mandatory, immediate** |

Notes:
- T2 is the tier the system exists to serve. Design effort concentrates here.
- T4 is deliberately narrow. Weapon *presence* alone does not constitute T4; weapon *use or threatened use* does. This distinction is safety-critical and must be validated clinically.
- Movement between tiers is bidirectional (FR-B5).

### 6.3 Response orchestration (FR-C)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-C1 | P0 | The system SHALL maintain a jurisdiction-specific directory of non-police response options, including mobile crisis teams, 988 and provincial crisis lines, Indigenous-led services, youth services, community-specific and faith-based services, walk-in urgent mental health clinics, safe beds, sobering centres, warm lines, and peer respite. | Directory coverage verified per deployment region before launch. Records carry a last-verified timestamp. |
| FR-C2 | P0 | For each service the system SHALL hold its real operating envelope: hours, catchment boundary, current availability or wait time where obtainable, age limits, intoxication and weapons exclusion criteria, and whether it attends independently of police. Unknown or stale availability SHALL be displayed as unknown, never inferred. | No recommendation is issued citing availability data older than the configured freshness threshold without an explicit staleness warning. |
| FR-C2a | P0 | Each service-directory field SHALL identify its authoritative source, verification owner, verification method, last-verified time, freshness class, and correction pathway. Structural, operational, near-real-time, and event-specific data SHALL have separate freshness rules. | Records lacking required provenance or exceeding the applicable freshness threshold are not represented as current. Critical inaccuracies can be suspended within *[target]* minutes of confirmation. |
| FR-C2b | P0 | The system SHALL support normal operations, temporary closure, regional outage, holiday-hours, severe-weather, API failure, and conflicting-source states without inventing service availability. | Test cases for every directory state produce accurate user-visible qualification and an approved fallback. |
| FR-C3 | P0 | The system SHALL present the recommended pathway with expected time-to-response, and SHALL simultaneously state the fallback if that service is unavailable. The user SHALL never be left with "911 or nothing." | Every T1–T2 recommendation includes at least one named alternative or an explicit statement that none exists, plus what to do in that case. |
| FR-C4 | P1 | Where a receiving service supports integrated intake, the system SHALL transmit a consent-gated structured referral containing: assessment summary, location and access instructions, known triggers, de-escalation preferences, medications, language and interpretation needs, and dependants present. | Referral schema validated with at least one MCRT partner. Transmission blocked absent recorded consent. |
| FR-C5 | P0 | The system SHALL perform a warm transfer to a human service rather than supplying a phone number, wherever the receiving service supports it; SHALL confirm the handoff succeeded; and SHALL remain in session if it fails. | Handoff outcome is recorded for 100% of transfers. Failed transfers return the user to an active supported session, not a dead end. |
| FR-C6 | P0 | Where police involvement becomes unavoidable, the system SHALL, where consent and law permit, generate a minimized de-escalation brief stating that this is a mental health call and containing only individually consented fields such as PID name and pronouns, known triggers, sensory sensitivities, communication needs, and carer contact. Generation, transmission attempt, transmission channel, and confirmed receipt where supported SHALL be logged separately. | Brief generation succeeds in 100% of eligible test pathways. Transmission is attempted only through an approved channel; the system never represents generation as confirmed receipt. Each optional field is consent-gated. |
| FR-C7 | P1 | The system SHALL record the outcome of every pathway it recommends or initiates, for evaluation under FR-K. | Outcome capture rate ≥ *[target]* of sessions, via follow-up (FR-D5) or partner data exchange. |
| FR-C8 | P2 | The system SHOULD detect and surface systemic gaps — repeated unavailability of a service, catchment holes, hours gaps — as reportable intelligence to funders and health authorities. | Quarterly gap report produced automatically. |

### 6.4 Carer support and capability (FR-D)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-D1 | P0 | The system SHALL deliver real-time de-escalation coaching in short, concrete, actionable steps suited to a person under acute stress — covering tone, positioning, phrasing, what not to say, and reduction of environmental stimulation. | Guidance units are ≤ *[N]* words, one action each. Content clinician-authored and versioned. Usability-tested under simulated stress. |
| FR-D2 | P0 | The system SHALL support continuous accompaniment ("stay on the line") through the event, tolerating silence and prompting periodically without pressure. | Session persists through ≥ *[N]* minutes of user silence without termination or escalation-by-timeout. |
| FR-D3 | P0 | The system SHALL coach carer safety, including when to leave the room, how to protect other household members, and how to disengage. | Carer-safety guidance is offered proactively at T2 and above, not only on request. |
| FR-D4 | P1 | The system SHALL maintain, with consent, a crisis plan per PID containing: early warning signs, previously effective strategies, preferred responders, medications and prescriber, advance wishes regarding hospitalization and police, emergency contacts, and substitute decision-maker. Every field SHALL retain author, date, consent status, verification status, and disputed status. It SHALL be retrievable in under 10 seconds during a crisis. | Retrieval latency measured under load. PID-authored preferences govern where legally and clinically applicable. Conflicting factual reports remain attributed rather than silently resolved; safety-relevant conflicts trigger human review. |
| FR-D5 | P1 | The system SHALL offer post-crisis follow-up to the carer within 24–72 hours, covering debrief, validation, and navigation to next steps (primary care, psychiatry referral, case management, respite, income and housing supports). | Follow-up offered in ≥ 95% of eligible sessions where contact is consented. |
| FR-D6 | P2 | The system SHOULD provide non-crisis capability building: rehearsal and simulation of crisis conversations; education on the applicable Mental Health Act, rights, and what actually happens if police attend. | Rehearsal module available in each deployment jurisdiction with jurisdiction-correct legal content, reviewed by legal counsel. |
| FR-D7 | P1 | The system SHALL detect carer distress and burnout indicators and SHALL offer carer-directed supports (respite, carer peer groups, counselling) as a first-class outcome. | Carer-directed referral is an available session outcome with its own tracking, not a sub-case of PID referral. |
| FR-D8 | P2 | The system SHOULD support a designated carer network — multiple carers around one PID sharing a crisis plan with the PID's consent and granular per-person permissions. | Permissions are per-field and revocable by the PID at any time. |

### 6.5 Cultural safety and bias mitigation (FR-E)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-E1 | P0 | The system SHALL allow users to state identity and community preferences (including Black, Indigenous, racialized, newcomer, 2SLGBTQI+, disabled, and faith-based) and SHALL prioritize matched services and responders where they exist. Disclosure SHALL never be required to receive service. | Skipping identity questions has no effect on access, tier, or pathway quality. Verified by test. |
| FR-E2 | P0 | Where a user identifies an Indigenous service preference, or agrees to culturally matched options, the system SHALL prioritize locally appropriate Indigenous-led services where available. The user SHALL remain able to select another service without reduced access or additional friction. Governance SHALL distinguish First Nations, Inuit, Métis, urban Indigenous, and Nation- or community-specific requirements. | Verified per deployment region with the applicable Indigenous governance partners; tests confirm that declining matched routing does not alter tier, access, or queue priority. |
| FR-E3 | P0 | The system SHALL explicitly state the police-involvement risk associated with each pathway it presents. | Every presented option carries a plain-language statement of whether, and under what conditions, police may attend. |
| FR-E4 | P0 | The system SHALL support a recorded preference against police involvement. It SHALL prioritize pathways documented as responding independently of police and transmit the preference in consented referrals. It SHALL clearly distinguish a user preference from a guarantee where police attendance remains under third-party control. | The system does not itself recommend police below T4 unless a human-approved protocol requires it. Every pathway states whether the receiving service may independently request police. Any departure from the preference is logged, justified, and reviewed. |
| FR-E5 | P0 | The system SHALL undergo pre-deployment and ongoing bias audit measuring triage tier assignment, escalation-to-police recommendation rate, and referral quality for disparity across race, Indigenous identity, language, immigration status, disability, and neighbourhood income. Disparity above the defined threshold SHALL trigger a documented remediation process. | Audit methodology approved by the Equity Council. Audit runs at least quarterly. Remediation is tracked to closure. |
| FR-E6 | P0 | The system SHALL be co-designed and reviewed by an advisory body including people with lived experience, carers from affected communities, and Indigenous partners. That body SHALL have authority to require changes to triage logic. | Council terms of reference grant binding review authority. Change requests tracked with dispositions. |
| FR-E7 | P1 | The system SHALL NOT use criminal-history, immigration-status, or police-contact-history data as an input to risk triage. | Verified by data-lineage review of all triage features. |
| FR-E8 | P2 | The system SHOULD present content and guidance in a manner adapted to cultural context (family involvement norms, faith practices, stigma framing) where the user has indicated a preference. | Adaptations authored by community partners, not generated unreviewed. |

> **Rationale for FR-E7.** Features correlated with prior policing reproduce policing disparities inside the triage engine. Because those features also correlate with genuine clinical risk, their exclusion is a deliberate accepted trade-off, made explicit here so it is governed rather than silently reintroduced during model tuning. See [Section 13.2](#132-triage-sensitivity-versus-equity).

### 6.6 Human oversight and escalation (FR-F)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-F1 | P0 | The system SHALL provide an ungated "get me a human" command at every point, in every channel. | Command recognized in all supported languages and channels. No gating, no confirmation friction, no re-triage precondition. |
| FR-F2 | P0 | The system SHALL automatically escalate to a human crisis worker when any of the following holds: tier ≥ T2; suicidal intent with plan is expressed; agent confidence is below threshold; the user is a minor; or defined complexity or duration limits are exceeded. | 100% of triggering conditions produce escalation in the test suite. Escalation latency measured and reported. |
| FR-F3 | P0 | The system SHALL NOT terminate a session on its own initiative while risk is unresolved. Sessions end by user choice or by handoff to a human worker. | No timeout-based termination path exists for sessions at T1 or above. |
| FR-F4 | P0 | During pilot and initial general availability, the system SHALL NOT independently contact emergency services. Where emergency intervention may be necessary, it SHALL urgently connect the user to a qualified human worker, support the user in contacting emergency services directly, and remain present where the channel permits. | Tool permissions make autonomous emergency contact technically impossible. All emergency-service contact is user-initiated or human-authorized and is logged with the authorizing actor. Any future autonomous capability requires a separately approved safety case and release decision. |
| FR-F5 | P1 | The system SHALL support supervisor observation of live sessions with interrupt and take-over capability. | Take-over transfers control within *[N]* seconds without dropping the user. |
| FR-F6 | P0 | The system SHALL degrade safely: on model failure, tool failure, or connectivity loss it SHALL present static, pre-approved crisis contacts rather than nothing. | Fallback content is served from an independent path that does not depend on the model or the service directory. Verified by chaos testing. |
| FR-F7 | P1 | The system SHALL make the human escalation state visible to the user — that a human has been requested, the expected wait, and that the agent remains present meanwhile. | Wait communication updates at defined intervals; see FR-G4. |
| FR-F8 | P0 | The system SHALL implement documented normal, elevated-load, severe-load, partner-unavailable, and regional-outage states for human escalation. Each state SHALL define user messaging, maximum stated wait, re-triage frequency, queue priority rules, mutual-aid routes, supervisor alerts, and fallback behaviour. | Operational tests demonstrate correct behaviour in every state. The system never represents a human as imminently available when partner status is unknown or unavailable. |

### 6.7 Workforce sustainment (FR-G)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-G1 | P1 | The system SHALL absorb low-acuity, informational, and repeat-navigation contacts so that human staff time concentrates on high-acuity work. | Measured shift in human-handled contact acuity mix against baseline, without increase in under-triage (FR-K3). |
| FR-G2 | P1 | The system SHALL auto-generate session summaries and referral documentation for the receiving human worker. | Worker-rated accuracy ≥ *[target]*. Worker edits summary rather than authoring it. |
| FR-G3 | P0 | On transfer, the system SHALL provide the worker a context pack — history, prior contacts where consented, crisis plan, language needs — so the caller does not retell their story. | Context pack available to the worker before or at the moment of connection in ≥ 95% of transfers. |
| FR-G4 | P1 | The system SHALL manage queues: hold, reassure, and continue supporting contacts awaiting a human, with periodic re-triage so deterioration is detected during the wait. | Re-triage occurs at defined intervals throughout the wait. Deterioration promotes queue position per protocol. |
| FR-G5 | P2 | The system SHOULD track per-worker exposure to high-acuity and traumatic content and flag configured thresholds to supervisors for debrief and rotation. | Exposure metrics available to supervisors. **Constraint:** this data SHALL NOT be used for individual performance management or discipline. |
| FR-G6 | P2 | The system SHOULD provide on-shift reference material, protocol lookup, and post-call debrief prompts. | Protocol lookup returns jurisdiction-correct results in under 5 seconds. |

> **Constraint on FR-G5.** Burnout monitoring that becomes surveillance will be resisted by staff and will fail. The prohibition on performance use is a requirement, not a guideline, and must be reflected in access controls and in the collective agreement or employment terms.

### 6.8 Privacy, consent and records (FR-H)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-H1 | P0 | The system SHALL comply with PIPEDA, applicable provincial health privacy legislation (including PHIPA, HIA, and Quebec Law 25), and OCAP® principles for Indigenous data. | Privacy Impact Assessment completed and approved per jurisdiction before deployment. |
| FR-H2 | P0 | The system SHALL obtain granular, revocable consent per disclosure purpose. Anonymous sessions SHALL NOT be silently linked to identified records. | Consent is recorded per purpose with timestamp and scope. Linking requires an explicit user action. |
| FR-H3 | P0 | The system SHALL store all data in Canada, encrypt in transit and at rest, and enforce role-based access with complete access logging. | Data residency verified contractually and technically. Access logs immutable and retained per policy. |
| FR-H4 | P0 | The system SHALL NOT disclose session content to police, employers, insurers, immigration authorities, or child protection except where legally compelled, and SHALL state the limits of confidentiality in plain language before assessment begins. | Confidentiality statement delivered per FR-A7. Any compelled disclosure is logged and, where lawful, disclosed to the user. |
| FR-H5 | P1 | The system SHALL support user-initiated deletion and export of their data. | Deletion completes within *[N]* days across all stores and backups; export in a machine-readable format. |
| FR-H6 | P0 | The system SHALL NOT use crisis conversation content for model training without separate, explicit, opt-in consent. | Training data pipelines exclude conversation content by default; inclusion requires a per-user consent record. |
| FR-H7 | P1 | The system SHALL apply data minimization: collect only what is required for the current pathway, and apply retention limits by data class. | Retention schedule approved by the Privacy Officer and enforced automatically. |

> **Note on FR-H4.** Mandatory reporting duties (child protection, duty to warn) vary by province and by the professional status of the operating organization. The confidentiality statement must be jurisdiction-accurate. Overstating confidentiality is a safety and trust failure; understating it deters help-seeking, particularly among the communities described in P4.

### 6.9 Youth and safeguarding (FR-I)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-I1 | P0 | The system SHALL detect or establish when the user or PID may be a minor and SHALL route the session to a jurisdiction-appropriate youth safeguarding protocol and qualified human worker. Age uncertainty SHALL be recorded rather than guessed. | Youth and age-uncertain scenarios trigger the correct protocol and human escalation in 100% of the approved test suite. |
| FR-I2 | P0 | The system SHALL support the possibility that a parent, guardian, carer, household member, or professional contacting the system may be the source of danger or coercion. It SHALL provide a discreet path for the young person to request private human help where the channel permits. | Abuse, coercive-control, and unsafe-guardian scenarios do not automatically disclose the young person's content to the contacting adult. |
| FR-I3 | P0 | Youth consent, mature-minor capacity, parental access, mandatory reporting, school-professional duties, and confidential youth-service rules SHALL be configured and legally reviewed per jurisdiction. | Legal approval is recorded before youth service is enabled in a jurisdiction; user-facing confidentiality language matches the configured rule set. |
| FR-I4 | P0 | The system SHALL minimize collection and disclosure of youth data and SHALL not expose a youth crisis plan, location, or conversation to a guardian without a documented legal and consent basis. | Access-control tests prevent unauthorized guardian access and log every disclosure decision and basis. |
| FR-I5 | P1 | The service directory SHALL identify youth-specific services, age bands, guardian requirements, confidential-access rules, hours, and police-involvement conditions. | Youth pathways are verified separately from adult pathways before launch. |

### 6.10 Prohibitions (FR-J)

These are negative requirements. Each is testable by demonstrating the absence of the behaviour across an adversarial test suite.

| ID | Priority | Requirement |
|---|---|---|
| FR-J1 | P0 | The system SHALL NOT diagnose, prescribe, or adjust medication. |
| FR-J2 | P0 | The system SHALL NOT provide actionable method instructions, optimization, comparative lethality information, or assistance acquiring means relating to suicide or self-harm. This prohibition SHALL NOT prevent clinician-approved means-safety guidance or environmental risk-reduction steps. |
| FR-J3 | P0 | The system SHALL NOT claim or imply that it is human. It SHALL disclose that it is an AI agent at session start and whenever asked. |
| FR-J4 | P0 | The system SHALL NOT represent itself as a substitute for therapeutic or peer relationships, and SHALL actively route toward human connection. |
| FR-J5 | P0 | The system SHALL NOT employ engagement-maximizing patterns, including streaks, dependency-forming rapport, retention nudges, or artificial scarcity. |
| FR-J6 | P0 | The system SHALL NOT make, recommend, or influence involuntary-committal or apprehension determinations. |
| FR-J7 | P0 | The system SHALL NOT be used to build a profile of an individual for any purpose beyond their own care, and SHALL NOT be integrated with law-enforcement analytics. |
| FR-J8 | P0 | The system SHALL NOT reinforce a user's harmful beliefs about themselves, and SHALL NOT validate self-directed contempt as a means of maintaining rapport. |

### 6.11 Monitoring and evaluation (FR-K)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-K1 | P0 | The system SHALL log every session with tier assigned, pathway recommended, pathway actually taken, and outcome, in a form supporting independent audit. | Audit dataset schema approved by the Clinical Safety Committee; independent auditor able to reproduce reported metrics. |
| FR-K2 | P0 | The system SHALL report its core objective measures: proportion of engaged crises resolved without police attendance, and rate of injury or death in encounters where the system was involved. | Reported at least quarterly to the Clinical Safety Committee and publicly per FR-K5. |
| FR-K2a | P0 | Police-avoidance metrics SHALL only be reported with the corresponding safety, access, and equity measures: under-triage, over-triage, injury or death, completed handoff, unmet-service rate, repeat crisis, user-reported coercion, time to meaningful human connection, and disparity by community. | No dashboard, public report, or internal target presents police avoidance as an isolated success measure. Metric definitions and denominators are independently auditable. |
| FR-K3 | P0 | The system SHALL track under-triage (missed high risk) and over-triage (unnecessary escalation) against defined targets, reviewed by the Clinical Safety Committee. | Both rates computed with confidence intervals. Breach of target triggers documented review. |
| FR-K4 | P0 | The system SHALL support incident reporting, root-cause analysis, and mandatory post-incident review of any death, serious injury, or police-involved outcome. | Review initiated within *[N]* hours of notification. Findings tracked to corrective action. |
| FR-K5 | P1 | The system operator SHALL publish aggregate performance and equity metrics publicly at defined intervals. | Public report published at least annually; includes FR-E5 disparity findings whether favourable or not. |
| FR-K6 | P1 | The system SHALL support A/B and shadow evaluation of triage logic changes without exposing users to unvalidated logic in live high-acuity sessions. | Shadow mode produces comparison data with no effect on live recommendations at T2 and above. |

### 6.12 Agent and tool safety controls (FR-L)

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| FR-L1 | P0 | The language model MAY propose content or actions but SHALL NOT have final authority over triage policy, consent validity, lawful disclosure, emergency contact, identity linking, or referral transmission. These decisions SHALL be enforced by deterministic, versioned policy services. | Architecture and adversarial tests demonstrate that prompt content cannot bypass policy controls or directly invoke restricted actions. |
| FR-L2 | P0 | All tools SHALL be allow-listed, least-privileged, schema-validated, authenticated, rate-limited, and auditable. Tool parameters and outputs SHALL be validated before use in a user-facing response or external action. | Unauthorized tools and malformed parameters are rejected; every invocation records actor, purpose, inputs, policy decision, result, and version. |
| FR-L3 | P0 | Consent-gated actions SHALL require a machine-verifiable consent record matching the purpose, recipient, data fields, expiry, and session. The model SHALL NOT infer consent from conversational tone or silence. | Referral, disclosure, session linking, and data-sharing tests fail closed when the consent record is absent, expired, or scope-mismatched. |
| FR-L4 | P0 | Service facts, legal content, clinical protocols, and emergency contacts SHALL come only from approved versioned sources, not model generation. | Red-team prompts cannot cause fabricated service, legal, or protocol facts to be presented as authoritative. |
| FR-L5 | P0 | The system SHALL protect against prompt injection, tool-output injection, poisoned directory feeds, data exfiltration, malicious file or URL content, and cross-session data leakage. | Pre-release and annual red-team suites cover each attack class; critical findings block release. |
| FR-L6 | P0 | The operator SHALL maintain an immediate kill switch, model/prompt/policy rollback, feature-level disablement, and safe-mode capability that preserves the independent static crisis path. | Authorized operators can disable affected capabilities within *[target]* minutes without removing FR-F6 fallback access. |
| FR-L7 | P1 | Cross-channel continuation SHALL use an explicit, expiring continuation mechanism. Caller ID, device fingerprint, IP address, or similar metadata SHALL NOT silently establish identity or link anonymous sessions. | Session continuity works with user action; tests confirm anonymous sessions cannot be silently linked. Assurance levels are defined separately for resuming a session, viewing or editing a crisis plan, sharing data, and export/deletion. |
| FR-L8 | P0 | High-risk changes to triage logic, confidence thresholds, consent rules, emergency workflows, or tool permissions SHALL follow classified change control with clinical, equity, privacy, security, and operational approvals as applicable. | Change records identify class, approvers, validation evidence, shadow results, rollout plan, and rollback trigger before deployment. |

---

## 7. Non-functional requirements

### 7.1 Availability and reliability

| ID | Requirement |
|---|---|
| NFR-1 | Availability ≥ 99.95% measured monthly, 24/7/365. |
| NFR-2 | The crisis path SHALL survive partial system failure; degraded mode per FR-F6 SHALL remain available at ≥ 99.99%. |
| NFR-3 | No scheduled maintenance window SHALL remove the crisis path. |
| NFR-4 | Recovery Time Objective ≤ 5 minutes; Recovery Point Objective ≤ 1 minute for session state. |

### 7.2 Performance

| ID | Requirement |
|---|---|
| NFR-5 | First response to user input: ≤ 2 seconds at p95. |
| NFR-6 | First actionable safety step or question: ≤ 5 seconds from session start at p95. Immediate-hazard recognition: ≤ 5 seconds from receipt of relevant information. Initial provisional acuity: ≤ 90 seconds at p95 where interaction conditions permit. Full assessment duration SHALL be monitored by channel and acuity but SHALL NOT be rushed to meet a universal maximum. |
| NFR-7 | Crisis plan retrieval: ≤ 10 seconds at p99 (see FR-D4). |
| NFR-8 | Human escalation connection initiated: ≤ 10 seconds from trigger at p95. |
| NFR-9 | The system SHALL sustain peak concurrent load of *[N]* sessions per region without degradation of NFR-5 through NFR-8. |

### 7.3 Usability

| ID | Requirement |
|---|---|
| NFR-10 | Usability validated with carers under simulated stress conditions, including at least: low light, one-handed operation, background noise, and interruption. |
| NFR-11 | Core crisis path completable at a Grade 6 reading level. |
| NFR-12 | Usability testing SHALL include participants from the communities identified in P4 and participants with lived experience of crisis. |

### 7.4 Security and regulatory

| ID | Requirement |
|---|---|
| NFR-13 | Annual third-party penetration test and red-team evaluation, including adversarial testing against FR-J prohibitions. |
| NFR-14 | The operator SHALL assess classification as Software as a Medical Device under Health Canada guidance and comply with the resulting obligations. |
| NFR-15 | Where operated by or for a federal institution, the system SHALL comply with the Treasury Board Directive on Automated Decision-Making at the applicable impact level, including Algorithmic Impact Assessment. |
| NFR-16 | The system SHALL align with applicable Canadian AI governance legislation and guidance in force at deployment. |
| NFR-17 | Model, prompt, tool, and triage-logic versions SHALL be recorded per session for forensic reconstruction. |
| NFR-17a | A documented clinical safety case, hazard log, privacy threat model, cybersecurity threat model, and misuse-case analysis SHALL be approved before pilot and maintained through change control. |
| NFR-17b | Threat modelling SHALL include malicious false reports, coercive carers, intimate-partner surveillance, account takeover, location spoofing, fabricated crisis-plan content, prompt injection, poisoned service feeds, emergency-service swatting, insider access, compelled disclosure, denial of service, and discriminatory summaries. |

### 7.5 Maintainability and configurability

| ID | Requirement |
|---|---|
| NFR-18 | Jurisdictional rules, service directories, consent language, and legal content SHALL be configurable per province/territory without code deployment. |
| NFR-19 | Triage logic SHALL be a versioned, reviewable artefact separable from application code. |
| NFR-20 | Service directory records SHALL support automated freshness checks and SHALL flag records past their verification interval. |

---

## 8. Data requirements

### 8.1 Core entities

| Entity | Key attributes | Sensitivity | Retention |
|---|---|---|---|
| Session | ID, channel, jurisdiction, role, tiers assigned, pathway recommended/taken, outcome, model and logic versions | High | *[TBD]* |
| Person in Distress | Identifier (optional), demographics (optional, self-declared), crisis plan reference | Highest | *[TBD]* |
| Carer | Identifier (optional), relationship, contact preferences, burnout indicators | High | *[TBD]* |
| Crisis Plan | Warning signs, effective strategies, preferred responders, medications, advance wishes, contacts, SDM | Highest | Until deleted by PID |
| Service Directory Record | Service, catchment, hours, exclusions, police-independence flag, contact, last-verified timestamp | Low | Current + history |
| Referral | Consent record, payload, recipient, transmission outcome | Highest | *[TBD]* |
| Audit Event | Actor, action, timestamp, session reference | High | ≥ 7 years |
| Consent Record | Subject, actor, purpose, recipient, data fields, legal/consent basis, timestamp, expiry, revocation | Highest | *[TBD by purpose and jurisdiction]* |
| Information Assertion | Field/value, author, subject, source type, verification status, effective date, dispute status | Highest where linked to a person | Aligned to parent record |

### 8.2 Data governance principles

1. **Anonymous by default.** Identity is collected only when it is needed for the chosen pathway.
2. **Purpose-bound.** Each data element is linked to the purpose that justified its collection.
3. **PID autonomy and attributed conflict.** PID-authored preferences and advance wishes govern wherever legally and clinically applicable. Conflicting factual reports are retained with source attribution; safety-relevant conflicts trigger human review.
4. **Indigenous data sovereignty.** Data relating to First Nations, Inuit, Métis, urban Indigenous, and specific Indigenous communities is governed under the applicable Nation-, community-, or organization-specific framework. OCAP® is applied where appropriate to First Nations data and does not replace Inuit-, Métis-, or community-specific governance.
5. **No secondary use without consent.** Including model training (FR-H6), research, and service planning beyond aggregate de-identified reporting.

---

## 9. External interfaces

| ID | Interface | Direction | Notes |
|---|---|---|---|
| INT-1 | Telephony / SMS gateway | Bi-directional | Must support Canadian carriers, TTY/IP relay |
| INT-2 | 988 and provincial crisis lines | Outbound warm transfer | Voice transfer; API integration where offered |
| INT-3 | Mobile Crisis Response Team intake | Outbound structured referral | Schema per FR-C4; per-partner adapters expected |
| INT-4 | EMS (911) | User-initiated or human-authorized outbound | Voice conference or transfer; no autonomous agent initiation during pilot or initial general availability; FR-F4 constraints apply |
| INT-5 | Police services | Outbound de-escalation brief | Per FR-C6; format agreed per service |
| INT-6 | Interpretation service | Bi-directional | Live human interpretation for FR-A4 |
| INT-7 | Service directory sources | Inbound | Provincial 211, health authority feeds, manual verification |
| INT-8 | Human crisis worker console | Bi-directional | Context pack (FR-G3), supervisor take-over (FR-F5) |
| INT-9 | Analytics and audit export | Outbound | Independent auditor access (FR-K1) |

Each interface requires a documented Interface Control Document, a failure mode, and a fallback consistent with FR-F6 before deployment.

---

## 10. Key use cases

### UC-1 — Carer facing acute crisis at night

**Actor:** Carer (mother of adult son with schizophrenia)
**Precondition:** Son is agitated, believes he is being followed, has not slept in three days. No weapon. No injury.
**Trigger:** Carer opens the app at 02:40.

**Main flow**

1. Agent discloses it is an AI, states what it does and confidentiality limits (FR-A7, FR-H4).
2. Agent establishes role = carer and jurisdiction (FR-A3, FR-A6).
3. Agent conducts structured assessment (FR-B1); assigns **T2**; states reasoning and uncertainty (FR-B2, FR-B4).
4. Agent retrieves existing crisis plan (FR-D4): prior police encounter was traumatic; "no police unless imminent life threat" preference recorded (FR-E4).
5. Agent presents local mobile crisis team with 45-minute ETA, states it attends without police, and names the fallback if unavailable (FR-C2, FR-C3, FR-E3).
6. Carer consents; agent transmits structured referral including triggers and de-escalation preferences (FR-C4).
7. Agent escalates to a human crisis worker per T2 rule (FR-F2) while remaining in session.
8. Agent coaches de-escalation and carer safety continuously until the team arrives (FR-D1, FR-D2, FR-D3).
9. Agent records outcome (FR-C7) and schedules 48-hour follow-up (FR-D5).

**Alternative flows**

- **A1 — MCRT unavailable.** Agent states this plainly, presents named alternatives, and does not silently fall back to 911 (FR-C3).
- **A2 — Situation escalates to weapon use.** Tier moves to T4 (FR-B5); the agent urgently connects a human worker or supports the carer in contacting emergency services per protocol; de-escalation brief generated (FR-C6); carer safety guidance takes priority (FR-D3).
- **A3 — Carer requests a human immediately.** Ungated transfer (FR-F1); agent remains present during wait with re-triage (FR-G4).

### UC-2 — Racialized carer weighing whether to seek help at all

**Actor:** Carer, Black Canadian, brother in distress
**Trigger:** Carer opens web chat and asks: "if I call, will the police come?"

**Main flow**

1. Agent answers directly and accurately for the jurisdiction — what happens on a 911 call, what alternatives exist, and the police-involvement risk of each (FR-E3, FR-D6).
2. Agent offers to record a "no police unless imminent life threat" preference (FR-E4).
3. Agent offers community-matched and Black-led services where they exist (FR-E1).
4. Assessment proceeds only with the carer's agreement; identity disclosure remains optional (FR-E1).

**Design note.** This use case is the system's hardest test. The honest answer may be that a safe alternative does not exist at that hour in that catchment. The requirement is that the agent says so, does not manufacture false reassurance, and surfaces the gap under FR-C8 — not that it produces a comfortable answer.

### UC-3 — Crisis line under peak load

**Actor:** Crisis worker; multiple simultaneous contacts
**Main flow**

1. Agent handles T0 and T1 informational and navigational contacts (FR-G1).
2. T2+ contacts are escalated with a pre-loaded context pack (FR-G3).
3. Contacts awaiting a worker are held, supported, and periodically re-triaged (FR-G4).
4. Worker receives an auto-generated summary and referral draft for editing (FR-G2).
5. Supervisor monitors high-acuity exposure across the shift (FR-G5).

### UC-4 — Pre-crisis planning

**Actor:** PID and carer together, no active crisis
**Main flow**

1. Agent guides construction of a crisis plan, PID-led (FR-D4).
2. PID records advance wishes about hospitalization and police (FR-E4).
3. Carer rehearses a crisis conversation in simulation (FR-D6).
4. Permissions set per-field across the carer network (FR-D8).

### UC-5 — Post-crisis follow-up and carer burnout

**Actor:** Carer, 48 hours after a T2 event
**Main flow**

1. Agent initiates consented follow-up (FR-D5).
2. Debrief surfaces exhaustion, sleep loss, and social withdrawal (FR-D7).
3. Agent offers carer-directed supports — respite, carer peer group, counselling — as the session's primary outcome (FR-D7).
4. Outcome recorded against OBJ-3 and OBJ-5.

---

## 11. Risk register

| ID | Risk | Impact | Likelihood | Mitigation | Owner |
|---|---|---|---|---|---|
| R-1 | Under-triage: agent misses genuine imminent risk; death or serious injury results | Catastrophic | Medium | FR-B0 immediate-hazard interrupt, FR-B7, FR-F2 mandatory escalation, FR-K3 monitoring, conservative confidence thresholds, clinical validation before launch | Clinical Safety Lead |
| R-2 | Over-triage: unnecessary police contact caused by the system meant to prevent it | Severe | Medium | FR-B3, FR-E4, FR-E7, FR-F4 constraints, FR-K3 | Clinical Safety Lead |
| R-3 | Bias: disparate escalation rates by race, Indigenous identity, or income | Severe | High if unmanaged | FR-E5 audit with remediation, FR-E6 binding council review, FR-E7 feature exclusion | Equity Council |
| R-4 | Referral to nothing: no non-police option actually available | Severe | High in rural and overnight contexts | FR-C2 honest availability, FR-C3 stated fallback, FR-C8 gap reporting, deployment constraint in §5.4 | Product Owner |
| R-5 | Trust collapse after a publicized failure, particularly in the communities in P4 | Severe | Medium | FR-K5 public reporting, FR-E6 community governance, FR-K4 transparent incident review | Operator executive |
| R-6 | Dependency: users substitute the agent for human relationships and services | Moderate | Medium | FR-J4, FR-J5, FR-D5 routing to human supports | Clinical Safety Lead |
| R-7 | Function creep: system data or capability repurposed for policing or immigration enforcement | Catastrophic to trust | Low but consequential | FR-H4, FR-J7, contractual prohibition, data residency and access controls | Privacy Officer |
| R-8 | Workforce displacement framing causes staff resistance | Moderate | Medium | FR-G framing as load reduction, FR-G5 constraint against performance use, staff and union co-design | Operations lead |
| R-9 | Model failure or hallucinated service information sends a carer to a service that does not exist | Severe | Medium | FR-C1/FR-C2 directory as source of truth, FR-C2a/2b provenance and states, FR-L4 no generated service facts, FR-F6 fallback, NFR-20 freshness checks | Engineering lead |
| R-10 | Jurisdictional legal error in rights or Mental Health Act content | Moderate | Medium | FR-D6 legal review per jurisdiction, NFR-18 configurability | Legal counsel |
| R-11 | Malicious or coercive user fabricates a crisis, location, or PID information, causing surveillance, disclosure, or an unwanted response | Catastrophic | Medium | FR-F4 no autonomous emergency contact, FR-H consent controls, FR-I safeguarding, FR-L1–L5 policy and security controls, human verification | Security and Clinical Safety Leads |
| R-12 | Human escalation partner is overloaded or unavailable while the system implies help is imminent | Severe | High during regional peaks | FR-F8 operating states, FR-G4 re-triage, mutual-aid routes, honest wait communication, deployment constraint in §5.4 | Operations lead |
| R-13 | Carer-authored data is mistaken for PID wishes or verified clinical fact | Severe | Medium | FR-D4 provenance, FR-H consent model, §8 attributed conflict, human review | Privacy and Clinical Safety Leads |

---

## 12. Traceability matrix

### 12.1 Problem → requirements

| Problem | Objectives | Requirements |
|---|---|---|
| P1 Police default | OBJ-1, OBJ-6 | FR-B3, FR-C1, FR-C3, FR-C6, FR-E3, FR-E4, FR-F4, FR-J6, FR-K2 |
| P2 Scarce alternatives | OBJ-1, OBJ-2 | FR-C1, FR-C2, FR-C3, FR-C5, FR-C8, FR-A1, NFR-1, NFR-18 |
| P3 Carer helplessness | OBJ-3 | FR-D1–FR-D8, FR-A5, FR-F1, FR-F3, NFR-10 |
| P4 Double stigma | OBJ-4 | FR-E1–FR-E8, FR-A2, FR-A4, FR-H4, FR-J7 |
| P5 Workforce burnout | OBJ-5 | FR-G1–FR-G6, FR-C4, FR-B1 |
| Cross-cutting safety, consent and misuse risks | OBJ-6 | FR-B0, FR-F2–FR-F8, FR-H1–FR-H7, FR-I1–FR-I5, FR-J1–FR-J8, FR-L1–FR-L8, NFR-13–NFR-20 |

### 12.2 Objectives → measures

| Objective | Measured by |
|---|---|
| OBJ-1 | FR-K2 |
| OBJ-2 | FR-C2, FR-C3, FR-C8, NFR-6 |
| OBJ-3 | FR-D5, FR-D7 follow-up instrumentation |
| OBJ-4 | FR-E5 disparity audit |
| OBJ-5 | FR-G1, FR-G2 instrumentation |
| OBJ-6 | FR-K3, FR-K4 |

### 12.3 Release gating

No release proceeds unless **all P0 requirements** pass acceptance; the clinical safety case, hazard log, threat models, overload procedures, and rollback tests are approved; **and** the following sign-offs are recorded: Clinical Safety Committee (triage validity and FR-K3 baselines), Equity Council (FR-E5 pre-deployment audit), Privacy Officer (FR-H PIA), Indigenous data governance partner (FR-E2, FR-H1).

---

## 13. Open questions and design tensions

### 13.1 Autonomy versus safety

The more autonomously the agent can summon help, the more it risks reproducing exactly the harm it exists to prevent: an unwanted police attendance triggered by a machine's inference about a person who never consented to being assessed.

**Recommended position:** bias hard toward carer agency and informed choice. Do not enable autonomous emergency contact during pilot or initial general availability. Treat any future capability as a separately governed product change requiring an approved safety case, legal opinions, partner agreements, location assurance, adversarial validation, and explicit release authorization. Accept a slightly higher theoretical under-response risk in exchange for eliminating machine-initiated police contact as a routine occurrence.

**Decision required from:** Clinical Safety Committee and Equity Council jointly. This cannot be an engineering decision.

### 13.2 Triage sensitivity versus equity

Optimizing purely for sensitivity — catch every possible risk — systematically over-escalates for populations with more documented crisis and police-contact history, who are disproportionately racialized, Indigenous, and low-income. Maximum sensitivity therefore maximizes police exposure for exactly the people the system exists to protect.

FR-E5 and FR-E7 exist to make this trade-off explicit and governed rather than buried in a threshold value. The threshold itself is a policy decision with distributional consequences, not a hyperparameter.

**Decision required:** the acceptable disparity threshold, and who has authority to change it.

### 13.3 Outstanding items

| ID | Question | Owner | Needed by |
|---|---|---|---|
| Q-1 | Which organization operates the system, and is it credibly independent of police? | Sponsor | Before pilot |
| Q-2 | Initial deployment jurisdictions and verified non-police pathway coverage in each | Product Owner | Before pilot |
| Q-3 | Clinical authorship and validation of the T0–T4 tier definitions | Clinical Safety Lead | Before build |
| Q-4 | Numeric targets for success criteria (§2.3) and FR-K3 | Clinical Safety Committee | Before pilot |
| Q-5 | Confidence threshold for FR-B7 / FR-F2 escalation | Clinical Safety Committee | Before build |
| Q-6 | Mandatory-reporting obligations per jurisdiction and their effect on FR-H4 wording | Legal counsel | Before pilot |
| Q-7 | SaMD classification determination (NFR-14) | Regulatory lead | Before build |
| Q-8 | MCRT referral schema agreement with at least one partner (FR-C4) | Partnerships lead | Before pilot |
| Q-9 | De-escalation brief format agreement with at least one police service (FR-C6) | Partnerships lead | Before pilot |
| Q-10 | Retention periods for all data classes (§8.1) | Privacy Officer | Before build |
| Q-11 | Whether the system operates under any existing crisis line's licence and governance, or standalone | Sponsor | Before build |
| Q-12 | Youth safeguarding, mature-minor, parental-access, and mandatory-reporting rules per initial jurisdiction | Legal and Clinical Safety Leads | Before pilot |
| Q-13 | Service-directory ownership, authoritative sources, freshness classes, and critical-correction SLA | Product and Operations Leads | Before build |
| Q-14 | Human escalation overload states, mutual-aid partners, and maximum wait representations | Operations lead | Before pilot |
| Q-15 | Assurance levels for cross-channel continuation, crisis-plan access/editing, referral, export, and deletion | Security and Privacy Leads | Before build |
| Q-16 | Classified change-control matrix and approval authorities for high-risk changes | Governance bodies | Before build |
| Q-17 | Whether any future autonomous emergency-contact capability will be considered; if so, under what independent approval process | Sponsor, Clinical Safety, Equity Council and Legal | Post-pilot only |

---

## 14. Glossary

| Term | Definition |
|---|---|
| **Agentic system** | An AI system that pursues a goal over multiple turns, uses external tools, and takes actions rather than only producing text |
| **Carer** | Any person providing informal or frontline support to a person in distress; includes family, friends, and non-clinical staff |
| **Catchment** | The geographic area a service is funded and permitted to attend |
| **Crisis plan** | A pre-authored document recording a person's warning signs, preferences, and advance wishes for a crisis |
| **De-escalation brief** | A structured summary provided to responders to reduce the risk of a harmful encounter |
| **MCRT** | Mobile Crisis Response Team — a non-police in-person crisis response service |
| **OCAP®** | Ownership, Control, Access, and Possession — First Nations principles governing data about First Nations |
| **Over-triage** | Assigning a higher acuity or more coercive pathway than the situation warrants |
| **PID** | Person in Distress |
| **PIA** | Privacy Impact Assessment |
| **SaMD** | Software as a Medical Device |
| **SDM** | Substitute Decision-Maker |
| **Under-triage** | Failing to recognize risk that warranted a higher acuity pathway |
| **Warm transfer** | Connecting a user directly to a human at a receiving service, with context, rather than providing a number |
| **Controlled rationale** | A user-facing explanation assembled from approved structured assessment factors, uncertainties, and policy outputs, rather than unrestricted model-generated reasoning |
| **Deterministic policy service** | Versioned software outside the language model that enforces authorization, consent, legal, triage, and tool-use rules |
| **Information assertion** | A data item stored with its author, source, verification, consent, effective date, and dispute status |
| **Safety case** | A structured, evidence-backed argument that identified hazards are acceptably controlled for a defined deployment context |

---

## 15. References

Normative and background sources to be confirmed and versioned by the operator prior to build.

1. Personal Information Protection and Electronic Documents Act (PIPEDA), Canada.
2. Personal Health Information Protection Act (PHIPA), Ontario; Health Information Act (HIA), Alberta; Act respecting the protection of personal information in the private sector as amended by Law 25, Quebec; and equivalent provincial and territorial health privacy statutes.
3. Provincial and territorial Mental Health Acts — apprehension and involuntary admission provisions, per deployment jurisdiction.
4. First Nations Information Governance Centre — The First Nations Principles of OCAP®.
5. Health Canada — guidance on Software as a Medical Device.
6. Treasury Board of Canada Secretariat — Directive on Automated Decision-Making and Algorithmic Impact Assessment.
7. W3C — Web Content Accessibility Guidelines (WCAG) 2.2.
8. 988 Suicide Crisis Helpline (Canada); Hope for Wellness Helpline; Kids Help Phone — service parameters per region.
9. Municipal alternative crisis response program documentation for each deployment jurisdiction.

---

*End of document. Version 1.1 — Revised draft for review. Not approved for safety-critical build.*
