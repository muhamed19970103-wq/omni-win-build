"""خانات العمود في إكسل بتتحسب من كل الصفوف، مش من أول دفعة (DF-126).

العمود اللي أوله أعداد صحيحة وآخره كسر كان بياخد صفر خانات، فالكسر بيتعرض
صحيح في الملف اللي بيتبعت للعميل. التست بيمشي بدفعتين (batch_rows=2) عشان
الحالة تتحاكى من غير ما نصدّر 50 ألف صف.
"""

from __future__ import annotations

import duckdb
import openpyxl
import pytest

from omni.storage.xlsx_direct import export_query_direct
from omni.storage.xlsx_stream import ExportError, ExportResult, export_query


@pytest.fixture
def connection() -> duckdb.DuckDBPyConnection:
    """عمود أوله صحيح وآخره كسر — بالظبط الحالة اللي كانت بتغلط."""
    con = duckdb.connect()
    con.execute("CREATE TABLE t AS SELECT * FROM (VALUES (1.0),(1.0),(1.0),(0.5)) AS v(amount)")
    return con


def _last_cell(path) -> tuple[object, str]:
    sheet = openpyxl.load_workbook(path).active
    cell = sheet.cell(row=sheet.max_row, column=1)
    return cell.value, cell.number_format


def test_the_streaming_writer_formats_the_last_row(connection, tmp_path) -> None:
    """الكاتب المتدفّق: الخلية الأخيرة 0.5 بتتعرض بخانتين، مش صفر."""
    target = tmp_path / "stream.xlsx"
    export_query(connection, "SELECT amount FROM t", target, batch_rows=2)
    value, number_format = _last_cell(target)
    assert value == 0.5
    assert number_format == "#,##0.00", number_format


def test_the_direct_writer_formats_the_last_row(connection, tmp_path) -> None:
    """الكاتب المباشر: نفس الحكم — الخانات للعمود كله."""
    target = tmp_path / "direct.xlsx"
    export_query_direct(
        connection,
        "SELECT amount FROM t",
        target,
        batch_rows=2,
        result_factory=ExportResult,
        error_factory=ExportError,
    )
    value, number_format = _last_cell(target)
    assert value == 0.5
    assert number_format == "#,##0.00", number_format
