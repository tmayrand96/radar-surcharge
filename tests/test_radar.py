from decimal import Decimal

import pytest

from app.radar import DeadlineItem, compute_weekly_radar


def test_radar_detects_overload_and_tight_week() -> None:
    deadlines = [
        DeadlineItem(title="TP 1", due_week=1, effort_hours=Decimal(6), spread_weeks=1),
        DeadlineItem(title="Examen", due_week=2, effort_hours=Decimal(21), spread_weeks=1),
        DeadlineItem(title="Projet", due_week=3, effort_hours=Decimal(13), spread_weeks=1),
    ]

    reports = compute_weekly_radar(capacity_hours=Decimal(14), deadlines=deadlines, horizon_weeks=3)

    assert [r.status for r in reports] == ["OK", "Surcharge", "Tendu"]
    assert reports[1].delta_hours == Decimal("7.00")


def test_radar_spreads_effort_backwards() -> None:
    deadlines = [
        DeadlineItem(title="Rapport", due_week=2, effort_hours=Decimal(8), spread_weeks=2),
    ]

    reports = compute_weekly_radar(capacity_hours=Decimal(10), deadlines=deadlines, horizon_weeks=2)

    assert [r.load_hours for r in reports] == [Decimal("4.00"), Decimal("4.00")]


@pytest.mark.parametrize("capacity", [Decimal(0), Decimal(-5)])
def test_radar_rejects_non_positive_capacity(capacity: Decimal) -> None:
    with pytest.raises(ValueError, match="positive"):
        compute_weekly_radar(capacity_hours=capacity, deadlines=[], horizon_weeks=3)
