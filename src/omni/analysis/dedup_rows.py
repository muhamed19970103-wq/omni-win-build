"""شيل التكرار من جدول: خطة أولًا، وبعدها تنفيذ، وبعدها تراجع.

`dedup.py` بيقول **مين شبه مين** في عمود؛ الملف ده بيحوّل ده لخطة على صفوف
جدول حقيقي: أنهي صفوف هتتشال، وكام واحد هيفضل. الخطة بتتحسب قبل أي حذف،
والحذف بيحفظ نسخة كاملة من الجدول عشان التراجع يرجّعه زي ما كان.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import duckdb

from omni.analysis.dedup import exact_groups, fuzzy_matches
from omni.analysis.rowids import drop_relation

#: أعمدة الخطة: مفتاح المجموعة، ورقم الصف اللي هيفضل، وأرقام اللي هيتشالوا.
KEEP = "keep_rowid"
DROP = "drop_rowid"
GROUP = "group_no"


class DedupError(Exception):
    """خطأ في خطة الحذف، برسالة تشرح السبب."""


@dataclass(frozen=True, slots=True)
class DedupPlan:
    """خطة شيل التكرار: كام مجموعة، كام صف هيتشال، وكام هيفضل."""

    source: str
    column: str
    mode: str
    groups: int
    rows_before: int
    drop_rowids: tuple[int, ...]

    @property
    def rows_after(self) -> int:
        """The row count the table has once the plan runs."""
        return self.rows_before - len(self.drop_rowids)

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the screen and the report."""
        return {
            "source": self.source,
            "column": self.column,
            "mode": self.mode,
            "groups": self.groups,
            "rows_before": self.rows_before,
            "rows_dropped": len(self.drop_rowids),
            "rows_after": self.rows_after,
        }


def _quote(name: str) -> str:
    """Quote an identifier so a column called «رقم» or «select» still works."""
    return '"' + name.replace('"', '""') + '"'


def _rowids(connection: duckdb.DuckDBPyConnection, source: str) -> list[int]:
    """Every row id in the table, in table order.

    الجدول المستورد بيتسجّل كـview، والـview مالوش `rowid`: بنستعمل رقم الصف
    بالترتيب بدل ما الأداة تفشل على كل ملف استيراد.
    """
    from omni.analysis.rowids import row_number_expression  # noqa: PLC0415

    expression = row_number_expression(connection, source)
    rows = connection.execute(f"SELECT {expression} FROM {_quote(source)}").fetchall()  # noqa: S608
    return [int(row[0]) for row in rows]


def plan_duplicates(
    connection: duckdb.DuckDBPyConnection,
    source: str,
    column: str,
    *,
    mode: str = "exact",
    threshold: float = 0.9,
    block_prefix: int | None = None,
) -> DedupPlan:
    """خطة الحذف: كل مجموعة متشابهة بيفضل منها صف واحد (الأول)، والباقي بيتشال.

    مفيش حذف هنا. اللي بيرجع هو أرقام الصفوف اللي هتتشال، عشان الشاشة تعرض
    العدد للمستخدم قبل ما يوافق.
    """
    if mode not in {"exact", "fuzzy"}:
        raise DedupError(f"وضع غير معروف: {mode}")
    rowids = _rowids(connection, source)
    if not rowids:
        return DedupPlan(source, column, mode, 0, 0, ())
    values = connection.execute(
        f"SELECT CAST({_quote(column)} AS VARCHAR) FROM {_quote(source)}"  # noqa: S608
    ).fetchall()
    texts = ["" if row[0] is None else str(row[0]) for row in values]
    if mode == "exact":
        groups = exact_groups(texts)
    else:
        pairs = fuzzy_matches(texts, threshold=threshold, block_prefix=block_prefix)
        groups = _groups_from_pairs(pairs, len(texts))
    drop: list[int] = []
    for group in groups:
        ordered = sorted(group)
        drop.extend(rowids[index] for index in ordered[1:])
    return DedupPlan(source, column, mode, len(groups), len(rowids), tuple(sorted(set(drop))))


def _groups_from_pairs(pairs: Any, size: int) -> tuple[tuple[int, ...], ...]:
    """زوجين متشابهين بيبقوا مجموعة واحدة: الاتصال المتعدي على الأزواج."""
    parent = list(range(size))

    def find(index: int) -> int:
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    for match in pairs:
        left, right = int(match.left), int(match.right)
        root_left, root_right = find(left), find(right)
        if root_left != root_right:
            parent[root_right] = root_left
    buckets: dict[int, list[int]] = {}
    for index in range(size):
        buckets.setdefault(find(index), []).append(index)
    return tuple(tuple(members) for members in buckets.values() if len(members) > 1)


def backup_table_name(source: str) -> str:
    """اسم نسخة الحفظ: الجدول + الوقت، عشان نسختين ما يتلخبطوش."""
    return f"{source}__dedup_backup_{int(time.time())}"


def apply_plan(
    connection: duckdb.DuckDBPyConnection,
    plan: DedupPlan,
    *,
    backup: str | None = None,
) -> str:
    """نفّذ الخطة بعد حفظ نسخة كاملة، وارجع اسم النسخة اللي التراجع بيستخدمها."""
    if not plan.drop_rowids:
        raise DedupError("الخطة مفيش فيها صفوف تتشال")
    name = backup or backup_table_name(plan.source)
    connection.execute(
        f"CREATE TABLE {_quote(name)} AS SELECT * FROM {_quote(plan.source)}"  # noqa: S608
    )
    # الحذف المباشر ممنوع على الـview («Can only delete from base table»)،
    # والملف المستورد دايمًا view. بنبني جدول أساسي بالصفوف الباقية ونستبدل
    # المصدر بيه: الاسم بيفضل زي ما هو، والنسخة الاحتياطية فوق بتفضل للتراجع.
    from omni.analysis.rowids import row_number_expression  # noqa: PLC0415

    expression = row_number_expression(connection, plan.source)
    kept = f"{plan.source}__dedup_kept"
    placeholders = ", ".join("?" for _ in plan.drop_rowids)
    connection.execute(f"DROP TABLE IF EXISTS {_quote(kept)}")
    # رقم الصف بيتحسب في استعلام فرعي: دالة النافذة ممنوعة في WHERE مباشرة.
    connection.execute(
        f"CREATE TABLE {_quote(kept)} AS SELECT * EXCLUDE (__omni_row) FROM ("  # noqa: S608
        f" SELECT *, {expression} AS __omni_row FROM {_quote(plan.source)}"
        f") WHERE __omni_row NOT IN ({placeholders})",
        list(plan.drop_rowids),
    )
    drop_relation(connection, plan.source)
    connection.execute(f"ALTER TABLE {_quote(kept)} RENAME TO {_quote(plan.source)}")
    return name


def restore(connection: duckdb.DuckDBPyConnection, source: str, backup: str) -> int:
    """تراجع: الجدول يرجع زي ما كان من النسخة، وترجع عدد الصفوف."""
    exists = connection.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = ?", [backup]
    ).fetchone()
    if not exists or not exists[0]:
        raise DedupError(f"مفيش نسخة اسمها {backup}")
    connection.execute(f"DELETE FROM {_quote(source)}")  # noqa: S608
    connection.execute(
        f"INSERT INTO {_quote(source)} SELECT * FROM {_quote(backup)}"  # noqa: S608
    )
    counted = connection.execute(f"SELECT count(*) FROM {_quote(source)}").fetchone()  # noqa: S608
    return int(counted[0]) if counted else 0
