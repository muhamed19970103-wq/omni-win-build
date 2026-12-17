"""تجميع وانحدار وسلسلة زمنية: تلات محركات جوّه تبويب «المحرّكات» (F-01).

كل واحد بيشتغل على الجدول المفتوح، وبيقيس برقم من الموديول الموجود في الباك:
الانحدار بـ`omni.datasci.baseline.regression_metrics`، والسلسلة
بـ`omni.datasci.automl.select_baseline`.
"""

from __future__ import annotations

import pytest

from omni.engines import ADAPTERS, EngineError, run_engine


def _rows(*values: tuple[object, ...]) -> list[list[object]]:
    return [list(row) for row in values]


def test_the_three_new_engines_are_registered() -> None:
    """التلاتة موجودين في نفس عقد المحركات، ومحتاجين حاجة مكتوبة."""
    for key in ("aggregate", "regression", "timeseries"):
        assert key in ADAPTERS, key
        entry = ADAPTERS[key]
        assert entry.kind == "analysis"
        assert entry.needs.strip()
        assert entry.title.strip()


def test_aggregate_sums_per_group_exactly() -> None:
    """التجميع: مجموعة لكل قيمة، والمجموع مضبوط بالـDecimal."""
    columns = ["الفرع", "المبلغ"]
    rows = _rows(("القاهرة", 100.5), ("الجيزة", 50.25), ("القاهرة", 20.25))
    result = run_engine("aggregate", columns, rows)
    by_group = {row[0]: row for row in result.rows}
    assert by_group["القاهرة"][1] == "2"
    assert by_group["القاهرة"][2] == "120.7500"
    assert by_group["الجيزة"][2] == "50.2500"


def test_aggregate_refuses_a_table_with_no_numbers() -> None:
    """جدول نصي بالكامل: سبب بيقول إن المجموع محتاج أرقام."""
    with pytest.raises(EngineError) as caught:
        run_engine("aggregate", ["الاسم"], _rows(("أحمد",), ("سارة",)))
    assert "رقمي" in str(caught.value)


def test_regression_fits_a_straight_line() -> None:
    """Y = 2x: الميل لازم يطلع 2 والتقاطع 0 وR² = 1."""
    columns = ["x", "y"]
    rows = _rows((1, 2), (2, 4), (3, 6), (4, 8))
    result = run_engine("regression", columns, rows)
    numbers = {row[0]: row[1] for row in result.rows}
    assert numbers["الميل (slope)"] == "2.0000"
    assert numbers["التقاطع (intercept)"] == "0.0000"
    assert numbers["R²"] == "1.000000"


def test_regression_refuses_a_flat_column() -> None:
    """عمود كل قيمه زي بعض: مفيش ميل يتحسب، والسبب بيقول كده."""
    with pytest.raises(EngineError) as caught:
        run_engine("regression", ["x", "y"], _rows((5, 1), (5, 2), (5, 3)))
    assert "زي بعض" in str(caught.value)


def test_a_time_series_picks_a_baseline_and_says_which() -> None:
    """السلسلة: خط أساس مختار من مرشحي الباك، وعدد نقاط حقيقي."""
    columns = ["التاريخ", "المبلغ"]
    rows = _rows(
        ("2026-01-01", 100),
        ("2026-02-01", 120),
        ("2026-03-01", 140),
        ("2026-04-01", 160),
        ("2026-05-01", 180),
        ("2026-06-01", 200),
        ("2026-07-01", 220),
    )
    result = run_engine("timeseries", columns, rows)
    numbers = {row[0]: row[1] for row in result.rows}
    assert numbers["عدد النقاط"] == "7"
    assert numbers["أول تاريخ"] == "2026-01-01"
    assert numbers["آخر تاريخ"] == "2026-07-01"
    assert numbers["خط الأساس المختار"] in {"mean", "last", "trend"}


def test_a_time_series_without_dates_says_what_is_missing() -> None:
    """جدول بلا تاريخ: السلسلة بترفض وتقول إنها محتاجة تاريخ وقيمة."""
    with pytest.raises(EngineError) as caught:
        run_engine("timeseries", ["المبلغ"], _rows((1,), (2,), (3,)))
    assert "تاريخ" in str(caught.value)


def test_every_engine_refusal_is_arabic_and_names_the_missing_input() -> None:
    """أي رفض بيطلع بالعربي وبيقول الناقص — مش استثناء خام."""
    for key, columns, rows in (
        ("aggregate", ["x"], _rows((1,), (2,))),
        ("regression", ["x"], _rows((1,), (2,), (3,))),
        ("timeseries", ["x"], _rows((1,), (2,), (3,))),
    ):
        with pytest.raises(EngineError) as caught:
            run_engine(key, columns, rows)
        message = str(caught.value)
        assert message
        assert any("ا" <= char <= "ي" for char in message), message
