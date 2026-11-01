#!/usr/bin/env python3
"""Generate candidate transport inventories; never deploy or grant authority."""

from __future__ import annotations

import argparse
from pathlib import Path

from passive_profiles import inventory, render

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stdout", action="store_true")
    arguments = parser.parse_args()
    value = inventory(ROOT)
    payload = render(value)
    if arguments.stdout:
        print(payload.decode(), end="")
    else:
        output = ROOT / "generated/bindings/passive-profiles.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(payload)
        print(
            f"Passive profiles: {len(value['profiles'])} candidates; no activation or live grants"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
