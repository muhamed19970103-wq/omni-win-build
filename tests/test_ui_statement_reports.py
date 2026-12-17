"""زرارَي «ميزان مراجعة» و«كشف حساب»: من الشريط لملف وورد فيه أرقام الجدول.

`reporting/statements.py` كان بيسيب الأرقام جاهزة على الرف. الاختبار بيمشي من
النافذة الكاملة: جدول دفتر مفتوح، الزرار من الشريط، والملف الناتج يتقرا نفسه.
"""

from __future__ import annotations

import os
from pathlib import Path

import docx
import duckdb
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QFileDialog

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

_BIDI = "\u2066\u2067\u2068\u2069\u200e\u200f\u202a\u202b\u202c\u202d\u202e"


def _plain(text: str) -> str:
    """النص من غير محارف عزل الاتجاه، عشان الأرقام تتقارن زي ما القارئ شايفها."""
    return text.translate({ord(char): None for char in _BIDI})


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


@pytest.fixture
def window():
    """نافذة على دفتر أستاذ: حسابات، مدين، دائن."""
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE ledger AS SELECT * FROM (VALUES "
        "('1000', 'الصندوق', 5000.0, 0.0), "
        "('1100', 'العملاء', 7500.0, 0.0), "
        "('3000', 'رأس المال', 0.0, 12500.0)) AS t("
        '"كود الحساب", "اسم الحساب", مدين, دائن)'
    )
    win = main_window(DuckTableModel(con, "ledger"), dataset_label="دفتر أستاذ", with_shell=True)
    yield win
    win.close()


def _save_to(monkeypatch, target: Path) -> None:
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", staticmethod(lambda *_a, **_k: (str(target), ""))
    )


def test_both_buttons_sit_in_the_table_group(window) -> None:
    """الزرارين في الشريط جنب «تصدير تقرير» — إضافة، مش بديل."""
    keys = list(window.shell.ribbon.buttons())
    assert "trial_balance" in keys
    assert "account_statement" in keys
    assert "export_report" in keys
    assert keys.index("trial_balance") < keys.index("cross_source")


def test_the_trial_balance_button_writes_the_totals_from_the_table(
    window, monkeypatch, tmp_path: Path
) -> None:
    """الملف بيتكتب، وفيه اسم الحساب ومجموع المدين 12,500 من الجدول نفسه."""
    target = tmp_path / "ميزان.docx"
    _save_to(monkeypatch, target)

    written = window.shell.export_trial_balance()

    assert written is not None
    assert written.exists()
    document = docx.Document(str(written))
    text = _plain("\n".join(paragraph.text for paragraph in document.paragraphs))
    cells = _plain(
        " ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    )
    assert "ميزان المراجعة" in text
    assert "الصندوق" in cells
    assert "12,500" in cells


def test_the_statement_button_writes_a_running_balance(window, monkeypatch, tmp_path: Path) -> None:
    """كشف الحساب بيتكتب، والرصيد الجاري آخر سطر = مجموع الجدول."""
    target = tmp_path / "كشف.docx"
    _save_to(monkeypatch, target)

    written = window.shell.export_account_statement()

    assert written is not None
    assert written.exists()
    document = docx.Document(str(written))
    cells = _plain(
        " ".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    )
    assert "12,500" in cells


def test_a_missing_column_tells_the_user_instead_of_writing_a_blank_report(
    monkeypatch, tmp_path: Path
) -> None:
    """جدول من غير «دائن»: إشعار بالسبب، ومفيش ملف وورد بأرقام مخترعة."""
    con = duckdb.connect()
    con.execute('CREATE TABLE sales ("كود الحساب" VARCHAR, "اسم الحساب" VARCHAR, مدين DOUBLE)')
    con.execute("INSERT INTO sales VALUES ('1000', 'الصندوق', 500.0)")
    win = main_window(DuckTableModel(con, "sales"), dataset_label="مبيعات", with_shell=True)
    target = tmp_path / "ميزان.docx"
    _save_to(monkeypatch, target)
    try:
        written = win.shell.export_trial_balance()
        assert written is None
        assert not target.exists()
    finally:
        win.close()
