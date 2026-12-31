from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

StatusLevel = Literal["OK", "Tendu", "Surcharge"]


@dataclass(frozen=True)
class DeadlineItem:
    """Échéance à étaler à reculons sur un horizon de semaines."""

    title: str
    due_week: int
    effort_hours: Decimal
    spread_weeks: int = 2


@dataclass(frozen=True)
class WeekReport:
    """Charge agrégée d'une semaine comparée à la capacité disponible."""

    week: int
    load_hours: Decimal
    capacity_hours: Decimal
    delta_hours: Decimal
    status: StatusLevel


def classify_status(load_hours: Decimal, capacity_hours: Decimal) -> StatusLevel:
    """Classe une semaine selon le ratio charge / capacité disponible."""
    if capacity_hours <= 0:
        msg = "capacity_hours must be positive"
        raise ValueError(msg)
    if load_hours > capacity_hours:
        return "Surcharge"
    if load_hours >= capacity_hours * Decimal("0.85"):
        return "Tendu"
    return "OK"


def compute_weekly_radar(
    capacity_hours: Decimal,
    deadlines: list[DeadlineItem],
    horizon_weeks: int = 3,
) -> list[WeekReport]:
    """Calcule la charge hebdomadaire (S+1..S+horizon) par étalement linéaire."""
    if capacity_hours <= 0:
        msg = "capacity_hours must be positive"
        raise ValueError(msg)
    if horizon_weeks < 1:
        msg = "horizon_weeks must be >= 1"
        raise ValueError(msg)

    quarter = Decimal("0.25")
    totals = {week: Decimal("0.00") for week in range(1, horizon_weeks + 1)}

    for item in deadlines:
        if item.effort_hours < 0:
            msg = "effort_hours must be non-negative"
            raise ValueError(msg)
        span = max(1, min(item.spread_weeks, item.due_week))
        per_week = (item.effort_hours / Decimal(span)).quantize(quarter, rounding=ROUND_HALF_UP)
        start_week = max(1, item.due_week - span + 1)
        for week in range(start_week, item.due_week + 1):
            if week in totals:
                totals[week] += per_week

    reports: list[WeekReport] = []
    for week in range(1, horizon_weeks + 1):
        load = totals[week].quantize(quarter, rounding=ROUND_HALF_UP)
        delta = (load - capacity_hours).quantize(quarter, rounding=ROUND_HALF_UP)
        reports.append(
            WeekReport(
                week=week,
                load_hours=load,
                capacity_hours=capacity_hours,
                delta_hours=delta,
                status=classify_status(load, capacity_hours),
            )
        )
    return reports
