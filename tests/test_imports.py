"""Importing a file: what it is, what it holds, and what it becomes."""

from __future__ import annotations

import ast
from pathlib import Path

import docx
import duckdb
import pandas as pd
import pytest
from openpyxl import Workbook

from omni.core.exceptions import OmniValueError
from omni.imports import SUPPORTED_KINDS, ImportRequest, detect_kind, execute, plan, preview
from omni.imports.service import _document_rows, _preview_document

IMPORTS_DIR = Path(__file__).resolve().parents[1] / "src" / "omni" / "imports"
FRAME = pd.DataFrame({"البند": ["إيجار", "رواتب"], "المبلغ": [12000.0, 85000.0]})


@pytest.fixture
def csv_file(tmp_path: Path) -> Path:
    """A small comma-separated file with Arabic headers."""
    target = tmp_path / "ledger.csv"
    FRAME.to_csv(target, index=False, encoding="utf-8")
    return target


@pytest.fixture
def tsv_file(tmp_path: Path) -> Path:
    """The same data, tab separated."""
    target = tmp_path / "ledger.tsv"
    FRAME.to_csv(target, index=False, sep="\t", encoding="utf-8")
    return target


@pytest.fixture
def xlsx_file(tmp_path: Path) -> Path:
    """The same data in a workbook with two sheets."""
    target = tmp_path / "ledger.xlsx"
    with pd.ExcelWriter(target) as writer:
        FRAME.to_excel(writer, sheet_name="الدفتر", index=False)
        FRAME.head(1).to_excel(writer, sheet_name="ملخص", index=False)
    return target


@pytest.fixture
def parquet_file(tmp_path: Path) -> Path:
    """The same data as parquet."""
    target = tmp_path / "ledger.parquet"
    FRAME.to_parquet(target, index=False)
    return target


def test_a_long_text_cell_does_not_make_the_file_unreadable(tmp_path) -> None:
    """خلية ١.٥ ميجا (ملاحظات أو JSON في عمود) بتتقري، مش بتوقّع الملف (DF-145).

    حد الخلية كان ميجا واحدة، والرسالة كانت تقول «الترميز أو الفاصل» — وduckdb
    نفسه بيقرا نفس الملف عادي.
    """
    path = tmp_path / "long_cell.csv"
    path.write_text(f"id,note\n1,{'x' * 1_500_000}\n2,عادي\n", encoding="utf-8")

    result = preview(ImportRequest(path, "ledger"))

    assert result.columns == ("id", "note"), result.columns
    assert result.row_count == 2, result.row_count


def test_blank_lines_before_the_header_do_not_make_the_file_look_broken(tmp_path) -> None:
    """ملف بيبدأ بتلات سطور فاضية: المعاينة تقول عمودين وصفّين، مفيش ملاحظة غلط (DF-153).

    التحميل نفسه كان بينجح، والمعاينة كانت بتقول ٠ أعمدة و٣ ملاحظات بتقول
    «فاصلة آلاف مش مقتبسة» — يعني بتقول للمستخدم إن ملفه بايظ وهو سليم.
    """
    path = tmp_path / "blank.csv"
    path.write_text("\n\n\nname,amount\nأ,10\nب,20\n", encoding="utf-8")

    result = preview(ImportRequest(path, "ledger"))

    assert result.columns == ("name", "amount"), result.columns
    assert result.row_count == 2, result.row_count
    assert len(result.rows) == 2
    assert not [note for note in result.notes if "فاصلة آلاف" in note], result.notes


def test_a_cell_with_two_lines_is_one_row_in_the_preview(tmp_path) -> None:
    """خلية فيها سطرين = صف واحد، مش صفّين (DF-152).

    العدّاد كان بيعدّ سطور الملف: ملف ٣ سطور وصفّين كان المعاينة تقول ٤ صفوف
    والجدول يعرض ٢، فالرقم اللي محمد بيشوفه قبل التحميل غلط.
    """
    path = tmp_path / "multi.csv"
    path.write_text('name,note\nأ,"سطر أول\nسطر تاني"\nب,عادي\n', encoding="utf-8")

    result = preview(ImportRequest(path, "ledger"))

    assert result.row_count == 2, result.row_count
    assert len(result.rows) == 2
    assert len(result.columns) == 2


def test_every_supported_suffix_maps_to_a_kind() -> None:
    assert SUPPORTED_KINDS[".csv"] == "csv"
    assert SUPPORTED_KINDS[".xlsx"] == "xlsx"
    assert SUPPORTED_KINDS[".parquet"] == "parquet"
    assert detect_kind("a/b/ملف.CSV") == "csv"


def test_an_unknown_suffix_is_refused() -> None:
    with pytest.raises(ValueError, match="صيغة غير مدعومة"):
        detect_kind("photo.heic")


def test_preview_reads_columns_and_rows_of_a_csv(csv_file: Path) -> None:
    result = preview(ImportRequest(csv_file, "ledger"))
    assert result.kind == "csv"
    assert result.columns == ("البند", "المبلغ")
    assert result.rows[0] == ("إيجار", 12000.0)
    assert result.row_count == 2
    assert result.delimiter == ","


def test_preview_sniffs_a_tab_separator(tsv_file: Path) -> None:
    result = preview(ImportRequest(tsv_file, "ledger"))
    assert result.delimiter == "\t"
    assert result.columns == ("البند", "المبلغ")


def test_preview_reads_a_named_sheet(xlsx_file: Path) -> None:
    summary = preview(ImportRequest(xlsx_file, "ملخص", sheet="ملخص"))
    assert summary.sheet == "ملخص"
    assert summary.row_count == 1
    assert summary.columns == ("البند", "المبلغ")


