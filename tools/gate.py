#!/usr/bin/env python3
"""Release/pre-commit gate: run every model check and fail on any hard inconsistency.

Aggregates the existing validators plus the coverage audit into one exit code, so a
single command decides whether the model is releasable (PP-2: every claim is a test).

Hard checks (block): schema validity of every node; requirement/invariant/question
cross-reference integrity; requirement completeness vs source; invariant verbatim
fidelity; trace resolution; statement fidelity; question source coverage; generator
success; and exact generated-artifact fidelity.

Soft checks (warn only): FR modality encoding (R3) — a documented judgement call.

Usage: python3 tools/gate.py   ->   exit 0 (pass) / 1 (blocked)
"""
import subprocess, sys, json, glob, pathlib, re

# Dependency preflight: fail fast with one clean message (not a traceback) so the
# pre-commit hook tells the user exactly what to install, before running anything.
try:
    import jsonschema  # noqa: F401  (used here and by the validators this gate runs)
except ImportError:
    sys.exit(
        "ERROR: missing dependency 'jsonschema' (>=4.18).\n"
        "  Install it for this python3:  pip3 install --user -r tools/requirements.txt\n"
        "  (or: pip3 install --user 'jsonschema>=4.18')\n"
        "  Then re-run the commit."
    )

ROOT = pathlib.Path(__file__).resolve().parent.parent
HARD = {"R1", "R2", "R4", "I1", "I2", "I3", "Q1", "D1"}   # coverage summary rows that block
SOFT = {"R3"}

def run(script, *args):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / script), *args],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr

fail, warn = [], []

# 1. registry + questions validators (exit 0 required)
validators = (
    ("validate_registry.py", ()),
    ("validate_questions.py", ()),
    ("validate_authority.py", ("--no-write",)),
    ("validate_contracts.py", ()),
    ("validate_data.py", ()),
    ("validate_policies.py", ()),
    ("validate_bindings.py", ()),
    ("validate_dispositions.py", ()),
)
for s, args in validators:
    code, out = run(s, *args)
    tag = "PASS" if code == 0 else "FAIL"
    print(f"[{tag}] {s}")
    if code != 0:
        fail.append(s)
        print("\n".join("      " + l for l in out.strip().splitlines()[-6:]))

# 2. requirements validate against schema
from jsonschema import Draft202012Validator as _D
_V = _D(json.load(open(ROOT / "model/meta/requirement.schema.json")))
bad = [pathlib.Path(f).name for f in glob.glob(str(ROOT / "model/requirements/*.json"))
       if list(_V.iter_errors(json.load(open(f))))]
print(f"[{'PASS' if not bad else 'FAIL'}] requirements schema ({len(bad)} invalid)")
if bad: fail.append(f"requirements schema: {bad}")

# 2b. execute the committed INV-5 test. Exact generator fidelity is checked below.
r = subprocess.run([sys.executable, str(ROOT / "generated/tests/test_inv5.py")],
                   capture_output=True, text=True)
ok = r.returncode == 0
print(f"[{'PASS' if ok else 'FAIL'}] generated INV-5 test")
if not ok:
    fail.append("INV-5 test")
    print("\n".join("      " + l for l in (r.stdout + r.stderr).strip().splitlines()))

# 3. coverage audit -> parse its in-memory report without writing generated/
code, report = run("coverage_report.py", "--no-write")
if code != 0:
    print("[FAIL] coverage_report.py")
    fail.append("coverage_report.py")
summary = dict(re.findall(r"\|\s*(R\d|I\d|Q\d|D\d)[^|]*\|\s*\*\*(PASS|REVIEW)\*\*\s*\|", report))
missing_summary = sorted((HARD | SOFT) - set(summary))
if missing_summary:
    print(f"[FAIL] coverage summary missing checks: {missing_summary}")
    fail.append(f"coverage summary missing checks: {missing_summary}")
for cid, res in sorted(summary.items()):
    hard = cid in HARD
    ok = res == "PASS"
    tag = "PASS" if ok else ("FAIL" if hard else "WARN")
    print(f"[{tag}] coverage {cid} = {res}")
    if not ok:
        (fail if hard else warn).append(f"coverage {cid}")

# 4. Rebuild all generated outputs in a temporary replica and compare exact trees.
code, out = run("check_generated.py")
print(f"[{'PASS' if code == 0 else 'FAIL'}] generated artifact drift")
if code != 0:
    fail.append("generated artifact drift")
    print("\n".join("      " + line for line in out.strip().splitlines()))

print("-" * 60)
if warn:
    print(f"WARNINGS (non-blocking): {warn}")
if fail:
    print(f"GATE BLOCKED — {len(fail)} hard failure(s): {fail}")
    sys.exit(1)
print("GATE PASSED — all hard checks green" + (f" ({len(warn)} warning(s))" if warn else ""))
