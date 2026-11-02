#!/usr/bin/env python3
"""Explicitly refresh every generated artifact in dependency order."""
from __future__ import annotations

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMMANDS = (
    "validate_authority.py",
    "coverage_report.py",
    "build_invariant_tests.py",
    "build_p4_contracts.py",
    "build_data_access_policy.py",
    "build_passive_profiles.py",
    "build_diagrams.py",
    "build_assurance_report.py",
    "build_traceability.py",
    "operations_digest.py",
)


def main() -> int:
    for script in COMMANDS:
        result = subprocess.run([sys.executable, str(ROOT / "tools" / script)], cwd=ROOT)
        if result.returncode:
            print(f"regeneration stopped: {script} failed", file=sys.stderr)
            return result.returncode
    print("regenerated all artifacts under generated/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
