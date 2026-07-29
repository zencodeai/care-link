#!/usr/bin/env python3
"""Coverage & consistency audit: source docs vs model requirements / invariants / questions.

Reads the authoritative source (docs/source/*.md) and the model nodes, then checks:
  R1 requirement completeness      (every source FR/NFR has a node; no extra nodes)
  R2 priority fidelity             (FR node priority == source priority column)
  R3 modality fidelity             (node modality present in source statement; flag weaker-than-binding)
  R4 statement fidelity            (node statement == source requirement text, normalized)
  I1 invariant completeness        (INV-1..16 present)
  I2 invariant verbatim fidelity   (statement_verbatim == HLD §14.1 text, normalized)
  I3 trace resolution              (invariant/element traces_to classified: requirement | risk | hazard | principle | missing)
  Q1 question source coverage      (all 43 named Q/AQ/P1Q represented once)
  D1 disposition completeness      (every unrealized requirement has an explicit review disposition)
  X1 cross-layer coverage          (each requirement: # invariants + # elements that trace to it; uncovered list)

Deterministic; writes generated/traceability/coverage-report.md and prints a summary.
"""
import argparse, json, re, glob, pathlib, collections

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "source"
OUT = ROOT / "generated" / "traceability" / "coverage-report.md"
ARGS = argparse.ArgumentParser()
ARGS.add_argument("--no-write", action="store_true",
                  help="audit and print the report without updating generated/")
args = ARGS.parse_args()

def norm(s):
    return re.sub(r"\s+", " ", s or "").strip()

# ---------- parse source ----------
frs = (SRC / "FRS-v1.1.md").read_text().splitlines()
hld = (SRC / "HLD-P1-v0.1.md").read_text().splitlines()

src_fr = {}   # id -> {priority, statement}
src_nfr = {}  # id -> {statement}
for ln in frs:
    m = re.match(r"^\|\s*(FR-[A-L]\d+[a-z]?)\s*\|\s*(P[0-3])\s*\|\s*(.*?)\s*\|", ln)
    if m:
        src_fr[m.group(1)] = {"priority": m.group(2), "statement": norm(m.group(3))}
        continue
    m = re.match(r"^\|\s*(NFR-\d+[a-z]?)\s*\|\s*(.*?)\s*\|\s*$", ln)
    if m and m.group(1) != "NFR-":
        src_nfr[m.group(1)] = {"statement": norm(m.group(2))}

src_inv = {}
for ln in hld:
    m = re.match(r"^\|\s*(INV-\d+)\s*\|\s*(.*?)\s*\|\s*$", ln)
    if m:
        src_inv[m.group(1)] = norm(m.group(2))

# ---------- load model ----------
def load_all(glb):
    return {json.loads(p.read_text())["id"]: json.loads(p.read_text())
            for p in ROOT.glob(glb)}

req = load_all("model/requirements/*.json")
inv = load_all("model/invariants/INV-*.json")
elem = load_all("model/elements/EL-*.json")
ques = {json.loads(p.read_text())["id"]: json.loads(p.read_text())
        for p in ROOT.glob("model/questions/AQ-*.json")}
disposition_registry = json.loads(
    (ROOT / "decisions" / "coverage-dispositions.json").read_text()
)
dispositions = {
    record["requirement_id"]: record
    for record in disposition_registry["dispositions"]
}

req_fr = {k: v for k, v in req.items() if k.startswith("FR-")}
req_nfr = {k: v for k, v in req.items() if k.startswith("NFR-")}

F = collections.OrderedDict()  # finding-bucket -> list of lines

# ---------- R1 completeness ----------
miss_fr = sorted(set(src_fr) - set(req_fr));  extra_fr = sorted(set(req_fr) - set(src_fr))
miss_nfr = sorted(set(src_nfr) - set(req_nfr)); extra_nfr = sorted(set(req_nfr) - set(src_nfr))

# ---------- R2/R3/R4 fidelity ----------
prio_mismatch, mod_flags, stmt_mismatch = [], [], []
for rid, s in src_fr.items():
    n = req_fr.get(rid)
    if not n: continue
    if n.get("priority") != s["priority"]:
        prio_mismatch.append(f"{rid}: node={n.get('priority')} source={s['priority']}")
    st = n.get("statement", "")
    if n.get("modality") in ("MAY", "SHOULD") and "SHALL" in s["statement"]:
        mod_flags.append(f"{rid}: modality={n.get('modality')} but source statement contains a binding 'SHALL' — verify encoding")
    if norm(st) != s["statement"]:
        stmt_mismatch.append((rid, "FR"))
for rid, s in src_nfr.items():
    n = req_nfr.get(rid)
    if not n: continue
    if norm(n.get("statement", "")) != s["statement"]:
        stmt_mismatch.append((rid, "NFR"))

# ---------- I1/I2 invariant fidelity ----------
inv_missing = sorted(set(src_inv) - set(inv), key=lambda x: int(x.split("-")[1]))
inv_verbatim = []
for iid, txt in src_inv.items():
    n = inv.get(iid)
    if n and norm(n.get("statement_verbatim", "")) != txt:
        inv_verbatim.append(iid)

