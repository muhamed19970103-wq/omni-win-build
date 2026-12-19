"""تحليل المصاريف والإيرادات والبنود: الإجمالي، التوزيع، التركيز، الشاذ، والشهور.

كل رقم هنا محسوب من صف في الملف، والضوابط السالبة بتتأكد إن جدول بلا مبلغ
مايتقالش عليه تحليل فلوس، وإن المرتجع مايتحوّلش لنسبة فوق ١٠٠٪.
"""

from __future__ import annotations

import polars as pl
import pytest

from omni.analysis.money_flow import analyse_expenses, analyse_money, analyse_revenue


def _expenses() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "التاريخ": [
                "2026-01-05",
                "2026-01-20",
                "2026-02-03",
                "2026-02-11",
                "2026-03-01",
                "2026-03-15",
            ],
            "البند": ["إيجار", "رواتب", "إيجار", "كهرباء", "رواتب", "صيانة"],
            "المبلغ": ["5,000.00", "12,000.00", "5,000.00", "300.00", "12,000.00", "1,200.00"],
        }
    )


def test_the_total_and_the_count_come_from_the_rows() -> None:
    """الإجمالي مجموع صفوف الملف، والعدد عدد الصفوف اللي فيها مبلغ."""
    report = analyse_expenses(_expenses())
    assert report.usable is True
    assert report.counted == 6
    assert report.total == pytest.approx(35500.0)
    assert report.median == pytest.approx(5000.0)


def test_each_category_carries_its_amount_and_its_share() -> None:
    """التوزيع: كل بند بمبلغه ونسبته، والنسب مجموعها ١٠٠٪."""
    report = analyse_expenses(_expenses())
    by_label = {line.label: line for line in report.lines}
    assert by_label["رواتب"].amount == pytest.approx(24000.0)
    assert by_label["رواتب"].rows == 2
    assert by_label["إيجار"].amount == pytest.approx(10000.0)
    assert sum(line.share for line in report.lines) == pytest.approx(100.0, abs=0.05)


def test_concentration_says_the_biggest_line_and_the_top_three() -> None:
    """التركيز بيتقال بنسبة: أكبر بند، وأول تلاتة."""
    report = analyse_expenses(_expenses())
    assert report.lines[0].label == "رواتب"
    assert report.top_share() == pytest.approx(67.61, abs=0.02)
    assert report.top_three_share() == pytest.approx(99.15, abs=0.05)


def test_a_refund_is_reported_as_a_negative_line_not_hidden() -> None:
    """المرتجع سطر سالب بسبب مكتوب، ومجموع أول تلاتة مايزيدش عن ١٠٠٪."""
    frame = _expenses().with_columns(
        pl.Series(
            "المبلغ", ["5,000.00", "12,000.00", "5,000.00", "(300.00)", "12,000.00", "1,200.00"]
        )
    )
    report = analyse_expenses(frame)
    assert report.negatives == 1
    assert report.total == pytest.approx(34900.0)
    assert any("سالب" in reason for reason in report.unusual)
    # النسب على الإنفاق الموجب: المرتجع بيقلّل الصافي، مش النسبة.
    assert report.top_three_share() == pytest.approx(100.0, abs=0.05)
    assert "سالب" in report.headline()


def test_months_are_listed_in_time_order_with_their_totals() -> None:
    """الشهور بترتيب الزمن، وكل شهر بمجموعه."""
    report = analyse_expenses(_expenses())
    assert [line.label for line in report.months] == ["2026-01", "2026-02", "2026-03"]
    by_month = {line.label: line.amount for line in report.months}
    assert by_month["2026-01"] == pytest.approx(17000.0)
    assert by_month["2026-02"] == pytest.approx(5300.0)
    assert by_month["2026-03"] == pytest.approx(13200.0)


def test_the_biggest_rows_are_named() -> None:
    """أكبر الصفوف بأسمائها ومبالغها، من الأكبر."""
    report = analyse_expenses(_expenses())
    assert [line.amount for line in report.largest_rows] == [
        12000.0,
        12000.0,
        5000.0,
        5000.0,
        1200.0,
    ]


def test_revenue_uses_the_same_arithmetic_and_says_revenue() -> None:
    """الإيراد نفس الحساب، والكلمة في السطر هي اللي بتفرق."""
    frame = pl.DataFrame(
        {
            "العميل": ["أ", "ب", "أ"],
            "المبلغ": ["10,000.00", "2,500.00", "1,500.00"],
        }
    )
    report = analyse_revenue(frame)
    assert report.total == pytest.approx(14000.0)
    assert report.lines[0].label == "أ"
    assert "إيرادات" in report.headline()
    assert "مصاريف" not in report.headline()


def test_a_table_without_an_amount_column_is_refused() -> None:
    """الضابط السلبي: جدول بلا عمود مبلغ مايتقالش عليه تحليل فلوس."""
    report = analyse_money(pl.DataFrame({"الاسم": ["أ", "ب"], "العدد": [1, 2]}))
    assert report.usable is False
    assert report.lines == ()
    assert "مفيش" in report.headline()


def test_an_unreadable_amount_is_counted_not_silently_dropped() -> None:
    """خانة فيها نص مش رقم بتتعدّ وتتقال، مش تتشال في صمت."""
    frame = pl.DataFrame({"البند": ["أ", "ب"], "المبلغ": ["1,000.00", "غير محدد"]})
    report = analyse_expenses(frame)
    assert report.counted == 1
    assert report.unreadable == 1
    assert report.total == pytest.approx(1000.0)
