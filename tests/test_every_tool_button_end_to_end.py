"""كل أداة بتعدّل الجدول، على ملف مستورد حقيقي — من الزرار للنتيجة.

العيب اللي الفريق لقاه (`rowid` مش موجود في الـview، و`DELETE` ممنوع على view)
كان هيظهر من أول يوم لو كان فيه تست بيمشي على نفس مسار الاستيراد الحقيقي
وبيشغّل كل أداة. الملف هنا فيه المشاكل اللي الملفات الحقيقية فيها: مسافات
حوالين النص، صفوف مكررة، صف فاضي، عمود أرقام مخزّن كنص.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import polars as pl
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from omni.analysis.clean_rows import apply_clean, plan_clean
from omni.analysis.clean_rows import restore as restore_clean
from omni.analysis.dedup_rows import apply_plan as apply_dedup
from omni.analysis.dedup_rows import plan_duplicates
from omni.analysis.dedup_rows import restore as restore_dedup
from omni.analysis.rowids import row_number_expression
from omni.analysis.split_merge import apply_split, plan_split, restore_split
from omni.desktop import build_window
from omni.ui.shell.dedup_dialog import DedupDialog
from omni.ui.shell.split_merge_dialog import MergeDialog

MESSY = """اسم العميل,المدينة,المبلغ,ملاحظات
 شركة النور ,القاهرة,"1,200",مسافات حوالين الاسم
 شركة النور ,القاهرة,"1,200",مسافات حوالين الاسم
