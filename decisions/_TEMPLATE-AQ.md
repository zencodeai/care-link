<!--
  TEMPLATE — Architectural Open Question.
  Copy to  decisions/AQ-<n>-<kebab-slug>.md , then fill in.
  An AQ stays VISIBLE in the model with a `needed_by` phase while open (AGENTS.md §5, §13).
  Closing an AQ requires a DECISION RECORD (an ADR), not an edit: author the ADR, then set
  status/closed/closed_by here and write the Resolution — but keep the Question text intact
  for history. IDs are stable and never reused.
  Do NOT invent a value for a source [TBD]/[target]: it stays open here (AGENTS.md §12).
  Delete this comment block and every <ANGLE-BRACKET> placeholder before committing.
-->
---
id: AQ-<n>
status: open                # open | closed
question: <one-line question>
owner: <role / name accountable for resolving it>
needed_by: <phase>          # e.g. Before build | Before pilot | M4 | Post-pilot (SAD §16 / HLD §18)
depends_on: []              # source items this hinges on: Q-<n>, FR-*, NFR-*, or "<doc> §<ref>"
affects: []                 # model node ids blocked by or referencing this AQ (INV-*, EL-*, FR-*, contracts…)
blocks: []                  # concrete things gated on this, e.g. "promotion above demo", "milestone M4"
closed_by: null             # REQUIRED when status=closed: the ADR-<n> that resolves it (AGENTS.md §5)
opened: <YYYY-MM-DD>
closed: null                # <YYYY-MM-DD> when closed
---

# AQ-<n> — <short question>

## Question

<The full statement of what is undecided.>

## Why it is open

<What specifically is unresolved. If this tracks a bracketed [TBD]/[target]/[N] in the
source documents, name the exact value and where it appears. Per AGENTS.md §12, do not
fill it with a helpful default — leave it unresolved and list it here.>

## Options under consideration

- **<option A>** — <implication / trade-off>
- **<option B>** — <implication / trade-off>

<!-- If the source documents conflict on this point, record BOTH positions attributed
     (a conflicting-sources state), never a silent winner (AGENTS.md §12). -->

## Impact if unresolved by `needed_by`

<What is blocked or must run in a degraded/restricted mode. Which invariants or
requirements cannot be discharged, and whether it blocks a gate or a milestone.>

## Resolution

<!-- Leave blank while open.
     To close: author an ADR that decides this, then set status: closed, closed, and
     closed_by in the front-matter, and summarise the outcome here with a link to the ADR.
     Do not alter the Question or Why-it-is-open sections — append, don't rewrite. -->

_Open._
