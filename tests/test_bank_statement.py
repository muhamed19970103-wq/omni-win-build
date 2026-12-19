"""كشف البنك: الحركة، والرصيد الافتتاحي والختامي، وتتابع الرصيد صف بصف.

أهم تست هنا هو الكسر: كشف فيه رصيد مكسور لازم يطلع برقم الصف والفرق، والكسر
الواحد مايتورّثش لباقي الصفوف (وإلا صف غلط واحد كان بيطلّع عشرين كسر).
"""

from __future__ import annotations

import polars as pl
import pytest

from omni.analysis.bank_statement import analyse_bank_statement


def _statement() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "التاريخ": ["2026-01-02", "2026-01-05", "2026-01-08", "2026-01-15"],
            "البيان": ["رصيد افتتاحي", "إيداع", "سداد مورد", "رواتب"],
            "مدين": ["", "25,000.00", "", ""],
            "دائن": ["", "", "12,400.00", "38,000.00"],
            "الرصيد": ["50,000.00", "75,000.00", "62,600.00", "24,600.00"],
        }
    )


def test_the_movements_and_the_balance_are_read_from_the_rows() -> None:
    """الحركة والداخل والخارج والافتتاحي والختامي كلهم من صفوف الملف."""
    report = analyse_bank_statement(_statement())
    assert report.usable is True
    assert report.counted == 4
    assert report.opening == pytest.approx(50000.0)
    assert report.closing == pytest.approx(24600.0)
    assert report.total_in == pytest.approx(25000.0)
    assert report.total_out == pytest.approx(50400.0)
    assert report.breaks == ()
    assert report.checked is True
    assert "متتابع صف بصف" in report.headline()


def test_a_broken_running_balance_is_named_with_its_row_and_difference() -> None:
    """رصيد منحرف ٣٠٠ من صف ٣ ورايح: كل صف منحرف بيتقال برقمه وفرقه."""
    frame = _statement().with_columns(
        pl.Series("الرصيد", ["50,000.00", "75,000.00", "62,300.00", "24,300.00"])
    )
    report = analyse_bank_statement(frame)
    assert [item.number for item in report.breaks] == [3, 4]
    first = report.breaks[0]
    assert first.expected == pytest.approx(62600.0)
    assert first.stated == pytest.approx(62300.0)
    assert first.difference == pytest.approx(-300.0)
    assert "صف 3" in report.headline()
    assert "300.00" in report.headline()


def test_one_wrong_balance_cell_breaks_only_its_own_row() -> None:
    """خلية رصيد غلط في صف، واللي بعده صح: كسر واحد عند الصف الغلط بس."""
    frame = _statement().with_columns(
        pl.Series("الرصيد", ["50,000.00", "75,000.00", "62,300.00", "24,600.00"])
    )
    report = analyse_bank_statement(frame)
    assert [item.number for item in report.breaks] == [3], report.breaks
    assert report.breaks[0].difference == pytest.approx(-300.0)


def test_an_amount_column_with_a_sign_is_read_as_in_and_out() -> None:
    """شكل تاني للكشف: عمود مبلغ واحد بإشارة."""
    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-02", "2026-01-05", "2026-01-08"],
            "البيان": ["رصيد افتتاحي", "إيداع", "سداد"],
            "المبلغ": ["", "25,000.00", "(12,400.00)"],
            "الرصيد": ["50,000.00", "75,000.00", "62,600.00"],
        }
    )
    report = analyse_bank_statement(frame)
    assert report.total_in == pytest.approx(25000.0)
    assert report.total_out == pytest.approx(12400.0)
    assert report.opening == pytest.approx(50000.0)
    assert report.closing == pytest.approx(62600.0)
    assert report.breaks == ()


def test_a_statement_without_a_balance_column_says_the_walk_is_unchecked() -> None:
    """الضابط السلبي: مفيش رصيد جاري = التتابع مش متحقق، والنص بيقول كده."""
    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-05", "2026-01-08"],
            "البيان": ["إيداع", "سداد"],
            "المبلغ": ["25,000.00", "(12,400.00)"],
        }
    )
    report = analyse_bank_statement(frame)
    assert report.checked is False
    assert report.breaks == ()
    assert "مش متحقق" in report.headline()


