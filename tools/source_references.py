"""Resolve source references against declarations, never identifier prefixes."""
import pathlib
import re


def declared_references(root: pathlib.Path) -> dict[str, str]:
    references = {}
    table = re.compile(r"^\|\s*(R-\d+|PH-\d+|D-\d+|INT-\d+)\s*\|")
    principle = re.compile(r"^-\s+\*\*((?:AP|PP)-\d+)\s+[—–-]")
    for path in sorted((root / "docs" / "source").glob("*.md")):
        for line in path.read_text().splitlines():
            match = table.match(line) or principle.match(line)
            if not match:
                continue
            reference = match[1]
            kind = ("risk" if reference.startswith("R-") else
                    "hazard" if reference.startswith("PH-") else
                    "interface" if reference.startswith("INT-") else
                    "principle/decision")
            references[reference] = kind
    return references
