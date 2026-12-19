"""كل أداة بتعدّل الجدول، على ملف مستورد حقيقي — من الزرار للنتيجة.

العيب اللي الفريق لقاه (`rowid` مش موجود في الـview، و`DELETE` ممنوع على view)
كان هيظهر من أول يوم لو كان فيه تست بيمشي على نفس مسار الاستيراد الحقيقي
وبيشغّل كل أداة. الملف هنا فيه المشاكل اللي الملفات الحقيقية فيها: مسافات
حوالين النص، صفوف مكررة، صف فاضي، عمود أرقام مخزّن كنص.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from omni.analysis.clean_rows import apply_clean, plan_clean
from omni.analysis.clean_rows import restore as restore_clean
from omni.analysis.dedup_rows import apply_plan as apply_dedup
from omni.analysis.dedup_rows import plan_duplicates
from omni.analysis.dedup_rows import restore as restore_dedup
from omni.analysis.split_merge import apply_split, plan_split, restore_split
from omni.desktop import build_window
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
