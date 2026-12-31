from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from app.radar import DeadlineItem, compute_weekly_radar


def _load_deadlines(path: Path) -> tuple[Decimal, int, list[DeadlineItem]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    capacity = Decimal(str(payload["capacity_hours"]))
    horizon = int(payload.get("horizon_weeks", 3))
    items = [
        DeadlineItem(
            title=str(row["title"]),
            due_week=int(row["due_week"]),
            effort_hours=Decimal(str(row["effort_hours"])),
            spread_weeks=int(row.get("spread_weeks", 2)),
        )
        for row in payload.get("deadlines", [])
    ]
    return capacity, horizon, items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar-surcharge", description="Radar de charge temporel")
    parser.add_argument("--input", type=Path, required=True, help="Chemin vers un fichier JSON")
    parser.add_argument("--json", action="store_true", help="Sortie JSON brute")
    args = parser.parse_args(argv)

    capacity, horizon, deadlines = _load_deadlines(args.input)
    reports = compute_weekly_radar(capacity, deadlines, horizon_weeks=horizon)

    if args.json:
        serialized = [
            {
                **asdict(r),
                "load_hours": str(r.load_hours),
                "capacity_hours": str(r.capacity_hours),
                "delta_hours": str(r.delta_hours),
            }
            for r in reports
        ]
        print(json.dumps(serialized, ensure_ascii=False, indent=2))
        return 0

    for report in reports:
        sign = "+" if report.delta_hours > 0 else ""
        print(
            f"S+{report.week}: {report.load_hours}h / {report.capacity_hours}h "
            f"({sign}{report.delta_hours}h) -> {report.status}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
