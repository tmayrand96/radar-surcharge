import json
from pathlib import Path

from app.cli import main


def test_cli_outputs_weekly_summary(tmp_path: Path, capsys) -> None:
    plan = {
        "capacity_hours": "14",
        "horizon_weeks": 2,
        "deadlines": [
            {"title": "TP 1", "due_week": 1, "effort_hours": "6", "spread_weeks": 1},
            {"title": "Examen", "due_week": 2, "effort_hours": "21", "spread_weeks": 1},
        ],
    }
    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan), encoding="utf-8")

    code = main(["--input", str(plan_path)])
    captured = capsys.readouterr()

    assert code == 0
    assert "S+1: 6.00h / 14h (-8.00h) -> OK" in captured.out
    assert "S+2: 21.00h / 14h (+7.00h) -> Surcharge" in captured.out
