"""البحث في كل صفوف الجدول: نص واحد، وكل الأعمدة، وكل الصفوف.

الشبكة بتعرض صفحة واحدة من عشرة مليون صف، فالبحث في الصفحة الظاهرة بيدوّر
في حتة صغيرة ويقول «مفيش» وهو غلط. هنا البحث بيتبعت للقاعدة على الجدول كله،
وبيرجّع جدول ناتج فيه الصفوف المطابقة — والأصل ما بيتلمسش.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Final

__all__ = ["FindError", "search_table"]

#: أقصى عدد صفوف بتترجع من البحث: الشاشة مش مكان لعشرة مليون نتيجة.
DEFAULT_LIMIT: Final = 5000


class FindError(Exception):
    """البحث اترفض: نص فاضي، أو عمود مش موجود."""


def _quote(name: str) -> str:
    """اسم جدول أو عمود مهروب بالتنصيص."""
    return '"{}"'.format(str(name).replace('"', '""'))


def _literal(text: str) -> str:
    """نص مهروب كقيمة SQL: علامة التنصيص المفردة بتتضاعف."""
    return "'{}'".format(str(text).replace("'", "''"))


def _columns(connection: Any, source: str) -> list[str]:
    """أعمدة الجدول بأسمائها الحقيقية."""
    rows = connection.execute(f"DESCRIBE {_quote(source)}").fetchall()
    return [str(row[0]) for row in rows]


def _target_name(source: str) -> str:
    """اسم جدول الناتج، مشتق من المصدر عشان ما يتصادمش مع جدول تاني."""
    return f"{source}__found"


def search_table(
    connection: Any,
    source: str,
    text: str,
    *,
    limit: int = DEFAULT_LIMIT,
    report: Callable[[int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> str:
    """ابحث عن `text` في كل أعمدة `source`، وارجع اسم جدول النتيجة.

    البحث مش حساس لحالة الحرف (`ILIKE`)، والنص بيتطابق في أي مكان من الخلية.
    الناتج جدول جديد فيه الصفوف المطابقة بس، والأصل زي ما هو.
    """
    query = str(text or "").strip()
    if not query:
        raise FindError("اكتب كلمة تبحث عنها الأول.")
    columns = _columns(connection, source)
    if not columns:
        raise FindError("الجدول مفيش فيه أعمدة تتبحث.")
    if report is not None:
        report(10)
    if should_cancel is not None and should_cancel():
        raise FindError("اتلغى")
    pattern = _literal(f"%{query}%")
    where = " OR ".join(f"CAST({_quote(name)} AS VARCHAR) ILIKE {pattern}" for name in columns)
    target = _target_name(source)
    connection.execute(f"DROP TABLE IF EXISTS {_quote(target)}")
    if report is not None:
        report(40)
    if should_cancel is not None and should_cancel():
        raise FindError("اتلغى")
    connection.execute(
        f"CREATE TABLE {_quote(target)} AS SELECT * FROM {_quote(source)} "  # noqa: S608
        f"WHERE {where} LIMIT {int(limit)}"
    )
    if report is not None:
        report(100)
    return target


def count_rows(connection: Any, source: str) -> int:
    """عدد صفوف جدول — بتستعمل للنتيجة وللسطر اللي بيقول للمستخدم."""
    row = connection.execute(f"SELECT count(*) FROM {_quote(source)}").fetchone()  # noqa: S608
    return int(row[0]) if row is not None else 0
