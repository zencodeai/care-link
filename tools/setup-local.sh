#!/usr/bin/env bash
# Create the reproducible local tooling environment and enable repository hooks.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON_BIN="${PYTHON_BIN:-python3}"

cd "$ROOT"
"$PYTHON_BIN" -m venv .venv
.venv/bin/python -m pip install --requirement tools/requirements.txt
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit

echo "Local environment ready: .venv"
echo "Git hooks enabled from: .githooks"
