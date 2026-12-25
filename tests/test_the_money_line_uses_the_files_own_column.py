"""The money line names the file's own column, not a word of ours.

«مصاريف 1,200.50» on a file whose amount column is «إيجار المحل» reads as our
label over their data. The line says «إيجار المحل 1,200.50» instead, and falls
back to the direction word only when the column name is generic.
"""

from __future__ import annotations

import polars as pl
import pytest

from omni.analysis.money_flow import (
    GENERIC_AMOUNT_COLUMNS,
    MoneyReport,
    amount_column_name,
    analyse_money,
)


def test_a_named_amount_column_is_used_as_written() -> None:
    report = MoneyReport(
        rows=3, counted=3, columns=("البند", "إيجار المحل"), roles={"amount": "إيجار المحل"}, total=1200.5
    )
    assert amount_column_name(report) == "إيجار المحل"


@pytest.mark.parametrize("name", ["المبلغ", "amount", "Total", "قيمة", "المجموع".replace("المجموع", "إجمالي")])
def test_a_generic_column_name_falls_back_to_the_direction_word(name: str) -> None:
    report = MoneyReport(rows=1, counted=1, columns=(name,), roles={"amount": name}, total=10.0)
    assert amount_column_name(report) == ""
    assert name.lower() in GENERIC_AMOUNT_COLUMNS


def test_no_amount_column_means_no_name() -> None:
    report = MoneyReport(rows=0, counted=0, columns=(), roles={}, total=0.0)
    assert amount_column_name(report) == ""


def test_the_analysis_report_carries_a_specific_column_through() -> None:
    """«الصافي» عمود مبلغ معروف، وأدق من كلمة «مصاريف»: السطر بيقوله."""
    frame = pl.DataFrame({"البند": ["إيجار", "كهربا"], "الصافي": [1000.0, 200.5]})
    report = analyse_money(frame, direction="expense")
    assert report.usable, "عمود «الصافي» لازم يتعرف كعمود مبلغ"
    assert amount_column_name(report) == "الصافي"


def test_a_plain_column_keeps_the_direction_word() -> None:
    """«المبلغ» مش بيقول حاجة عن الملف، فالسطر بيفضل «مصاريف»."""
    frame = pl.DataFrame({"البند": ["إيجار", "كهربا"], "المبلغ": [1000.0, 200.5]})
    report = analyse_money(frame, direction="expense")
    assert report.usable
    assert amount_column_name(report) == ""
