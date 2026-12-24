"""«قارن نسختين»: الفرق بين الجدول المفتوح وملف تاني، على الشاشة.

محرك `omni.analysis.diff` كان مكتوب ومتست ومفيش شاشة بتنادي عليه. الاختبار
بيمشي من الحوار نفسه: جدول مفتوح، ملف تاني على القرص، مفتاح، ثم «قارن» —
ويتأكد من الصفوف المضافة والمشالة والمتغيّرة، والتصدير، والرفض بسبب.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app
from omni.ui.shell.compare_dialog import CompareDialog


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def _open_table() -> tuple[duckdb.DuckDBPyConnection, str]:
    """النسخة الأولى: ثلاث فواتير."""
    connection = duckdb.connect()
    connection.execute('CREATE TABLE "src" ("رقم" VARCHAR, "العميل" VARCHAR, "المبلغ" VARCHAR)')
    connection.executemany(
        'INSERT INTO "src" VALUES (?, ?, ?)',
        [("A-1", "نور", "100"), ("A-2", "سالم", "200"), ("A-3", "هدى", "300")],
    )
    return connection, "src"


def _second_version(path: Path) -> Path:
    """النسخة الثانية: A-1 اتغيّر مبلغه، A-2 اتشال، A-4 اتضاف."""
    frame = pd.DataFrame(
        {
            "رقم": ["A-1", "A-3", "A-4"],
            "العميل": ["نور", "هدى", "كريم"],
            "المبلغ": ["150", "300", "400"],
        }
    )
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    return Path(path)


def test_the_dialog_reports_added_removed_and_changed_rows(tmp_path: Path) -> None:
    """الفرق بيظهر على الشاشة: صف جديد · صف اتشال · صف اتغيّر بعموده."""
    connection, source = _open_table()
    dialog = CompareDialog(connection, source, ["رقم", "العميل", "المبلغ"])
    dialog.set_other(_second_version(tmp_path / "v2.csv"))
    dialog.compare()

    rows = dialog.rows()
    kinds = {(row["kind"], row["key"]) for row in rows}
    assert ("صف جديد", "A-4") in kinds
    assert ("صف اتشال", "A-2") in kinds
    changed = [row for row in rows if row["kind"] == "صف اتغيّر"]
    assert changed
    assert changed[0]["key"] == "A-1"
    assert changed[0]["field"] == "المبلغ"
    assert (changed[0]["before"], changed[0]["after"]) == ("100", "150")
    assert dialog.export_button.isEnabled()


def test_the_export_writes_the_rows_it_showed(tmp_path: Path) -> None:
    """التصدير بيكتب نفس صفوف الفرق بعناوينها."""
    connection, source = _open_table()
    dialog = CompareDialog(connection, source, ["رقم", "العميل", "المبلغ"])
    dialog.set_other(_second_version(tmp_path / "v2.csv"))
    dialog.compare()
    target = dialog.export(tmp_path / "diff.xlsx")

    sheet = openpyxl.load_workbook(target).active
    values = list(sheet.iter_rows(values_only=True))
    assert values[0][0] == "نوع التغيير"
    assert any(row[1] == "A-4" for row in values[1:])
    assert any(row[1] == "A-2" for row in values[1:])


def test_without_the_second_file_the_dialog_says_what_is_missing() -> None:
    """مفيش ملف تاني = سبب مكتوب، مش جدول فاضي بلا تفسير."""
    connection, source = _open_table()
    dialog = CompareDialog(connection, source, ["رقم", "العميل", "المبلغ"])

    assert dialog.compare() is None
    assert dialog.rows() == []
    assert "الملف التاني" in dialog.summary.text()
    assert not dialog.export_button.isEnabled()


def test_two_identical_versions_say_there_is_no_difference(tmp_path: Path) -> None:
    """نسختين زي بعض: الحصيلة بتقول «مفيش أي فرق» مش سكوت."""
    connection, source = _open_table()
    frame = pd.DataFrame(
        {
            "رقم": ["A-1", "A-2", "A-3"],
            "العميل": ["نور", "سالم", "هدى"],
            "المبلغ": ["100", "200", "300"],
        }
    )
    same = tmp_path / "same.csv"
    frame.to_csv(same, index=False, encoding="utf-8-sig")
    dialog = CompareDialog(connection, source, ["رقم", "العميل", "المبلغ"])
    dialog.set_other(same)
    dialog.compare()

    assert dialog.rows() == []
    assert "مفيش أي فرق" in dialog.summary.text()
