"""«اطلع تقرير» على ملف حقيقي: الملف بيتكتب، وفيه البيانات، والاسم صح.

المسار ده ما كانش متست من الأول: الزرار بيفتح قايمة ويحفظ ملف، والتستات كانت
بتقف عند بناء التقرير في الذاكرة. الاختبار ده بيدوس الزرار على ملف إكسل حقيقي
ويكشف حاجتين اتظبطوا 2026-12-20:
1. التقرير كان بيقول إن «الجدول المقروء» هو نسخة الأدلة اللي البرنامج بيكتبها
   جنب التقرير (`<اسم التقرير>-source.xlsx`)، مش اسم ملف محمد.
2. الرسالة العامة لما الحفظ يفشل كانت بتقول «حصل خطأ واحنا بنقرا الملف».
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd
import pytest
from docx import Document

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QFileDialog

import omni.ui.shell.controller as controller_module
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

ROWS = 40
COLUMNS = ["رقم القيد", "البيان", "مدين", "دائن"]


def _workbook(path: Path) -> Path:
    """ملف إكسل حقيقي بأربعين صفًا وأرقام معروفة."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "قيود"
    sheet.append(COLUMNS)
    for row in range(ROWS):
        sheet.append([row + 1, f"قيد رقم {row}", 1200.75 + row, 640.25 + row])
    workbook.save(path)
    return path


@pytest.fixture(scope="module")
def app():
    """One application for the whole module."""
    return create_app([])


def _window(app: object) -> object:
    """نافذة على مشروع صغير، زي اللي البرنامج بيفتح بيها."""
    frame = pd.DataFrame(
        {f"عمود {index}": [f"قيمة {index}" for _ in range(3)] for index in range(6)}
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    window = main_window(DuckTableModel(connection, "src"), dataset_label="مشروع", frame=frame)
    window.show()
    app.processEvents()
    return window


def test_the_report_button_writes_a_real_file_with_the_data(
    app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الزرار بيكتب .docx فيه جدول الأرقام، وباسم ملف المستخدم مش نسخة الأدلة."""
    source = _workbook(tmp_path / "دفتر 2025.xlsx")
    target = tmp_path / "التقرير.docx"
    window = _window(app)
    window.shell.load_path(source)
    window.shell.wait_for_load()
    app.processEvents()

    monkeypatch.setattr(controller_module, "ask_template", lambda _parent, titles: titles[0])
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        staticmethod(lambda *_args, **_kwargs: (str(target), "docx")),
    )
    written = window.shell.export_report()
    window.close()

    assert written == target
    assert target.exists(), "الزرار رجّع مسارًا والملف مش موجود"
    assert target.stat().st_size > 10_000, f"ملف صغير كده مش تقرير: {target.stat().st_size} بايت"

    document = Document(str(target))
    text = "\n".join(paragraph.text for paragraph in document.paragraphs)
    identity = next((line for line in text.splitlines() if line.startswith("الجدول المقروء")), "")
    assert "دفتر 2025.xlsx" in identity, identity
    # نسخة الأدلة ليها سطرها في الملحق ببصمتها، لكنها مش «الجدول المقروء».
    assert "-source.xlsx" not in identity, identity
    assert f"{ROWS}" in text, "عدد الصفوف الحقيقي"
    assert document.tables, "مفيش جدول أرقام في التقرير"
    numbers = {cell.text for table in document.tables for row in table.rows for cell in row.cells}
    expected_debit = sum(1200.75 + row for row in range(ROWS))
    expected_text = f"{expected_debit:,.2f}"
    assert any(expected_text in cell for cell in numbers), (
        f"مجموع عمود مدين ({expected_text}) مش في التقرير: {sorted(numbers)[:6]}"
    )


def test_a_failed_save_names_the_step_and_the_way_out(app, tmp_path: Path, monkeypatch) -> None:
    """لو الحفظ فشل، الرسالة بتقول إن الحفظ هو اللي ما تمّش، وتقول يعمل إيه."""
    source = _workbook(tmp_path / "دفتر 2025.xlsx")
    window = _window(app)
    window.shell.load_path(source)
    window.shell.wait_for_load()
    app.processEvents()

    (tmp_path / "ملف.txt").write_text("مش مجلد", encoding="utf-8")
    seen: list[str] = []
    monkeypatch.setattr(controller_module, "ask_template", lambda _parent, titles: titles[0])
    monkeypatch.setattr(
        QFileDialog,
        "getSaveFileName",
        staticmethod(
            # مجلد مش موجود وجواه ملف بنفس الاسم: المسار ده مستحيل يتكتب.
            lambda *_args, **_kwargs: (str(tmp_path / "ملف.txt" / "ت.docx"), "docx")
        ),
    )
    monkeypatch.setattr(
        window.shell, "notify", lambda message, _kind="info": seen.append(str(message))
    )
    window.shell.export_report()
    window.close()

    assert seen, "مفيش رسالة للمستخدم"
    message = seen[-1]
    assert "حفظ التقرير" in message, message
    assert "جرّبها تاني" in message, message
    assert "FileNotFoundError" not in message, "اسم كلاس بايثون على الشاشة"
