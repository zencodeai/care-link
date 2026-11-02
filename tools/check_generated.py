#!/usr/bin/env python3
"""Non-destructively verify that generated/ exactly matches every generator.

The repository is copied to a temporary directory, its generated tree is rebuilt
from empty, and file names plus bytes are compared with the real working tree.
No generator runs against the user's working tree.
"""
from __future__ import annotations

import filecmp
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
COPY_ENTRIES = (
    "docs", "model", "tools", "decisions", "evidence", "generated", ".git", "AGENTS.md"
)
GENERATORS = (
    ("validate_authority.py",),
    ("coverage_report.py",),
    ("build_invariant_tests.py",),
    ("build_p4_contracts.py",),
    ("build_data_access_policy.py",),
    ("build_passive_profiles.py",),
    ("build_diagrams.py",),
    ("build_assurance_report.py",),
    ("build_traceability.py",),
)


def files_under(root: pathlib.Path) -> dict[str, pathlib.Path]:
    if not root.exists():
        return {}
    return {
        path.relative_to(root).as_posix(): path
        for path in root.rglob("*")
        if path.is_file()
    }


def compare_trees(actual: pathlib.Path, expected: pathlib.Path) -> dict[str, list[str]]:
    actual_files = files_under(actual)
    expected_files = files_under(expected)
    actual_names, expected_names = set(actual_files), set(expected_files)
    common = actual_names & expected_names
    return {
        "missing": sorted(expected_names - actual_names),
        "unexpected": sorted(actual_names - expected_names),
        "modified": sorted(
            name for name in common
            if not filecmp.cmp(actual_files[name], expected_files[name], shallow=False)
        ),
    }


def copy_repository(source: pathlib.Path, destination: pathlib.Path) -> None:
    for name in COPY_ENTRIES:
        src = source / name
        if not src.exists():
            continue
        dst = destination / name
        if src.is_dir():
            shutil.copytree(src, dst, symlinks=True)
        else:
            shutil.copy2(src, dst)


def run_command(repo: pathlib.Path, command: tuple[str, ...]) -> tuple[bool, str]:
    script, *args = command
    result = subprocess.run(
        [sys.executable, str(repo / "tools" / script), *args],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0, output


def operations_revision(repo: pathlib.Path) -> str:
    """Return the history represented by a generated operations log.

    A generated log committed with any change must represent the current HEAD so it
    becomes exactly one commit behind after that commit. Check the entire working
    tree: a workflow-only change still advances HEAD, even when it does not alter a
    tracked model surface.
    """
    dirty = subprocess.run(
        ["git", "-C", str(repo), "diff", "--quiet", "HEAD"]
    ).returncode != 0
    if dirty:
        return "HEAD"
    parent = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "HEAD^"],
        capture_output=True,
    )
    return "HEAD^" if parent.returncode == 0 else "HEAD"


def generate_expected(repo: pathlib.Path, operations_log_revision: str | None = None) -> tuple[bool, str]:
    generated = repo / "generated"
    if generated.exists():
        shutil.rmtree(generated)
    generated.mkdir()

    commands = list(GENERATORS)
    commands.append(("operations_digest.py", "--revision",
                     operations_log_revision or operations_revision(repo)))
    for command in commands:
        ok, output = run_command(repo, command)
        if not ok:
            label = " ".join(command)
            return False, f"{label} failed:\n{output}"
    return True, ""


def check(root: pathlib.Path = ROOT) -> tuple[bool, dict[str, list[str]], str]:
    # The replica deliberately contains only generator inputs. Resolve the revision
    # before copying so omitted, unrelated repository files cannot make the replica
    # look dirty and change the expected operations log.
    operations_log_revision = operations_revision(root)
    with tempfile.TemporaryDirectory(prefix="care-link-generated-") as tmp:
        replica = pathlib.Path(tmp) / "repo"
        replica.mkdir()
        copy_repository(root, replica)
        ok, error = generate_expected(replica, operations_log_revision)
        if not ok:
            return False, {"missing": [], "unexpected": [], "modified": []}, error
        differences = compare_trees(root / "generated", replica / "generated")
        return not any(differences.values()), differences, ""


def main() -> int:
    ok, differences, error = check()
    if error:
        print(f"GENERATED CHECK FAILED — generator error\n{error}")
        return 1
    if not ok:
        print("GENERATED DRIFT — regenerate with: python3 tools/regenerate.py")
        for kind in ("missing", "unexpected", "modified"):
            for name in differences[kind]:
                print(f"  {kind}: generated/{name}")
        return 1
    print("GENERATED OK — all expected artifacts present and byte-identical")
    return 0


if __name__ == "__main__":
    sys.exit(main())
