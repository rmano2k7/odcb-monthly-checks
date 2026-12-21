"""Generate local ODCB table compliance reports."""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List


FIELDS = ("oncdnc", "a_number", "b_number", "description")
ROUTES = ("ROUTE_A", "ROUTE_B")
BLOCKED_NUMBER = "4000"
EXCEPTION_NUMBERS = ("4000", "5000")
RESTRICTED_A_NUMBER = "10"
EXPECTED_DESCRIPTION = "ALLOW"

Record = Dict[str, str]


def load_records(path: Path) -> List[Record]:
    records = []
    with path.open(encoding="utf-8") as source:
        for line_number, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_number}: invalid JSON") from exc
            if not isinstance(record, dict) or any(
                not isinstance(record.get(field), str) for field in FIELDS
            ):
                raise ValueError(
                    f"{path}:{line_number}: expected string fields: {', '.join(FIELDS)}"
                )
            records.append({field: record[field] for field in FIELDS})
    return records


def evaluate(blacklist: List[Record], exceptions: List[Record]) -> dict:
    checks = []
    for route in ROUTES:
        matches = [
            row for row in blacklist
            if row["oncdnc"] == route and row["b_number"] == BLOCKED_NUMBER
        ]
        checks.append({
            "id": f"blacklist_{route}",
            "passed": bool(matches),
            "match_count": len(matches),
        })

    for route in (ROUTES[1], ROUTES[0]):
        for number in EXCEPTION_NUMBERS:
            matches = [
                row for row in exceptions
                if row["oncdnc"] == route and row["b_number"] == number
                and (route != ROUTES[0] or row["a_number"] == RESTRICTED_A_NUMBER)
            ]
            checks.append({
                "id": f"exception_{route}_{number}",
                "passed": not matches,
                "violation_count": len(matches),
            })

    for prefix in EXCEPTION_NUMBERS:
        violations = [
            row for row in exceptions
            if row["oncdnc"] == ROUTES[0]
            and row["b_number"].startswith(prefix)
            and row["description"] != EXPECTED_DESCRIPTION
        ]
        checks.append({
            "id": f"description_{ROUTES[0]}_{prefix}",
            "passed": not violations,
            "violation_count": len(violations),
            "violations": violations,
        })

    notes = [
        f"No exception records for {route}"
        for route in ROUTES
        if not any(row["oncdnc"] == route for row in exceptions)
    ]
    return {
        "passed": all(check["passed"] for check in checks),
        "record_counts": {"blacklist": len(blacklist), "exceptions": len(exceptions)},
        "checks": checks,
        "notes": notes,
    }


def render_text(report: dict) -> str:
    lines = [
        "ODCB monthly checks",
        f"Overall: {'PASS' if report['passed'] else 'FAIL'}",
        f"Blacklist records: {report['record_counts']['blacklist']}",
        f"Exception records: {report['record_counts']['exceptions']}",
        "",
    ]
    for check in report["checks"]:
        count = check.get("violation_count", check.get("match_count"))
        lines.append(
            f"{check['id']}: {'PASS' if check['passed'] else 'FAIL'} (count: {count})"
        )
        for row in check.get("violations", []):
            lines.append(f"  {json.dumps(row, sort_keys=True)}")
    lines.extend(f"Info: {note}" for note in report["notes"])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blacklist", type=Path, required=True)
    parser.add_argument("--exceptions", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=Path("reports"))
    args = parser.parse_args()
    try:
        report = evaluate(load_records(args.blacklist), load_records(args.exceptions))
        args.output_dir.mkdir(parents=True, exist_ok=True)
        (args.output_dir / "summary.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        (args.output_dir / "summary.txt").write_text(render_text(report), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    print(render_text(report), end="")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
