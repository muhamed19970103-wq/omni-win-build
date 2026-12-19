"""فصل جزء من جدول في جدول تاني، ودمج جدولين على مفتاح.

الفصل بيمشي بنفس قاعدة شيل التكرار: خطة الأول (كام صف هيتنقل)، وبعدها تنفيذ
بيحفظ نسخة كاملة، وبعدها تراجع بيرجّع الجدول زي ما كان بالظبط. الدمج ما
بيغيّرش أي جدول: بيعمل جدول جديد من الاتنين.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import duckdb

from omni.analysis.rowids import drop_relation

#: أنواع الدمج المدعومة، واسمها في SQL.
JOIN_KINDS: dict[str, str] = {
    "inner": "INNER JOIN",
    "left": "LEFT JOIN",
    "right": "RIGHT JOIN",
    "full": "FULL JOIN",
}


class SplitMergeError(Exception):
    """خطة مش ممكنة، برسالة تشرح السبب."""


@dataclass(frozen=True, slots=True)
class SplitPlan:
    """خطة الفصل: كام صف هينتقل للجدول الجديد وكام هيفضل في الأصل."""

    source: str
    column: str
    value: str
    target: str
    rows_before: int
    moving: int

    @property
    def rows_after(self) -> int:
        """The row count the source has once the plan runs."""
        return self.rows_before - self.moving

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the screen."""
        return {
            "source": self.source,
            "column": self.column,
            "value": self.value,
            "target": self.target,
            "rows_before": self.rows_before,
            "moving": self.moving,
            "rows_after": self.rows_after,
        }


