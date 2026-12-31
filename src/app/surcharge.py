from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class SurchargeResult:
    """Résultat déterministe d'un calcul de surcharge."""

    base_amount: Decimal
    rate: Decimal
    surcharge_amount: Decimal
    total_amount: Decimal


def compute_surcharge(base_amount: Decimal, rate: Decimal) -> SurchargeResult:
    """Calcule une surcharge arrondie au centime (HALF_UP).

    Args:
        base_amount: Montant de base (>= 0).
        rate: Taux de surcharge en fraction (ex. Decimal("0.15") pour 15 %, >= 0).
    """
    if base_amount < 0:
        msg = "base_amount must be non-negative"
        raise ValueError(msg)
    if rate < 0:
        msg = "rate must be non-negative"
        raise ValueError(msg)

    cent = Decimal("0.01")
    normalized_base = base_amount.quantize(cent, rounding=ROUND_HALF_UP)
    surcharge = (normalized_base * rate).quantize(cent, rounding=ROUND_HALF_UP)
    total = normalized_base + surcharge

    return SurchargeResult(
        base_amount=normalized_base,
        rate=rate,
        surcharge_amount=surcharge,
        total_amount=total,
    )
