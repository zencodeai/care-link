# Git hooks

Repo-tracked hooks that enforce the model gate at commit time. `core.hooksPath` is
per-clone local config (not committed), so enable it **once per clone**:

```bash
pip3 install --user -r tools/requirements.txt   # the gate needs jsonschema>=4.18
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit                    # git only runs hooks that are executable
```

Install the dependency into the **same `python3` the hook runs** (verify with
`python3 -c "import jsonschema; print(jsonschema.__version__)"`). If macOS reports an
"externally-managed-environment" error, either keep `--user` (usually allowed) or use
a virtualenv whose `python3` is on the hook's PATH.

Once the file is committed with its executable bit set, other clones only need the
`git config` line.

## `pre-commit`

1. Runs `tools/gate.py`. If any **hard** check fails (schema validity, requirement
   completeness vs source, invariant verbatim fidelity, trace resolution, statement
   fidelity, question source coverage, generator execution, or generated-file drift)
   the commit is **blocked**. Modality (R3) is a warning, not a block.
2. The gate rebuilds `generated/` in a temporary replica and compares exact paths and
   bytes. It does not rewrite or stage the working tree. Run
   `python3 tools/regenerate.py` explicitly when artifacts need refreshing.

Emergency bypass (records nothing — use only in a real incident and note why):

```bash
git commit --no-verify
```

## Notes / limitations

- The gate validates the **working tree**, not the staged snapshot. For this repo's
  full-tree commits (`git add -A`) that is equivalent; if you ever stage a partial
  change, run `python3 tools/gate.py` against the staged state yourself.
- `operations-log.md` is compared against `HEAD` while model/tooling inputs are dirty,
  and against `HEAD^` in a clean tree, preserving its intentional one-commit-behind
  behavior after a commit.