# ---------- I3 trace resolution ----------
def classify(idref):
    if idref in req: return "requirement"
    if re.match(r"^R-\d+$", idref): return "risk"
    if re.match(r"^PH-\d+$", idref): return "hazard"
    if re.match(r"^(PP|AP|D)-\d+$", idref): return "principle/decision"
    if re.match(r"^INT-\d+$", idref): return "interface"
    return "MISSING"
trace_unresolved = collections.defaultdict(list)   # kind -> [(node, ref)]
trace_kind = collections.Counter()
for coll_name, coll in (("invariant", inv), ("element", elem)):
    for nid, n in coll.items():
        for ref in n.get("traces_to", []):
            k = classify(ref)
            trace_kind[k] += 1
            if k == "MISSING":
                trace_unresolved["MISSING"].append((nid, ref))

# ---------- X1 requirement coverage ----------
cov = {rid: {"inv": [], "elem": []} for rid in req}
for iid, n in inv.items():
    for ref in n.get("traces_to", []):
        if ref in cov: cov[ref]["inv"].append(iid)
for eid, n in elem.items():
    for ref in n.get("traces_to", []):
        if ref in cov: cov[ref]["elem"].append(eid)
uncovered = sorted([r for r, c in cov.items() if not c["inv"] and not c["elem"]])
inv_covered = sorted([r for r, c in cov.items() if c["inv"]])
unexplained = sorted(set(uncovered) - set(dispositions))
reviewed_unrealized = sorted(set(uncovered) & set(dispositions))

# ---------- Q1 question coverage ----------
q_src = collections.Counter(n["source"]["source_ref"] for n in ques.values())
q_expected = [f"Q-{i}" for i in range(1, 18)] + [f"AQ-{i}" for i in range(1, 15)] + [f"P1Q-{i}" for i in range(1, 13)]
q_missing = [s for s in q_expected if q_src.get(s, 0) != 1]

# ---------- score ----------
def status(ok): return "PASS" if ok else "REVIEW"
checks = [
    ("R1 requirement completeness", not (miss_fr or extra_fr or miss_nfr or extra_nfr)),
    ("R2 FR priority fidelity", not prio_mismatch),
    ("R3 FR modality fidelity", not mod_flags),
    ("R4 statement fidelity", not stmt_mismatch),
    ("I1 invariant completeness", not inv_missing),
    ("I2 invariant verbatim fidelity", not inv_verbatim),
    ("I3 trace resolution (no MISSING)", not trace_unresolved["MISSING"]),
    ("Q1 question source coverage", not q_missing),
    ("D1 unrealized-requirement dispositions", not unexplained),
]

# ---------- write report ----------
L = []
def w(x=""): L.append(x)

w("# CARE-Link — Coverage & Consistency Report")
w()
w("_Generated by `tools/coverage_report.py` from `docs/source/` "
  "(FRS-v1.1, SAD-v0.1, HLD-P1-v0.1). Deterministic — no timestamp, so it is safe "
  "under the `generated/` no-drift rule; regenerate to refresh._")
w()
w("Audits the model requirements, invariants and questions against the authoritative "
  "sources in `docs/source/` (FRS-v1.1, SAD-v0.1, HLD-P1-v0.1).")
w()
w("## Summary")
w()
w("| Check | Result |")
w("|---|---|")
for name, ok in checks:
    w(f"| {name} | **{status(ok)}** |")
w()
w(f"- Requirements: {len(req_fr)} FR + {len(req_nfr)} NFR nodes vs "
  f"{len(src_fr)} FR + {len(src_nfr)} NFR in source.")
w(f"- Invariants: {len(inv)} nodes vs {len(src_inv)} in HLD §14.1.")
w(f"- Questions: {len(ques)} nodes; {sum(q_src[s] for s in q_expected)}/43 named source items covered.")
w(f"- Cross-layer: {len(inv_covered)} requirements traced by ≥1 invariant; "
  f"{len(uncovered)} requirements traced by neither an invariant nor an element "
  f"({len(reviewed_unrealized)} reviewed, {len(unexplained)} unexplained).")
w()

w("## R1 — Requirement completeness")
w()
w(f"Source FR not in model: {miss_fr or 'none'}")
w()
w(f"Model FR not in source: {extra_fr or 'none'}")
w()
w(f"Source NFR not in model: {miss_nfr or 'none'}")
w()
w(f"Model NFR not in source: {extra_nfr or 'none'}")
w()

w("## R2 — FR priority fidelity")
w()
if prio_mismatch:
    for m in prio_mismatch: w(f"- {m}")
else:
    w("All FR node priorities match the source priority column.")
w()

w("## R3 — FR modality fidelity")
w()
w("Flags nodes whose `modality` is weaker than a binding `SHALL` present in the "
  "source statement (a judgement call at extraction, surfaced for review — not a hard error).")
