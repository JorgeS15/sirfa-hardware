"""Summary of the ERC and DRC reports of the two boards.

It fails when a schematic has errors. The errors of the layouts are listed with their
position and do not fail. The supply and control connections of the RF board that are only
joined on the motherboard are DRC exclusions in SIRFA_RF.kicad_pro and are left out.

Usage: python3 summary.py <folder with the .erc.json and .drc.json reports>"""

import json
import sys
from collections import Counter
from pathlib import Path

GROUPS = {"violations": "", "unconnected_items": "unconnected: ", "schematic_parity": "schematic parity: "}


def describe(item: dict) -> str:
    """The description of an item with its position in mm."""
    text = item.get("description", "")
    return f"{text} at ({item['pos']['x']:.2f}, {item['pos']['y']:.2f})" if "pos" in item else text


def findings(report: dict):
    """Every finding of a report, as (severity, type, text). Excluded ones are left out."""
    lists = [(group, report.get(group, [])) for group in GROUPS]
    lists += [("violations", sheet.get("violations", [])) for sheet in report.get("sheets", [])]
    for group, items in lists:
        for item in items:
            if item.get("excluded"):
                continue
            parts = "; ".join(describe(i) for i in item.get("items", []))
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
        if path.name.endswith(".erc.json"):
            errors += len(listed)
        for text in listed:
            print(f"  - {text}")
        if listed:
            print()
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
