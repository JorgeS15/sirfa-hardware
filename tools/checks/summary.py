"""Summary of the ERC and DRC reports of the two boards. Fails when a check has errors.

Usage: python3 summary.py <folder with the .erc.json and .drc.json reports>"""

import json
import sys
from collections import Counter
from pathlib import Path

GROUPS = {"violations": "", "unconnected_items": "unconnected: ", "schematic_parity": "schematic parity: "}


def findings(report: dict):
    """Every finding of a report, as (severity, type, text). Excluded ones are left out."""
    lists = [(group, report.get(group, [])) for group in GROUPS]
    lists += [("violations", sheet.get("violations", [])) for sheet in report.get("sheets", [])]
    for group, items in lists:
        for item in items:
            if item.get("excluded"):
                continue
            parts = "; ".join(i.get("description", "") for i in item.get("items", []))
            yield item["severity"], GROUPS[group] + item["type"], f"{item['description']}: {parts}"


def main() -> int:
    errors = 0
    for path in sorted(Path(sys.argv[1]).glob("*.json")):
        found = list(findings(json.loads(path.read_text(encoding="utf-8"))))
        severities = Counter(severity for severity, _, _ in found)
        print(f"### {path.stem}: {severities['error']} errors, {severities['warning']} warnings\n")
        for (severity, kind), n in sorted(Counter((s, k) for s, k, _ in found).items()):
            print(f"- {severity}, {kind}: {n}")
        print()
        listed = [text for severity, _, text in found if severity == "error"]
        errors += len(listed)
        for text in listed[:20]:
            print(f"  - {text}")
        if listed:
            print()
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