def test_a_table_with_no_amounts_is_refused() -> None:
    """جدول بلا مبلغ ولا مدين ودائن: مفيش حركة تتقرا."""
    report = analyse_bank_statement(pl.DataFrame({"البيان": ["أ", "ب"], "ملاحظات": ["", ""]}))
    assert report.usable is False
    assert "مفيش" in report.headline()


def test_an_unreadable_cell_is_counted() -> None:
    """خانة فيها نص مش رقم بتتعدّ وتتقال."""
    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-05", "2026-01-08"],
            "البيان": ["إيداع", "سداد"],
            "المبلغ": ["25,000.00", "غير محدد"],
            "الرصيد": ["75,000.00", "75,000.00"],
        }
    )
    report = analyse_bank_statement(frame)
    assert report.unreadable == 1
    assert report.total_in == pytest.approx(25000.0)


# ------------------------------------------------------------------- الشاشة


def test_the_bank_screen_shows_a_table_statement_and_its_walk() -> None:
    """الشاشة: الصفوف على الجدول، وسطر الحالة بيقول التتابع."""
    pytest.importorskip("PySide6")
    from pathlib import Path  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.bank_screen import BankScreen  # noqa: PLC0415 - استيراد وقت الحاجة

    source = Path("/tmp/bank-2026.csv")  # noqa: S108 - عيّنة محلية
    if not source.exists():
        pytest.skip("the statement sample is not on this machine")
    create_app([])
    screen = BankScreen("light")
    assert screen.open_table_statement(source) is True
    assert screen.walk is not None
    assert screen.walk.breaks == ()
    assert len(screen._table.rows) == 10
    assert "متتابع" in screen._status_label.text()


def test_the_bank_screen_names_the_broken_row() -> None:
    """كشف فيه رصيد مكسور: الشاشة بتقول رقم الصف والفرق، مش «تمام»."""
    pytest.importorskip("PySide6")
    from pathlib import Path  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.bank_screen import BankScreen  # noqa: PLC0415 - استيراد وقت الحاجة

    source = Path("/tmp/bank-2026-broken.csv")  # noqa: S108 - عيّنة محلية
    if not source.exists():
        pytest.skip("the broken statement sample is not on this machine")
    create_app([])
    screen = BankScreen("light")
    assert screen.open_table_statement(source) is True
    walk = screen.walk
    assert walk is not None
    assert len(walk.breaks) == 1
    assert walk.breaks[0].number == 6
    text = screen._status_label.text()
    assert "صف 6" in text
    assert "300.00" in text


def test_the_four_cards_hide_until_a_reconciliation_runs() -> None:
    """مفيش مطابقة = مفيش أربع كروت: سطر واحد بدلها، مفيش «—» في الشاشة."""
    pytest.importorskip("PySide6")
    from pathlib import Path  # noqa: PLC0415 - استيراد وقت الحاجة

    from omni.branding.catalog import t  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.app import create_app  # noqa: PLC0415 - استيراد وقت الحاجة
    from omni.ui.shell.bank_screen import BankScreen  # noqa: PLC0415 - استيراد وقت الحاجة

    source = Path("/tmp/bank-2026.csv")  # noqa: S108 - عيّنة محلية
    if not source.exists():
        pytest.skip("the statement sample is not on this machine")
    create_app([])
    screen = BankScreen("light")
    assert screen.open_table_statement(source) is True
    # `isHidden` مش `isVisible`: الشاشة نفسها مش معروضة في التست، فالابن بيقول
    # إنه مخفي حتى لو حالته هو ظاهر.
    assert screen._stats.isHidden() is True
    assert screen._stats_note.isHidden() is False
    assert screen._stats_note.text() == t("shell.bank.no_reconcile")
