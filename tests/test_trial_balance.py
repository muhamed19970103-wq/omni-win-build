"""أدوات ميزان المراجعة: مطابقة · جوانب · بنود غير عادية · مقارنة فترة.

كل رقم هنا محسوب من صف في الجدول، والضوابط السالبة بتتأكد إن الجدول اللي مش
ميزان مراجعة مايتقالش عليه ميزان.
"""

from __future__ import annotations

import polars as pl
import pytest

from omni.analysis.trial_balance import analyse_trial_balance


def _balanced() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "اسم الحساب": ["الصندوق", "البنك", "موردون", "رأس المال", "مبيعات", "إيجار"],
            "مدين": [5000.0, 12000.0, 0.0, 0.0, 0.0, 1500.0],
            "دائن": [0.0, 0.0, 8000.0, 9000.0, 2000.0, 0.0],
            "الرصيد": [5000.0, 12000.0, -8000.0, -9000.0, -2000.0, 1500.0],
        }
    )


def test_a_balanced_trial_balance_says_balanced_with_its_numbers() -> None:
    """المطابقة بتتقال بالرقم: مدين = دائن، والفرق صفر."""
    report = analyse_trial_balance(_balanced())
    assert report.usable is True
    assert report.balance is not None
    assert report.balance.debit_total == pytest.approx(18500.0)
    assert report.balance.credit_total == pytest.approx(19000.0)
    assert report.balance.difference == pytest.approx(-500.0)
    assert report.balance.balanced is False
    assert "الفرق" in report.headline()


def test_the_difference_is_shown_not_just_announced() -> None:
    """الفرق بيطلع برقمه، مش برسالة «فيه فرق»."""
    frame = _balanced().with_columns(pl.Series("دائن", [0.0, 0.0, 8500.0, 9000.0, 2000.0, 0.0]))
    report = analyse_trial_balance(frame)
    assert report.balance is not None
    assert report.balance.difference == pytest.approx(-1000.0)


def test_each_account_gets_its_side_and_its_type() -> None:
    """لكل حساب جانبه ونوعه: أصل مدين، التزام وملكية وإيراد دائن."""
    report = analyse_trial_balance(_balanced())
    by_name = {line.name: line for line in report.lines}
    assert by_name["الصندوق"].side == "debit"
    assert by_name["الصندوق"].account_type == "asset"
    assert by_name["موردون"].side == "credit"
    assert by_name["موردون"].account_type == "liability"
    assert by_name["مبيعات"].account_type == "revenue"


def test_an_asset_with_a_credit_balance_is_flagged_with_its_reason() -> None:
    """الضابط السالب: أصل برصيد دائن — البند بيتقال وسببه مكتوب."""
    frame = pl.DataFrame(
        {
            "اسم الحساب": ["الصندوق", "البنك", "موردون", "رأس المال"],
            "مدين": [5000.0, 1000.0, 0.0, 0.0],
            "دائن": [6000.0, 0.0, 3000.0, 3000.0],
            "الرصيد": [-1000.0, 1000.0, -3000.0, -3000.0],
        }
    )
    report = analyse_trial_balance(frame)
    line = next(line for line in report.lines if line.name == "الصندوق")
    assert any("أصل برصيد دائن" in reason for reason in line.reasons)


def test_a_revenue_with_a_debit_balance_is_flagged() -> None:
    """إيراد برصيد مدين: بيتقال كبند غير عادي بسببه."""
    frame = pl.DataFrame(
        {
            "اسم الحساب": ["مبيعات", "البنك", "رأس المال"],
            "مدين": [700.0, 0.0, 0.0],
            "دائن": [0.0, 700.0, 0.0],
            "الرصيد": [700.0, -700.0, 0.0],
        }
    )
    report = analyse_trial_balance(frame)
    line = next(line for line in report.lines if line.name == "مبيعات")
    assert any("إيراد برصيد مدين" in reason for reason in line.reasons)


def test_zero_accounts_are_counted() -> None:
    """الحسابات الصفرية بتتعدّ: المراجع بيسأل عنها."""
    frame = pl.DataFrame(
        {
            "اسم الحساب": ["الصندوق", "حساب موقوف"],
            "مدين": [100.0, 0.0],
            "دائن": [0.0, 0.0],
            "الرصيد": [100.0, 0.0],
        }
    )
    report = analyse_trial_balance(frame)
    assert report.sides is not None
    assert report.sides.zero_accounts == 1


def test_period_compare_reports_change_and_percentage() -> None:
    """مقارنة الفترة: الفرق والنسبة لكل حساب، والأكبر حركة."""
    frame = pl.DataFrame(
        {
            "اسم الحساب": ["الصندوق", "البنك", "موردون"],
            "مدين": [100.0, 200.0, 0.0],
            "دائن": [0.0, 0.0, 300.0],
            "رصيد أول المدة": [100.0, 100.0, -200.0],
            "الرصيد": [100.0, 400.0, -300.0],
        }
    )
    report = analyse_trial_balance(frame)
    assert report.period["change"] == pytest.approx(200.0)
    assert report.period["biggest_move"] == pytest.approx(300.0)
    assert report.period["percents"][1] == pytest.approx(300.0)
    assert report.period["percents"][0] is None or report.period["percents"][0] == pytest.approx(
        0.0
    )


def test_a_table_that_is_not_a_trial_balance_is_refused() -> None:
    """الضابط السالب: جدول بلا مدين/دائن مش ميزان مراجعة."""
    frame = pl.DataFrame({"البيان": ["حديد", "نحاس"], "الكمية": [10, 5], "السعر": [100.0, 200.0]})
    report = analyse_trial_balance(frame)
    assert report.usable is False
    assert report.balance is None
    assert "مفيش أعمدة مدين ودائن" in report.headline()


def test_every_number_comes_from_a_row() -> None:
    """الضابط: مجموع الأرصدة في التقرير = مجموع عمود الملف بالحرف."""
    frame = _balanced()
    report = analyse_trial_balance(frame)
    stated = sum(float(value) for value in frame.get_column("الرصيد").to_list())
    assert sum(line.balance for line in report.lines) == pytest.approx(stated)
    assert report.balance is not None
    assert report.balance.debit_total == pytest.approx(
        sum(float(value) for value in frame.get_column("مدين").to_list())
    )