@dataclass(frozen=True, slots=True)
class MergePlan:
    """خطة الدمج: كام صف هيتولّد، وكام صف مالوش مقابل في كل ناحية."""

    left: str
    right: str
    key: str
    how: str
    target: str
    rows: int
    left_only: int
    right_only: int

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the screen."""
        return {
            "left": self.left,
            "right": self.right,
            "key": self.key,
            "how": self.how,
            "target": self.target,
            "rows": self.rows,
            "left_only": self.left_only,
            "right_only": self.right_only,
        }


def _quote(name: str) -> str:
    """Quote an identifier so any column name works."""
    return '"' + name.replace('"', '""') + '"'


def _scalar(
    connection: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> int:
    """A single number from one query, zero when it has no row."""
    found = connection.execute(sql, params or []).fetchone()
    return int(found[0]) if found and found[0] is not None else 0


def _columns(connection: duckdb.DuckDBPyConnection, table: str) -> list[str]:
    """Column names of a table, in table order."""
    described = connection.execute(f"DESCRIBE {_quote(table)}").fetchall()
    return [str(row[0]) for row in described]


def _exists(connection: duckdb.DuckDBPyConnection, table: str) -> bool:
    """Whether a table by this name is already there."""
    return bool(
        _scalar(
            connection,
            "SELECT count(*) FROM information_schema.tables WHERE table_name = ?",
            [table],
        )
    )


def split_target_name(source: str) -> str:
    """اسم جدول الفصل: الأصل + الوقت، عشان نسختين ما يتلخبطوش."""
    return f"{source}__split_{int(time.time())}"


def plan_split(
    connection: duckdb.DuckDBPyConnection,
    source: str,
    column: str,
    value: str,
    *,
    target: str | None = None,
) -> SplitPlan:
    """خطة الفصل: الصفوف اللي قيمتها بتساوي `value` هتتنقل لجدول جديد.

    مفيش نقل هنا: الخطة بتعدّ وبتقول للمستخدم كام صف هيتحرك قبل ما يوافق.
    """
    columns = _columns(connection, source)
    if column not in columns:
        raise SplitMergeError(f"مفيش عمود اسمه {column} في {source}")
    total = _scalar(connection, f"SELECT count(*) FROM {_quote(source)}")  # noqa: S608
    moving = _scalar(
        connection,
        f"SELECT count(*) FROM {_quote(source)} "  # noqa: S608
        f"WHERE CAST({_quote(column)} AS VARCHAR) = ?",
        [value],
    )
    if not moving:
        raise SplitMergeError(f"مفيش صف قيمته {value} في العمود {column}")
    name = target or split_target_name(source)
    if _exists(connection, name):
        raise SplitMergeError(f"فيه جدول بالاسم ده قبل كده: {name}")
    return SplitPlan(source, column, value, name, total, moving)


def apply_split(
    connection: duckdb.DuckDBPyConnection,
    plan: SplitPlan,
    *,
    backup: str | None = None,
) -> str:
    """نفّذ الفصل: نسخة كاملة، جدول جديد بالصفوف، وحذفهم من الأصل.

    بيرجّع اسم نسخة الحفظ اللي التراجع بيستخدمها.
    """
    saved = backup or f"{plan.source}__split_backup_{int(time.time())}"
    connection.execute(
        f"CREATE TABLE {_quote(saved)} AS SELECT * FROM {_quote(plan.source)}"  # noqa: S608
    )
    connection.execute(
        f"CREATE TABLE {_quote(plan.target)} AS SELECT * FROM {_quote(plan.source)} "  # noqa: S608
        f"WHERE CAST({_quote(plan.column)} AS VARCHAR) = ?",
        [plan.value],
    )
    # الأصل المستورد view، و`DELETE` ممنوع عليه («Can only delete from base
    # table»). بنبني جدول أساسي بالصفوف الباقية ونستبدل بيه الأصل بنفس الاسم.
    kept = f"{plan.source}__split_kept"
    connection.execute(f"DROP TABLE IF EXISTS {_quote(kept)}")
    connection.execute(
        f"CREATE TABLE {_quote(kept)} AS SELECT * FROM {_quote(plan.source)} "  # noqa: S608
        # `IS DISTINCT FROM` بدل `<>`: `NULL <> 'x'` بيرجّع NULL، فالصفوف
        # الفاضية كانت بتختفي من الأصل ومن غير ما تدخل الجدول الجديد.
        f"WHERE CAST({_quote(plan.column)} AS VARCHAR) IS DISTINCT FROM ?",
        [plan.value],
    )
    drop_relation(connection, plan.source)
    connection.execute(f"ALTER TABLE {_quote(kept)} RENAME TO {_quote(plan.source)}")
    return saved


def restore_split(
    connection: duckdb.DuckDBPyConnection, source: str, target: str, backup: str
) -> int:
    """تراجع: الأصل يرجع زي ما كان من النسخة، وجدول الفصل بيتشال."""
    if not _exists(connection, backup):
        raise SplitMergeError(f"مفيش نسخة اسمها {backup}")
    connection.execute(f"DELETE FROM {_quote(source)}")  # noqa: S608
    connection.execute(
        f"INSERT INTO {_quote(source)} SELECT * FROM {_quote(backup)}"  # noqa: S608
    )
    if _exists(connection, target):
        connection.execute(f"DROP TABLE {_quote(target)}")
    return _scalar(connection, f"SELECT count(*) FROM {_quote(source)}")  # noqa: S608


def merge_target_name(left: str, right: str) -> str:
    """اسم جدول الدمج: الجدولين + الوقت."""
    return f"{left}__{right}__merged_{int(time.time())}"


def _on_clause(key: str) -> str:
    """شرط الدمج على المفتاح، والاتنين بيتقروا كنص عشان 1 و'1' يتطابقوا."""
    return f"CAST(l.{_quote(key)} AS VARCHAR) = CAST(r.{_quote(key)} AS VARCHAR)"


def _select_list(left_columns: list[str], right_columns: list[str], key: str) -> str:
    """أعمدة النتيجة: الشمال زي ما هو، واليمين باسم واضح لو الاسم متكرر."""
    parts = [f"l.{_quote(name)} AS {_quote(name)}" for name in left_columns]
    for name in right_columns:
        if name == key:
            continue
        alias = name if name not in left_columns else f"{name}_يمين"
        parts.append(f"r.{_quote(name)} AS {_quote(alias)}")
    return ", ".join(parts)


def plan_merge(
    connection: duckdb.DuckDBPyConnection,
    left: str,
    right: str,
    key: str,
    *,
    how: str = "inner",
    target: str | None = None,
) -> MergePlan:
    """خطة الدمج: كام صف هيتولّد، وكام صف مالوش مقابل في كل ناحية.

    مفيش جدول بيتعمل هنا. الخطة بتقرا بس، عشان الشاشة تعرض الأرقام قبل
    ما المستخدم يوافق.
    """
    if how not in JOIN_KINDS:
        raise SplitMergeError(f"نوع دمج غير معروف: {how}")
    for table in (left, right):
        if key not in _columns(connection, table):
            raise SplitMergeError(f"مفيش عمود مفتاح اسمه {key} في {table}")
    clause = _on_clause(key)
    rows = _scalar(
        connection,
        f"SELECT count(*) FROM {_quote(left)} l JOIN {_quote(right)} r ON {clause}",  # noqa: S608
    )
    left_only = _scalar(
        connection,
        f"SELECT count(*) FROM {_quote(left)} l LEFT JOIN {_quote(right)} r ON {clause} "  # noqa: S608
        f"WHERE r.{_quote(key)} IS NULL",
    )
    right_only = _scalar(
        connection,
        f"SELECT count(*) FROM {_quote(right)} r LEFT JOIN {_quote(left)} l ON {clause} "  # noqa: S608
        f"WHERE l.{_quote(key)} IS NULL",
    )
    name = target or merge_target_name(left, right)
    if _exists(connection, name):
        raise SplitMergeError(f"فيه جدول بالاسم ده قبل كده: {name}")
    return MergePlan(left, right, key, how, name, rows, left_only, right_only)


def apply_merge(connection: duckdb.DuckDBPyConnection, plan: MergePlan) -> str:
    """نفّذ الدمج في جدول جديد، وسيب الجدولين الأصليين زي ما هما."""
    left_columns = _columns(connection, plan.left)
    right_columns = _columns(connection, plan.right)
    select = _select_list(left_columns, right_columns, plan.key)
    connection.execute(
        f"CREATE TABLE {_quote(plan.target)} AS SELECT {select} "  # noqa: S608
        f"FROM {_quote(plan.left)} l {JOIN_KINDS[plan.how]} {_quote(plan.right)} r "
        f"ON {_on_clause(plan.key)}"
    )
    return plan.target
