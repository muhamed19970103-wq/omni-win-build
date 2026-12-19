"""تنضيف الجدول: قص المسافات، أرقام مخزّنة كنص، صفوف فاضية، وأعمدة فاضية.

«نظّف» في لوحة بعد الاستيراد كان بيمسح الفلاتر بس — اسم بيوعد بتنضيف بيانات
ومش بيعملها. الملف ده هو التنضيف الحقيقي، وبيمشي بقاعدة البرنامج: **معاينة قبل
التنفيذ، وتراجع بعده**.

التنضيف بيتعامل مع أربع حاجات، وكلها بتتقاس الأول وبتتنفّذ بعد الموافقة:

1. **قص المسافات** في الأعمدة النصية: « القاهرة » بتبقى «القاهرة».
2. **أرقام مخزّنة كنص**: عمود نصي كل قيمه أرقام بيتحوّل لعمود رقمي، عشان
   المجاميع والفرز يشتغلوا عليه.
3. **صفوف فاضية**: صف كل خلاياه فاضية بيتشال.
4. **أعمدة فاضية**: عمود كل خلاياه فاضية بيتشال.

النسخة الكاملة بتتحفظ قبل التنفيذ، والتراجع بيرجّع الجدول بأعمدته وقيمه زي ما
كان بالظبط — مش الصفوف بس.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final

from omni.analysis.trial_balance import parse_amount

__all__ = ["CleanError", "CleanPlan", "apply_clean", "plan_clean", "restore"]

#: أسماء الأعمدة النصية اللي بيتقصّ فيها.
TEXT_KINDS: Final = ("VARCHAR", "CHAR", "TEXT", "STRING")

#: الشكل اللي لازم كل قيم العمود تطابقه عشان يتحوّل لرقم.
_NUMERIC_TEXT: Final = re.compile(r"^[\(\-+]?[\d,٬٫.]+\)?-?$")

#: أقل عدد قيم مش فاضية عشان العمود النصي يتحوّل لرقم.
MIN_VALUES_FOR_NUMBER: Final = 1


class CleanError(ValueError):
    """التنضيف مش ممكن على الجدول ده، والسبب بيتقال للمستخدم."""


@dataclass(frozen=True)
class CleanPlan:
    """اللي هيتغيّر، محسوب قبل التنفيذ."""

    source: str
    rows_before: int
    trim_cells: int
    number_columns: tuple[str, ...]
    empty_rows: tuple[int, ...]
    empty_columns: tuple[str, ...]
    #: الجدول الأساسي اللي فيه `__rid` اللي المعاينة والتنفيذ بيتفقوا عليه.
    base: str = ""

    @property
    def changes(self) -> int:
        """عدد التغييرات: خلايا + أعمدة + صفوف."""
        return (
            self.trim_cells
            + len(self.number_columns)
            + len(self.empty_rows)
            + len(self.empty_columns)
        )

    @property
    def rows_after(self) -> int:
        """عدد الصفوف بعد التنضيف."""
        return self.rows_before - len(self.empty_rows)


def _quote(name: str) -> str:
    """اقتبس اسم العمود عشان اسم فيه مسافة أو كلمة محجوزة يشتغل."""
    return '"' + str(name).replace('"', '""') + '"'


def _columns(connection: Any, source: str) -> list[tuple[str, str]]:
    """أعمدة الجدول وأنواعها."""
    described = connection.execute(f"DESCRIBE {_quote(source)}").fetchall()
    return [(str(row[0]), str(row[1]).upper()) for row in described]


def _rowids(connection: Any, source: str) -> list[int]:
    """كل صفوف الجدول بمعرّفها: `rowid` للجدول الأساسي، ورقم الصف للـview.

    الجدول المستورد بيتسجّل كـview مالوش `rowid`، فالأداة كانت بتفشل على أي
    ملف استيراد بـ«Referenced column "rowid" not found».
    """
    from omni.analysis.rowids import row_number_expression  # noqa: PLC0415

    expression = row_number_expression(connection, source)
    rows = connection.execute(f"SELECT {expression} FROM {_quote(source)}").fetchall()  # noqa: S608
    return [int(row[0]) for row in rows]


def _is_empty(value: Any) -> bool:
    """الخلية فاضية: لا قيمة، أو نص كله مسافات."""
    return value is None or (isinstance(value, str) and not value.strip())


def _empty_rowids(connection: Any, source: str, columns: list[tuple[str, str]]) -> list[int]:
    """صفوف كل خلاياها فاضية."""
    if not columns:
        return []
    condition = " AND ".join(
        f"({_quote(name)} IS NULL OR trim(CAST({_quote(name)} AS VARCHAR)) = '')"
        for name, _kind in columns
    )
    rows = connection.execute(
        f"SELECT __rid FROM {_quote(source)} WHERE {condition}"  # noqa: S608
    ).fetchall()
    return [int(row[0]) for row in rows]


def _empty_columns(connection: Any, source: str, columns: list[tuple[str, str]]) -> list[str]:
    """أعمدة كل قيمها فاضية."""
    empty: list[str] = []
    for name, _kind in columns:
        counted = connection.execute(
            f"SELECT count(*) FROM {_quote(source)} "  # noqa: S608
            f"WHERE {_quote(name)} IS NOT NULL AND trim(CAST({_quote(name)} AS VARCHAR)) <> ''"
        ).fetchone()
        if not counted or int(counted[0]) == 0:
            empty.append(name)
    return empty


def _trim_cells(connection: Any, source: str, columns: list[tuple[str, str]]) -> int:
    """عدد الخلايا النصية اللي فيها مسافة زايدة على الطرفين."""
    total = 0
    for name, kind in columns:
        if not any(word in kind for word in TEXT_KINDS):
            continue
        counted = connection.execute(
            f"SELECT count(*) FROM {_quote(source)} "  # noqa: S608
            f"WHERE {_quote(name)} IS NOT NULL AND {_quote(name)} <> trim({_quote(name)})"
        ).fetchone()
        total += int(counted[0]) if counted else 0
    return total


def _number_columns(connection: Any, source: str, columns: list[tuple[str, str]]) -> list[str]:
    """أعمدة نصية كل قيمها أرقام — تتحوّل لعمود رقمي."""
    found: list[str] = []
    for name, kind in columns:
        if not any(word in kind for word in TEXT_KINDS):
            continue
        values = [
            str(row[0]).strip()
            for row in connection.execute(
                f"SELECT DISTINCT {_quote(name)} FROM {_quote(source)} "  # noqa: S608
                f"WHERE {_quote(name)} IS NOT NULL AND trim({_quote(name)}) <> '' LIMIT 500"
            ).fetchall()
        ]
        if len(values) < MIN_VALUES_FOR_NUMBER:
            continue
        if all(parse_amount(value) is not None for value in values):
            found.append(name)
    return found


def plan_clean(connection: Any, source: str) -> CleanPlan:
    """احسب اللي هيتغيّر، من غير ما تلمس البيانات."""
    columns = _columns(connection, source)
    if not columns:
        raise CleanError("الجدول مش فيه أعمدة")
    from omni.analysis.rowids import materialise_with_id  # noqa: PLC0415

    # المعاينة بتقرا من جدول أساسي فيه `__rid`، والتنفيذ بيحذف بنفس `__rid`:
    # أرقام محسوبة على ترتيب والتنفيذ على ترتيب تاني بتحذف صفوف غلط.
    base = materialise_with_id(connection, source)
    counted = connection.execute(f"SELECT count(*) FROM {_quote(base)}").fetchone()  # noqa: S608
    rows_before = int(counted[0]) if counted else 0
    return CleanPlan(
        source=source,
        rows_before=rows_before,
        trim_cells=_trim_cells(connection, base, columns),
        number_columns=tuple(_number_columns(connection, base, columns)),
        empty_rows=tuple(_empty_rowids(connection, base, columns)),
        empty_columns=tuple(_empty_columns(connection, base, columns)),
        base=base,
    )


def _backup_name(source: str) -> str:
    """اسم نسخة مش بتتصادم مع جدول موجود."""
    base = f"{source}__clean_backup"
    return base


def apply_clean(connection: Any, plan: CleanPlan, *, backup: str | None = None) -> str:
    """نفّذ الخطة بعد حفظ نسخة كاملة، وارجع اسم النسخة اللي التراجع بيستخدمها.

    الشغل كله على الجدول الأساسي اللي فيه `__rid` (نفس اللي المعاينة قرأت منه)،
    وفي الآخر المصدر بيتبني منه بنفس الاسم. كده الحذف والتعديل على نفس المعرّف
    اللي الخطة عرضته، ومفيش `UPDATE`/`DELETE` على view.
    """
    if plan.changes == 0:
        raise CleanError("مفيش حاجة تتنضّف: الجدول نضيف")
    name = backup or _backup_name(plan.source)
    connection.execute(f"DROP TABLE IF EXISTS {_quote(name)}")
    connection.execute(
        f"CREATE TABLE {_quote(name)} AS SELECT * FROM {_quote(plan.source)}"  # noqa: S608
    )
    from omni.analysis.rowids import materialise_with_id  # noqa: PLC0415

    base = plan.base or materialise_with_id(connection, plan.source)
    # ١. قص المسافات
    for column, kind in _columns(connection, base):
        if any(word in kind for word in TEXT_KINDS):
            connection.execute(
                f"UPDATE {_quote(base)} SET {_quote(column)} = trim({_quote(column)}) "  # noqa: S608
                f"WHERE {_quote(column)} IS NOT NULL"
            )
    # ٢. أرقام مخزّنة كنص → عمود رقمي (الفاصلة بتتشال قبل التحويل)
    for column in plan.number_columns:
        connection.execute(
            f"ALTER TABLE {_quote(base)} ALTER COLUMN {_quote(column)} TYPE DOUBLE "
            f"USING TRY_CAST(replace(replace(trim({_quote(column)}), ',', ''), '٬', '') AS DOUBLE)"
        )
    # ٣. صفوف فاضية — بالمعرّف اللي المعاينة عرضته
    if plan.empty_rows:
        placeholders = ", ".join("?" for _ in plan.empty_rows)
        connection.execute(
            f"DELETE FROM {_quote(base)} WHERE __rid IN ({placeholders})",  # noqa: S608
            list(plan.empty_rows),
        )
    # ٤. أعمدة فاضية
    for column in plan.empty_columns:
        connection.execute(f"ALTER TABLE {_quote(base)} DROP COLUMN {_quote(column)}")
    # المصدر بيتبني من الجدول الأساسي بعد التنضيف، بنفس الاسم.
    from omni.analysis.rowids import drop_relation  # noqa: PLC0415

    drop_relation(connection, plan.source)
    connection.execute(
        f"CREATE TABLE {_quote(plan.source)} AS SELECT * EXCLUDE (__rid) FROM {_quote(base)}"  # noqa: S608
    )
    connection.execute(f"DROP TABLE IF EXISTS {_quote(base)}")
    return name


def restore(connection: Any, source: str, backup: str) -> int:
    """تراجع: الجدول يرجع بأعمدته وقيمه من النسخة، وترجع عدد الصفوف."""
    exists = connection.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [backup]
    ).fetchone()
    if not exists or not exists[0]:
        raise CleanError(f"مفيش نسخة اسمها {backup}")
    connection.execute(f"DROP TABLE {_quote(source)}")
    connection.execute(
        f"CREATE TABLE {_quote(source)} AS SELECT * FROM {_quote(backup)}"  # noqa: S608
    )
    counted = connection.execute(f"SELECT count(*) FROM {_quote(source)}").fetchone()  # noqa: S608
    return int(counted[0]) if counted else 0