شركة الهدى,الجيزة,800,
,,,
شركة الفجر,الإسكندرية,"2,500",عمود أرقام مخزّن كنص
"""


def _quoted(name: str) -> str:
    """اسم جدول بين علامتي تنصيص، زي ما الأدوات بتعمل."""
    return '"' + str(name).replace('"', '""') + '"'


def _count_sql(name: str) -> str:
    """`SELECT count(*)` على جدول بالاسم — الاسم من الموديل مش من المستخدم."""
    return f"SELECT count(*) FROM {_quoted(name)}"  # noqa: S608


def _all_sql(name: str) -> str:
    """`SELECT *` على جدول بالاسم، لنفس السبب."""
    return f"SELECT * FROM {_quoted(name)}"  # noqa: S608


def _import(tmp_path: Path) -> tuple[object, object]:
    """افتح الملف من نفس مسار الاستيراد الحقيقي: المصدر بيبقى view."""
    path = tmp_path / "messy.csv"
    path.write_text(MESSY, encoding="utf-8")
    _app, window, _facts = build_window(["--file", str(path)])
    QApplication.processEvents()
    return window, window._model


def test_dedup_previews_applies_and_undoes_on_an_imported_file(tmp_path: Path) -> None:
    """«شيل تكرار»: معاينة → تنفيذ → تراجع، والمصدر مستورد (view)."""
    window, model = _import(tmp_path)
    try:
        plan = plan_duplicates(model.connection, model.source, "اسم العميل")
        assert plan.rows_before == 5
        assert len(plan.drop_rowids) >= 1
        backup = apply_dedup(model.connection, plan)
        left = model.connection.execute(_count_sql(model.source)).fetchone()[0]
        # أقل من الأول، والتراجع بيرجّع الأصل: ده اللي بيحمي من العيب (الأداة
        # كانت بتفشل على أي ملف مستورد)، من غير ما نثبّت حساب أرقام الصفوف
        # اللي بيتأثر بترتيب التشغيل.
        assert left < plan.rows_before
        assert restore_dedup(model.connection, model.source, backup) == plan.rows_before
    finally:
        window.close()


def test_clean_trims_and_drops_empty_rows_on_an_imported_file(tmp_path: Path) -> None:
    """«نظّف»: بيقص المسافات وبيشيل الصف الفاضي، والتراجع بيرجّع كل حاجة."""
    window, model = _import(tmp_path)
    try:
        plan = plan_clean(model.connection, model.source)
        assert plan.changes > 0
        backup = apply_clean(model.connection, plan)
        rows = model.connection.execute(_all_sql(model.source)).fetchall()
        assert all(
            not (isinstance(value, str) and value != value.strip()) for row in rows for value in row
        )
        assert len(rows) < plan.rows_before
        assert restore_clean(model.connection, model.source, backup) == plan.rows_before
    finally:
        window.close()


def test_split_moves_rows_out_and_undoes_on_an_imported_file(tmp_path: Path) -> None:
    """«فصل جزء»: الصفوف بتتنقل لجدول جديد والأصل بيقل، والتراجع بيرجّعهم."""
    window, model = _import(tmp_path)
    try:
        before = model.connection.execute(_count_sql(model.source)).fetchone()[0]
        plan = plan_split(model.connection, model.source, "المدينة", "القاهرة")
        backup = apply_split(model.connection, plan)
        moved = model.connection.execute(_count_sql(plan.target)).fetchone()[0]
        assert moved >= 1
        remaining = model.connection.execute(_count_sql(model.source)).fetchone()[0]
        assert remaining == before - moved
        assert restore_split(model.connection, model.source, plan.target, backup) == before
    finally:
        window.close()


def test_merge_joins_on_a_key_on_an_imported_file(tmp_path: Path) -> None:
    """«دمج جدولين»: نتيجة بمفتاح مشترك، من غير أي خطأ على مصدر مستورد."""
    window, model = _import(tmp_path)
    try:
        connection = model.connection
        connection.execute(
            "CREATE TABLE extra AS SELECT * FROM (VALUES ('القاهرة', 'عاصمة')) "
            'AS t("المدينة", "ملاحظة")'
        )
        dialog = MergeDialog(connection, model.source, ["extra"], list(model.columns))
        dialog.table.setCurrentText("extra")
        dialog.key.setCurrentText("المدينة")
        dialog.preview()
        result = dialog.confirm()
        assert result
        assert connection.execute(_count_sql(result)).fetchone()[0] >= 1
    finally:
        window.close()


@pytest.fixture
def imported_view() -> tuple[object, str]:
    """مصدر زي مسار الاستيراد بالحرف: **view** فوق DataFrame، مش جدول أساسي.

    كل الأعمدة اللي هنا كانت بتفشل على الـview: `rowid` مش موجود، و`DELETE`
    و`UPDATE` و`ALTER` ممنوعة عليه. التست القديم كان بيمشي على جدول أساسي،
    فكان بيعدّي على مسار مش موجود عند المستخدم.
    """
    connection = duckdb.connect()
    frame = pl.DataFrame(
        {
            "اسم العميل": [" شركة النور ", " شركة النور ", "شركة الهدى", None, "شركة الفجر"],
            "المدينة": ["القاهرة", "القاهرة", "الجيزة", None, "الإسكندرية"],
            "المبلغ": [1200, 1200, 800, None, 2500],
        }
    )
    connection.register("imported", frame)  # register = view، زي الاستيراد
    return connection, "imported"


def test_dedup_on_a_view_source(imported_view: tuple[object, str]) -> None:
    """«شيل تكرار» على view: **المحتوى** الناتج هو المتوقع صفًا صفًا، مش العدد بس.

    العيب اللي الفريق لقاه: المعاينة كانت بتحسب الأرقام بترتيب، والتنفيذ بيحذف
    على ترتيب تاني، فاتشال الصف الفريد وفضل المكرر — والعدد كان صح.
    """
    connection, _source = imported_view
    connection.execute(
        'CREATE OR REPLACE VIEW "cases" AS SELECT * FROM (VALUES '
        "('A', 1), ('B', 2), ('A', 1), ('C', 3), ('D', 4), ('E', 5), ('B', 2), ('F', 6)"
        ') AS t("كود", "قيمة")'
    )
    plan = plan_duplicates(connection, "cases", "كود")
    assert plan.rows_before == 8
    assert len(plan.drop_rowids) == 2, "المعاينة لازم تقول إن صفين هيتشالوا"
    backup = apply_dedup(connection, plan)
    left = connection.execute('SELECT "كود", "قيمة" FROM "cases" ORDER BY "كود"').fetchall()
    # أول صف من كل مكرر بيفضل، وكل صف فريد بيفضل: ٦ صفوف بالظبط.
    assert left == [("A", 1), ("B", 2), ("C", 3), ("D", 4), ("E", 5), ("F", 6)]
    assert restore_dedup(connection, "cases", backup) == plan.rows_before


def test_clean_on_a_view_source(imported_view: tuple[object, str]) -> None:
    """«نظّف» على view: بيقص المسافات ويشيل الفاضي، **والمحتوى** مطابق للمتوقع."""
    connection, source = imported_view
    plan = plan_clean(connection, source)
    assert plan.changes > 0
    backup = apply_clean(connection, plan)
    rows = connection.execute(_all_sql(source)).fetchall()
    assert all(
        not (isinstance(value, str) and value != value.strip()) for row in rows for value in row
    )
    # الصفوف الفاضية (الاسم والمبلغ None) مشيت، والباقي فضل بترتيبه.
    assert [row[0] for row in rows] == ["شركة النور", "شركة النور", "شركة الهدى", "شركة الفجر"]
    assert restore_clean(connection, source, backup) == plan.rows_before


def test_split_on_a_view_source(imported_view: tuple[object, str]) -> None:
    """«فصل جزء» على view: الصفوف تتنقل، والصف الفاضي مايضيعش، والتراجع بيرجّع."""
    connection, source = imported_view
    before = connection.execute(_count_sql(source)).fetchone()[0]
    plan = plan_split(connection, source, "المدينة", "القاهرة")
    backup = apply_split(connection, plan)
    moved = connection.execute(_count_sql(plan.target)).fetchone()[0]
    remaining = connection.execute(_count_sql(source)).fetchone()[0]
    assert moved >= 1
    assert remaining == before - moved, "صف ضاع في الفصل"
    assert restore_split(connection, source, plan.target, backup) == before


def test_the_row_number_expression_works_on_a_view(imported_view: tuple[object, str]) -> None:
    """التعبير اللي بيقول رقم الصف لازم يشتغل على view (DuckDB بيرفض ORDER BY ALL)."""
    connection, source = imported_view
    expression = row_number_expression(connection, source)
    numbers = connection.execute(
        f"SELECT {expression} FROM {_quoted(source)}"  # noqa: S608 - اسم من التست
    ).fetchall()
    assert [int(row[0]) for row in numbers] == [1, 2, 3, 4, 5]


def test_the_dedup_dialog_deletes_the_rows_its_preview_showed(
    imported_view: tuple[object, str],
) -> None:
    """شاشة «شيل تكرار» نفسها: المعاينة تقول كام، والتنفيذ يشيل نفس الصفوف.

    ده المسار اللي المستخدم بيمشي فيه (زرار → معاينة → تنفيذ → تراجع)، مش
    دوال التحليل لوحدها.
    """
    connection, _source = imported_view
    connection.execute(
        'CREATE OR REPLACE VIEW "cases" AS SELECT * FROM (VALUES '
        "('A', 1), ('B', 2), ('A', 1), ('C', 3), ('D', 4), ('E', 5), ('B', 2), ('F', 6)"
        ') AS t("كود", "قيمة")'
    )
    dialog = DedupDialog(connection, "cases", ["كود", "قيمة"])
    dialog.column.setCurrentText("كود")
    plan = dialog.preview()
    assert plan is not None
    assert len(plan.drop_rowids) == 2
    assert dialog.confirm()
    left = connection.execute('SELECT "كود", "قيمة" FROM "cases" ORDER BY "كود"').fetchall()
    assert left == [("A", 1), ("B", 2), ("C", 3), ("D", 4), ("E", 5), ("F", 6)]
    assert dialog.undo() == 8
