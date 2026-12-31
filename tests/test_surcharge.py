from decimal import Decimal
import pytest

from app.surcharge import compute_surcharge


def test_compute_surcharge_standard() -> None:
    result = compute_surcharge(Decimal("100.00"), Decimal("0.15"))

    assert result.base_amount == Decimal("100.00")
    assert result.surcharge_amount == Decimal("15.00")
    assert result.total_amount == Decimal("115.00")


def test_compute_surcharge_zero_rate() -> None:
    result = compute_surcharge(Decimal("50.00"), Decimal("0"))

    assert result.surcharge_amount == Decimal("0.00")
    assert result.total_amount == Decimal("50.00")


@pytest.mark.parametrize(
    ("base", "rate"),
    [
        (Decimal("-1.00"), Decimal("0.10")),
        (Decimal("10.00"), Decimal("-0.10")),
    ],
)
def test_compute_surcharge_rejects_negative_values(base: Decimal, rate: Decimal) -> None:
    with pytest.raises(ValueError, match="non-negative"):
        compute_surcharge(base, rate)