def test_preview_reads_parquet(parquet_file: Path) -> None:
    result = preview(ImportRequest(parquet_file, "ledger"))
    assert result.kind == "parquet"
    assert result.row_count == 2


def test_preview_limits_the_rows_it_shows(csv_file: Path) -> None:
    result = preview(ImportRequest(csv_file, "ledger"), limit=1)
    assert len(result.rows) == 1
    assert result.row_count == 2


def test_preview_notes_an_empty_file(tmp_path: Path) -> None:
    empty = tmp_path / "empty.csv"
    empty.write_text("البند,المبلغ\n", encoding="utf-8")
    result = preview(ImportRequest(empty, "empty"))
    assert result.rows == ()
    assert any("بلا صفوف" in note for note in result.notes)


def test_preview_is_plain_data(csv_file: Path) -> None:
    payload = preview(ImportRequest(csv_file, "ledger")).as_dict()
    assert payload["columns"] == ["البند", "المبلغ"]
    assert payload["rows"][0] == ["إيجار", 12000.0]


def test_plan_lists_the_steps(csv_file: Path) -> None:
    steps = plan(ImportRequest(csv_file, "ledger"))
    assert any("قراءة الملف" in step for step in steps)
    assert any("إنشاء الجدول: ledger" in step for step in steps)


def test_execute_registers_the_table(csv_file: Path) -> None:
    connection = duckdb.connect()
    rows = execute(ImportRequest(csv_file, "ledger"), connection)
    assert rows == 2
    total = connection.execute("SELECT count(*) FROM ledger").fetchone()[0]
    assert total == 2


def test_execute_refuses_an_empty_table_name(csv_file: Path) -> None:
    with pytest.raises(ValueError, match="اسم الجدول"):
        execute(ImportRequest(csv_file, "  "), duckdb.connect())


def test_execute_refuses_a_file_without_rows(tmp_path: Path) -> None:
    empty = tmp_path / "empty.csv"
    empty.write_text("البند,المبلغ\n", encoding="utf-8")
    with pytest.raises(ValueError, match="بلا صفوف"):
        execute(ImportRequest(empty, "empty"), duckdb.connect())


def test_the_service_imports_no_qt_and_no_ui() -> None:
    for path in IMPORTS_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                assert not any(alias.name.startswith("PySide6") for alias in node.names)
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("PySide6")
                assert not node.module.startswith("omni.ui")


def test_the_sheet_the_reader_picked_is_the_sheet_that_is_imported(tmp_path: Path) -> None:
    """ورقة «المشتريات» معروضة في المعاينة ومستوردة، مش ورقة «المبيعات» الأولى.

    الاستيراد كان بياخد `result.tables[0]` وكإن الورقة اللي اتختارت مش موجودة،
    فمحمد يشوف مشتريات في المعاينة وتدخل مبيعات من غير أي رسالة.
    """
    book = Workbook()
    sales = book.active
    sales.title = "Sales"
    sales.append(["account", "amount"])
    sales.append(["S-1", 100])
    purchases = book.create_sheet("Purchases")
    purchases.append(["supplier", "total"])
    purchases.append(["P-1", 900])
    path = tmp_path / "two-sheets.xlsx"
    book.save(path)

    shown = preview(ImportRequest(path, "wb", sheet="Purchases"))
    connection = duckdb.connect()
    execute(ImportRequest(path, "wb", sheet="Purchases"), connection)

    assert shown.sheet == "Purchases"
    assert [row[0] for row in connection.execute("DESCRIBE wb").fetchall()] == [
        "supplier",
        "total",
    ]
    assert connection.execute("SELECT * FROM wb").fetchall() == [("P-1", 900)]


def test_a_sheet_that_is_not_in_the_workbook_is_named_not_ignored(tmp_path: Path) -> None:
    """ورقة مش موجودة: رسالة بالاسم والورقات اللي فيه، مش استيراد الورقة الأولى."""
    book = Workbook()
    book.active.title = "Sales"
    book.active.append(["account", "amount"])
    book.active.append(["S-1", 100])
    path = tmp_path / "one-sheet.xlsx"
    book.save(path)

    connection = duckdb.connect()
    with pytest.raises(OmniValueError) as caught:
        execute(ImportRequest(path, "wb", sheet="Purchases"), connection)
    assert caught.value.code == "OMNI-IO-017"
    assert "Purchases" in str(caught.value)


def test_a_word_document_keeps_its_table_rows(tmp_path) -> None:
    """جدول في مستند وورد بيوصل للشاشة بصفوفه، والسطر بيعدّ الجداول والفقرات."""
    path = tmp_path / "report.docx"
    document = docx.Document()
    document.add_paragraph("تقرير المصروفات")
    table = document.add_table(rows=2, cols=2)
    for row_index, values in enumerate([["البند", "المبلغ"], ["إيجار", "5000"]]):
        for column_index, value in enumerate(values):
            table.cell(row_index, column_index).text = value
    document.add_paragraph("الإجمالي 5000")
    document.save(path)

    rows = _document_rows(path, None)
    texts = [str(row[1]) for row in rows]
    # الفقرات بترتيبها، وبعدها الجدول: عنوانه وشكله في سطر واحد، وكل صف على حدة.
    assert texts[:2] == ["تقرير المصروفات", "الإجمالي 5000"]
    assert "جدول 1 (2 صف × 2 عمود)" in texts
    assert any("البند" in text and "المبلغ" in text for text in texts)
    assert any("إيجار" in text and "5000" in text for text in texts)
    # عمود الترتيب أرقام بس، من غير أي نص.
    assert [str(row[0]) for row in rows] == [str(number) for number in range(1, len(rows) + 1)]
    preview = _preview_document(ImportRequest(path, "src"), 50)
    assert "المستند فيه 1 جدول، 2 فقرة" in preview.notes
