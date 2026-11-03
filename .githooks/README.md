# Git hooks

Repo-tracked hooks enforce the model gate and tooling unit suite at commit time.
Bootstrap each clone once:

```bash
./tools/setup-local.sh
```

The bootstrapper creates `.venv/`, installs the exact versions from
`tools/requirements.txt`, configures `core.hooksPath`, and enables the hook. Override
the interpreter only when needed, for example `PYTHON_BIN=python3.12
./tools/setup-local.sh`.

The hook is tracked with its executable bit set; every clone still runs the bootstrapper
once because the virtual environment and Git hook-path setting are local state.

## `pre-commit`

1. Runs `tools/gate.py`. If any **hard** check fails (schema validity, requirement
   completeness vs source, invariant verbatim fidelity, trace resolution, statement
   fidelity, question source coverage, generator execution, or generated-file drift)
   the commit is **blocked**. Modality (R3) is a warning, not a block.
2. Runs the tooling `unittest` suite.
3. The gate rebuilds `generated/` in a temporary replica and compares exact paths and
   bytes. It does not rewrite or stage the working tree. Run
   `.venv/bin/python tools/regenerate.py` explicitly when artifacts need refreshing.

Emergency bypass (records nothing — use only in a real incident and note why):

```bash
git commit --no-verify
```

## Notes / limitations

- The gate validates the **working tree**, not the staged snapshot. For this repo's
  full-tree commits (`git add -A`) that is equivalent; if you ever stage a partial
  change, run `.venv/bin/python tools/gate.py` against the staged state yourself.
- `operations-log.md` is compared against `HEAD` while model/tooling inputs are dirty,
  and against `HEAD^` in a clean tree, preserving its intentional one-commit-behind
  behavior after a commit.