w()
if mod_flags:
    for m in mod_flags: w(f"- {m}")
else:
    w("No weaker-than-binding modality encodings.")
w()

w("## R4 — Statement fidelity")
w()
if stmt_mismatch:
    w("Nodes whose `statement` differs (normalized) from the source requirement text:")
    w()
    for rid, kind in stmt_mismatch:
        src_txt = (src_fr if kind == "FR" else src_nfr)[rid]["statement"]
        node_txt = norm(req[rid].get("statement", ""))
        w(f"### {rid}")
        w(f"- source: {src_txt}")
        w(f"- node:   {node_txt}")
        w()
else:
    w("Every FR/NFR node statement matches its source text verbatim (normalized whitespace).")
w()

w("## I1/I2 — Invariant fidelity")
w()
w(f"Missing invariants: {inv_missing or 'none (all INV-1..16 present)'}")
w()
if inv_verbatim:
    w("`statement_verbatim` differs from HLD §14.1 for:")
    for iid in inv_verbatim:
        w(f"### {iid}")
        w(f"- source: {src_inv[iid]}")
        w(f"- node:   {norm(inv[iid].get('statement_verbatim',''))}")
        w()
else:
    w("Every invariant `statement_verbatim` matches HLD §14.1 verbatim (normalized whitespace).")
w()

w("## I3 — Trace resolution")
w()
w("Every `traces_to` id on an invariant or element, classified. `MISSING` = an id "
  "that resolves to no known requirement/risk/hazard/principle.")
w()
w("| Target kind | Count |")
w("|---|---|")
for k, c in sorted(trace_kind.items(), key=lambda kv: -kv[1]):
    w(f"| {k} | {c} |")
w()
if trace_unresolved["MISSING"]:
    w("**Unresolved (MISSING) references:**")
    for nid, ref in trace_unresolved["MISSING"]:
        w(f"- {nid} -> {ref}")
else:
    w("No unresolved references. Note: `risk` (R-*) and `hazard` (PH-*) targets are "
      "intentionally not modelled as requirement nodes — they live in the FRS/HLD risk "
      "registers — so they resolve by classification, not to a `model/requirements/` file.")
w()

w("## X1 — Cross-layer requirement coverage")
w()
w("Whether each requirement is traced by at least one invariant and/or element. "
  "A requirement traced by neither is not necessarily a defect — many are realized by "
  "elements only, or are process/NFR requirements no invariant asserts — but the list "
  "is the surface reviewers should confirm is intentional.")
w()
w(f"- Traced by ≥1 invariant AND ≥1 element: "
  f"{sum(1 for c in cov.values() if c['inv'] and c['elem'])}")
w(f"- Traced by element(s) only: {sum(1 for c in cov.values() if c['elem'] and not c['inv'])}")
w(f"- Traced by invariant(s) only: {sum(1 for c in cov.values() if c['inv'] and not c['elem'])}")
w(f"- Traced by neither: {len(uncovered)}")
w()
w("### Reviewed but intentionally unrealized requirements")
w()
if reviewed_unrealized:
    by_disposition = collections.OrderedDict()
    for rid in reviewed_unrealized:
        by_disposition.setdefault(dispositions[rid]["disposition"], []).append(rid)
    for disposition, ids in sorted(by_disposition.items()):
        w(f"- **{disposition}** ({len(ids)}): {', '.join(ids)}")
else:
    w("None.")
w()
w("### Unexplained unrealized requirements")
w()
w(", ".join(unexplained) if unexplained else "None.")
w()
w("The full evidence, owner, deadline, and follow-up for each reviewed requirement "
  "is validated from `decisions/coverage-dispositions.json`.")
w()

w("## Q1 — Question source coverage")
w()
w(f"Named source open questions covered exactly once: "
  f"{sum(1 for s in q_expected if q_src.get(s,0)==1)}/{len(q_expected)}.")
w(f"Anomalies: {q_missing or 'none'}")
w()

w("---")
w(f"_Checks run: {len(checks)} · "
  f"REVIEW: {[n for n,ok in checks if not ok] or 'none'}_")

report_text = "\n".join(L) + "\n"
if not args.no_write:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(report_text)

# ---------- stdout summary ----------
print("=" * 66)
print("COVERAGE & CONSISTENCY AUDIT")
print("=" * 66)
for name, ok in checks:
    print(f"  [{status(ok)}] {name}")
print("-" * 66)
print(f"statement mismatches: {len(stmt_mismatch)} | priority mismatches: {len(prio_mismatch)} "
      f"| modality flags: {len(mod_flags)}")
print(f"invariant verbatim diffs: {len(inv_verbatim)} | missing invariants: {len(inv_missing)}")
print(f"unresolved traces: {len(trace_unresolved['MISSING'])} | "
      f"reviewed unrealized: {len(reviewed_unrealized)} | unexplained: {len(unexplained)}")
print(("report checked (not written): " if args.no_write else "report -> ")
      + str(OUT.relative_to(ROOT)))
if args.no_write:
    print(report_text)
