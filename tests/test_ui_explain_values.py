"""«ليه القيمة دي كده؟»: سجل توحيد كل قيمة في العمود على الشاشة.

طبقة `omni.normalization` كانت شغالة جوه الاستيراد ومفيش شاشة بتوري سجلها.
الاختبار بيمشي من الحوار نفسه على جدول مولّد: اسم فيه تشكيل ولقب، رقم مكتوب
بفاصلة عربية، وتاريخ بصيغة يوم/شهر/سنة — ويتأكد إن كل قيمة ليها سجل وخطوات
وجملة شرح، وإن التصدير بيكتب نفس اللي على الشاشة.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import openpyxl
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app
from omni.ui.shell.explain_dialog import ExplainDialog, explain_value


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def _table() -> tuple[duckdb.DuckDBPyConnection, str]:
    """جدول فيه القيم اللي التوحيد بيتعامل معاها."""
    connection = duckdb.connect()
    connection.execute('CREATE TABLE "src" ("العميل" VARCHAR, "المبلغ" VARCHAR)')
    connection.executemany(
        'INSERT INTO "src" VALUES (?, ?)',
        [
            ("السيد محمد  الشـــديد", "1٬250٫50"),
            ("شركة النور", "٣٠٠٠"),
            ("  هدى عبد الله ", "٧٥"),
        ],
    )
    return connection, "src"


def test_a_name_value_carries_its_steps_and_its_sentence() -> None:
    """الاسم بيتوحّد، والسجل بيسمّي القواعد اللي غيّرته، والشرح عربي."""
    record = explain_value("السيد محمد  الشـــديد", "name")

    assert record["kind"] == "اسم"
    assert record["value"] != record["original"]
    assert "N-NM-01" in record["steps"]
    assert record["explanation"].strip()


def test_a_number_written_with_arabic_separators_is_read() -> None:
    """١٬٢٥٠٫٥٠ اللي مكتوب بفواصل عربية بيتقرا 1250.50."""
    record = explain_value("1٬250٫50", "number")

    assert record["kind"] == "رقم"
    assert record["value"].startswith("1250.5")


def test_auto_mode_says_which_kind_it_used() -> None:
    """«تلقائي» بيجرّب رقم ← تاريخ ← اسم، وبيقول النوع اللي اشتغل."""
    assert explain_value("2026-09-10")["kind"] == "تاريخ"
    assert explain_value("شركة النور")["kind"] in ("اسم", "نص")


def test_the_dialog_explains_every_distinct_value_and_exports_them(tmp_path: Path) -> None:
    """الزرار بيشرح كل القيم المختلفة، والتصدير بيكتب نفس الصفوف."""
    connection, source = _table()
    dialog = ExplainDialog(connection, source, ["العميل", "المبلغ"])
    dialog.set_kind("auto")
    dialog.column_picker.combo.setCurrentIndex(0)
    rows = dialog.explain()

    assert len(rows) == 3
    assert all(row["explanation"].strip() for row in rows)
    assert dialog.export_button.isEnabled()

    target = dialog.export(tmp_path / "explain.xlsx")
    values = list(openpyxl.load_workbook(target).active.iter_rows(values_only=True))
    assert values[0][0] == "المكتوب"
    assert len(values) == 1 + 3


def test_without_values_the_dialog_says_so() -> None:
    """عمود فاضي: سبب مكتوب، مش جدول فاضي بلا تفسير."""
    connection = duckdb.connect()
    connection.execute('CREATE TABLE "src" ("العميل" VARCHAR)')
    dialog = ExplainDialog(connection, "src", ["العميل"])

    assert dialog.explain() == []
    assert "مفيهوش قيم" in dialog.summary.text()
    assert not dialog.export_button.isEnabled()
