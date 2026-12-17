"""DF-79: نفس الجدول بيتصدّر بنفس صيغة الرقم من الكاتبين.

القياس اللي سجّل العيب: جدول فيه (0.0000123، 1250000) — `xlsxwriter` كتب
`#,##0.000000` (بيعرض 0.000012)، والكاتب المباشر كتب `#,##0.0000` (بيعرض 0.0000،
صفر كدّاب)، و`column_places([0.0000123, 1250000.0])` بيرجّع 6. نفس التصدير، جوابين.
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path

import duckdb
import pytest

from omni.storage.xlsx_direct import export_query_direct
from omni.storage.xlsx_stream import ExportResult, export_query

TABLE = "SELECT 0.0000123 AS a, 1250000.0 AS b"


def _formats(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as archive:
        styles = archive.read("xl/styles.xml").decode("utf-8")
    return set(re.findall(r'formatCode="([^"]+)"', styles))


def _both(tmp_path: Path) -> tuple[set[str], set[str]]:
    connection = duckdb.connect()
    connection.execute(f"CREATE TABLE t AS {TABLE}")
    streamed = tmp_path / "stream.xlsx"
    export_query(connection, "SELECT * FROM t", streamed, writer="xlsxwriter")
    direct = tmp_path / "direct.xlsx"
    export_query_direct(connection, "SELECT * FROM t", direct, result_factory=ExportResult)
    return _formats(streamed), _formats(direct)


def _format_of_first_number(path: Path) -> str:
    """صيغة الخلية الرقمية الأولى في الورقة، من `s=` بتاعها."""
    with zipfile.ZipFile(path) as archive:
        styles = archive.read("xl/styles.xml").decode("utf-8")
        sheet = archive.read("xl/worksheets/sheet1.xml").decode("utf-8")
    codes = dict(re.findall(r'<numFmt numFmtId="(\d+)" formatCode="([^"]+)"', styles))
    cell = re.search(r'<c r="A2"[^>]*s="(\d+)"', sheet)
    assert cell is not None, sheet[:400]
    style_index = int(cell.group(1))
    xfs = re.search(r"<cellXfs[^>]*>(.*?)</cellXfs>", styles, re.S)
    assert xfs is not None
    entries = re.findall(r"<xf[^>]*numFmtId=\"(\d+)\"", xfs.group(1))
    return codes.get(entries[style_index], "")


def test_the_direct_writer_uses_the_units_six_places(tmp_path: Path) -> None:
    """الخلية اللي فيها 0.0000123 بتتعرض ٦ خانات في الكاتبين، مش ٤ في واحد منهم."""
    connection = duckdb.connect()
    connection.execute(f"CREATE TABLE t AS {TABLE}")
    streamed = tmp_path / "s.xlsx"
    export_query(connection, "SELECT * FROM t", streamed, writer="xlsxwriter")
    direct = tmp_path / "d.xlsx"
    export_query_direct(connection, "SELECT * FROM t", direct, result_factory=ExportResult)
    assert _format_of_first_number(streamed) == "#,##0.000000"
    assert _format_of_first_number(direct) == "#,##0.000000"


def test_the_two_writers_agree_on_the_number_format_of_the_same_column(tmp_path: Path) -> None:
    streamed, direct = _both(tmp_path)
    shared = {fmt for fmt in streamed if fmt.startswith("#,##0.")}
    assert shared, streamed
    assert shared <= direct, f"الكاتب المباشر مالوش نفس الصيغة: {sorted(shared - direct)}"
