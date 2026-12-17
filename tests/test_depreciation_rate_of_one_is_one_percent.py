"""نسبة إهلاك مكتوبة «1» يعني 1%، مش 100% في الشهر (DF-71).

سجل الأصول بيكتب النسبة نسبة سنوية مئوية، فـ«1» معناها 1%. الشرط القديم كان
`rate > 1`، فالنسبة «1» كانت بتفضل كسر (1.0 = 100%) والأصل بـ120,000 كان
بيتحسب عليه 10,000 في الشهر بدل 100.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from omni.assurance.depreciation import Asset, _rate, expected_charge


def test_a_rate_of_one_is_one_percent() -> None:
    assert _rate("1") == Decimal("0.01")
    assert _rate("1%") == Decimal("0.01")
    assert _rate("25") == Decimal("0.25")
    assert _rate("25%") == Decimal("0.25")


def test_a_fraction_stays_a_fraction() -> None:
    assert _rate("0.25") == Decimal("0.25")


def test_an_asset_at_one_percent_annual_charges_one_percent_a_year() -> None:
    asset = Asset(
        asset_id="A-1",
        cost=Decimal("120000.00"),
        useful_life_months=60,
        acquired_on=date(2026, 1, 1),
        method="declining_balance",
        rate=_rate("1"),
        rate_is_annual=True,
    )
    # 120,000 × 1% سنوي = 1,200 في السنة = 100 في الشهر.
    charge = expected_charge(asset, date(2026, 2, 1))
    assert charge == Decimal("100.00"), charge
