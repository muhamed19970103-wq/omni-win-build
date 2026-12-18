"""تحديد صفوف بشرط، وتصدير المحدد كجدول جديد جنب الأصل.

التحديد ما بيغيّرش الجدول الأصلي ولا صف فيه: بيبني جدول جديد فيه الصفوف
المختارة بس. الأصل بيفضل زي ما هو، والقارئ يقدر يفتح الاتنين جنب بعض.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import duckdb

#: العلامات اللي الشرط بيستخدمها، بالعربي والإنجليزي.
OPERATORS: dict[str, str] = {
    "يساوي": "=",
    "لا يساوي": "<>",
    "أكبر من": ">",
    "أكبر من أو يساوي": ">=",
    "أصغر من": "<",
    "أصغر من أو يساوي": "<=",
    "فيه": "LIKE",
    "فاضي": "IS NULL",
    "مش فاضي": "IS NOT NULL",
}


class SelectionError(Exception):
    """شرط مش مفهوم، أو تصدير مش ممكن."""


@dataclass(frozen=True, slots=True)
class Selection:
    """نتيجة التحديد: الجدول اللي بيتفتح، وعدد صفوفه."""

    source: str
    target: str
    rows: int

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the screen."""
        return {"source": self.source, "target": self.target, "rows": self.rows}


def _quote(name: str) -> str:
    """Quote an identifier so any column name works."""
    return '"' + name.replace('"', '""') + '"'


def where_clause(column: str, operator: str, value: str) -> tuple[str, list[Any]]:
    """شرط SQL وأخذ معاملاته — مش نص متجمّع فيه قيمة المستخدم.

    القيمة بتروح كمعامل (`?`)، فاسم فيه علامة تنصيص أو `;` بيتعامل كقيمة مش
    كأمر. الأعمدة والعلامات بس هي اللي بتتجمع في النص، وكلهم من قوايم معروفة.
    """
    symbol = OPERATORS.get(operator.strip(), operator.strip())
    if symbol not in set(OPERATORS.values()):
        raise SelectionError(f"علامة غير معروفة: {operator}")
    if symbol in {"IS NULL", "IS NOT NULL"}:
        return f"{_quote(column)} {symbol}", []
    if symbol == "LIKE":
        return f"CAST({_quote(column)} AS VARCHAR) LIKE ?", [f"%{value}%"]
    return f"CAST({_quote(column)} AS VARCHAR) {symbol} ?", [value]


def count_selection(
    connection: duckdb.DuckDBPyConnection, source: str, column: str, operator: str, value: str
) -> int:
    """كام صف بيطابق الشرط — قبل أي تصدير."""
    clause, params = where_clause(column, operator, value)
    counted = connection.execute(
        f"SELECT count(*) FROM {_quote(source)} WHERE {clause}",  # noqa: S608
        params,
    ).fetchone()
    return int(counted[0]) if counted else 0


def export_selection(
    connection: duckdb.DuckDBPyConnection,
    source: str,
    column: str,
    operator: str,
    value: str,
    *,
    target: str | None = None,
) -> Selection:
    """انسخ الصفوف المطابقة لجدول جديد، وسيب الأصل ما اتغيّرش."""
    clause, params = where_clause(column, operator, value)
    name = target or f"{source}__selected_{int(time.time())}"
    connection.execute(
        f"CREATE TABLE {_quote(name)} AS SELECT * FROM {_quote(source)} WHERE {clause}",  # noqa: S608
        params,
    )
    counted = connection.execute(f"SELECT count(*) FROM {_quote(name)}").fetchone()  # noqa: S608
    return Selection(source=source, target=name, rows=int(counted[0]) if counted else 0)
