"""تاب «PDF → إكسل»: الشاشة بتعرض الجداول الأول، والكتابة بعدين.

الحراسة هنا على الترتيب اللي محمد طلبه: اختيار PDF **ما بيكتبش** أي إكسل،
والشاشة بتقول كام جدول وكام صف قبل أي كتابة؛ وبعد الكتابة بتقول إيه اللي اتكتب
فين وبأي أسماء معرّفة.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import openpyxl
import pytest
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from omni.ui.app import create_app
from omni.ui.shell.pdf_excel_screen import PdfExcelScreen

HEADER = ["Description", "Qty", "Price", "Amount"]
FIRST = [["Paper A4", "2", "100.00", "200.00"], ["Toner black", "1", "120.00", "120.00"]]
SECOND = [["Stapler", "4", "10.00", "40.00"], ["Files box", "3", "25.00", "75.00"]]


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def _grid(rows: list[list[str]]) -> Table:
    table = Table(rows, colWidths=[200, 50, 80, 90])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black)]))
    return table


@pytest.fixture
def two_tables(tmp_path: Path) -> Path:
    """جدولان محكومان في صفحة واحدة."""
    path = tmp_path / "two_tables.pdf"
    sheet = canvas.Canvas(str(path), pagesize=A4)
    for offset, rows in ((80, FIRST), (230, SECOND)):
        flowable = _grid([HEADER, *rows])
        _width, height = flowable.wrapOn(sheet, 500, 700)
        flowable.drawOn(sheet, 40, A4[1] - offset - height)
    sheet.showPage()
    sheet.save()
    return path


def _screen() -> PdfExcelScreen:
    screen = PdfExcelScreen("light")
    return screen


def test_reading_a_pdf_writes_no_excel(two_tables: Path, tmp_path: Path) -> None:
    """القراءة بتعرض بس: مفيش ملف إكسل جديد على القرص."""
    screen = _screen()
    before = set(tmp_path.iterdir())
    found = screen.load(two_tables)
    assert found >= 1
    assert set(tmp_path.iterdir()) == before, "القراءة كتبت ملف"
    count = screen._count.text()
    # العدد بيتكتب بكلمته («جدولان» مش «2 جداول»)، فالتست بيقيس الكلمة.
    assert "جدولان" in count, count
    assert "4 صفوف" in count, count


def test_the_screen_names_what_it_found(two_tables: Path) -> None:
    """سطر العدّ بيقول عدد الجداول والصفوف، والجدول بيعرض كل بلوك بسطر."""
    screen = _screen()
    found = screen.load(two_tables)
    assert screen._table.row_count == found
    assert two_tables.name in screen._count.text()


def test_writing_a_new_workbook_reports_where_and_which_names(
    two_tables: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الحفظ بيقول الملف والورقة والأسماء المعرّفة اللي اتولدت."""
    screen = _screen()
    screen.load(two_tables)
    target = tmp_path / "out.xlsx"
    monkeypatch.setattr(
        "omni.ui.shell.pdf_excel_screen.QFileDialog.getSaveFileName",
        lambda *_a, **_k: (str(target), ""),
    )
    written = screen.write()
    assert written == target
    assert target.exists()
    workbook = openpyxl.load_workbook(target)
    names = list(workbook.defined_names)
    assert names, "مفيش أسماء معرّفة في المصنف"
    message = screen._status.text()
    assert target.name in message
    for name in names:
        assert name in message, f"الاسم {name} مش في الرسالة"


def test_no_index_sheet_when_the_user_unticks_it(
    two_tables: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """«الفهرس» اختياري: لو اتشال، المصنف فيه ورق الجداول بس."""
    screen = _screen()
    screen.load(two_tables)
    screen._index.setChecked(False)
    target = tmp_path / "noindex.xlsx"
    monkeypatch.setattr(
        "omni.ui.shell.pdf_excel_screen.QFileDialog.getSaveFileName",
        lambda *_a, **_k: (str(target), ""),
    )
    assert screen.write() == target
    workbook = openpyxl.load_workbook(target)
    assert "الفهرس" not in workbook.sheetnames


def test_placing_into_an_existing_sheet_keeps_the_other_sheets(
    two_tables: Path, tmp_path: Path
) -> None:
    """«مكان في شيت موجود»: البلوك بيتلزق في الشيت المختار، والباقي ما بيتلمسش."""
    book = tmp_path / "book.xlsx"
    workbook = openpyxl.Workbook()
    workbook.active.title = "بيانات"
    workbook.active["A1"] = "قبل"
    workbook.create_sheet("تاني")["A1"] = "سيبني"
    workbook.save(book)

    screen = _screen()
    screen.load(two_tables)
    sheets = screen.set_target(book)
    assert sheets == ["بيانات", "تاني"]
    screen._existing.setChecked(True)
    screen._sheet.setCurrentText("بيانات")
    screen._cell.setText("B3")
    assert screen.write() == book

    after = openpyxl.load_workbook(book)
    assert after.sheetnames == ["بيانات", "تاني"]
    assert after["تاني"]["A1"].value == "سيبني"
    assert after["بيانات"]["B3"].value == HEADER[0]
    assert list(after.defined_names), "البلوك الملزوق مفيهوش اسم معرّف"
    assert book.name in screen._status.text()


def test_a_broken_pdf_says_what_stopped(tmp_path: Path) -> None:
    """ملف مش PDF: رسالة عربية بتقول السبب، ومفيش زرار كتابة شغال."""
    broken = tmp_path / "مش.pdf"
    broken.write_bytes(b"not a pdf at all")
    screen = _screen()
    assert screen.load(broken) == 0
    assert not screen._write.isEnabled()
    text = screen._status.text()
    assert text
    assert "حدث خطأ" not in text
