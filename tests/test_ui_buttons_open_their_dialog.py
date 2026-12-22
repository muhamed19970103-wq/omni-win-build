"""الزرار اللي بيسأل عن ملف: الضغط عليه بيسأل فعلًا، مش يرمي استثناء.

العيب اللي الاختبار ده بيحرسه: `button.clicked.connect(self.load_statement)`
والدالة `load_statement(self, path: str | None = None)`. إشارة `clicked` بتبعت
`checked: bool`، فالدالة كانت بتاخد `False` كمسار، تتخطى حوار اختيار الملف،
وتبوّظ في القارئ (`TypeError: ... not 'bool'`). من الشاشة: الزرار ساكت تمامًا.

كل تست هنا بيدوس الزرار `click()` زي المستخدم — مش بينادي الدالة — وبيتأكد من
الأثر اللي المستخدم بيشوفه: حوار الملف، أو رسالة بسبب.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pytest
from openpyxl import load_workbook

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QFileDialog

from omni.branding.catalog import t
from omni.ui.app import create_app
from omni.ui.grid import DuckTableModel
from omni.ui.shell.document_tables import DocumentTables
from omni.ui.shell.engines_panel import EnginesPanel


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


@pytest.fixture
def model() -> DuckTableModel:
    """جدول بسيط: عمود مبلغ ووصف، يكفي محرك `baseline`."""
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE src AS SELECT * FROM (VALUES "
        "('2026-01-03', 1500.0, 'إيداع عميل'), "
        "('2026-01-04', -220.5, 'سحب نقدي'), "
        "('2026-01-05', 75.25, 'رسوم بنك')) AS t(تاريخ, مبلغ, وصف)"
    )
    return DuckTableModel(connection, "src")


@pytest.fixture
def asked(monkeypatch) -> list[str]:
    """كل حوار ملف بيتفتح بيتسجّل هنا، وبيرجع مسار فاضي (المستخدم قفل)."""
    opened: list[str] = []
    monkeypatch.setattr(
        QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *_a, **_k: (opened.append("open"), ("", ""))[1]),
    )
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *_a, **_k: (opened.append("save"), ("", ""))[1]),
    )
    return opened


def test_the_load_statement_button_asks_for_a_file(model: DuckTableModel, asked: list[str]) -> None:
    """«حمّل كشف» بيسأل عن ملف الكشف — قبل الإصلاح كان بيرمي TypeError ويسكت."""
    panel = EnginesPanel(model, "light")
    panel.bank_button.click()
    assert asked == ["open"], "الزرار ما سألش عن ملف: الحوار ما اتفتحش"


def test_the_document_tables_export_button_asks_where_to_write(
    tmp_path: Path, asked: list[str]
) -> None:
    """«اكتب في إكسل» على مستند مفتوح بيسأل عن اسم ملف — مش يفيض على `bool`."""
    panel = DocumentTables()
    panel.show_source(tmp_path / "كشف.docx")
    panel.export_button.click()
    assert asked == ["save"], "الزرار ما سألش عن مسار الحفظ"


def test_the_document_tables_export_button_says_it_has_no_file(asked: list[str]) -> None:
    """«اكتب في إكسل» قبل ما يتفتح مستند بيقول إن مفيش ملف، مش يرمي استثناء."""
    panel = DocumentTables()
    panel.export_button.click()
    assert panel.status.text() == t("shell.document_tables.no_source")
    assert asked == []


def test_the_export_result_button_asks_where_to_write_after_a_run(
    model: DuckTableModel, asked: list[str]
) -> None:
    """بعد تشغيل محرك، «صدّر النتيجة» بيسأل عن اسم ملف — نفس الزرار، حالة تانية."""
    panel = EnginesPanel(model, "light")
    key = panel.picker.findData("baseline")
    assert key >= 0
    panel.picker.setCurrentIndex(key)
    assert panel.run_selected() is not None
    panel.export_button.click()
    assert asked == ["save"], "الزرار ما سألش عن مسار الحفظ"


def test_document_export_click_writes_the_workbook(tmp_path: Path, monkeypatch) -> None:
    """A click followed by a save path writes the synthetic document's tables."""
    source = Path(__file__).parent / "corpus" / "docx-fixtures" / "tables-arabic-merged.docx"
    target = tmp_path / "document.xlsx"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *_a: (str(target), "")))
    panel = DocumentTables()
    panel.show_source(source)
    panel.export_button.click()
    workbook = load_workbook(target, read_only=True)
    try:
        assert len(workbook.sheetnames) == 3
        assert workbook["جدول 1"].cell(row=2, column=2).value == 125000
    finally:
        workbook.close()


def test_engine_export_click_writes_the_csv(
    model: DuckTableModel, tmp_path: Path, monkeypatch
) -> None:
    """A selected destination receives the engine result from the real click."""
    target = tmp_path / "result.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *_a: (str(target), "")))
    panel = EnginesPanel(model, "light")
    panel.picker.setCurrentIndex(panel.picker.findData("baseline"))
    assert panel.run_selected() is not None
    panel.export_button.click()
    assert len(target.read_text(encoding="utf-8-sig").splitlines()) > 1
