"""ترتيب وتجميع الجدول في استعلام واحد، بره خيط الواجهة.

الترتيب على ١٠ مليون صف مش شغل بيحصل في الخيط اللي بيرسم الشاشة: DuckDB بيرتّب
٦ مليون صف في ثانيتين، لكن ثانيتين في خيط الواجهة = نافذة متجمدة. عشان كده
الشغل هنا دالة عادية بتتنادى من `TaskRunner`، وبترفع نسبة تقدّم وبتسيب الفرصة
للإلغاء بين الخطوات.

الترتيب **مش** بيعدّل الجدول المفتوح: بيعمل جدول جديد مرتّب، والشاشة بتتحول
عليه. الجدول الأصلي بيفضل زي ما هو، فـ«رجّع الأصلي» مش محتاج نسخة احتياطية.

التجميع بنفس المنطق: `GROUP BY` على الأعمدة اللي تختارها، مع عدد ومجموع كل
عمود رقمي — النتيجة جدول جديد بيتفتح في نفس المساحة.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Final

__all__ = ["SortError", "SortKey", "grouped_table", "sortable_columns", "sorted_table"]

#: نسبة التقدّم قبل الاستعلام وبعده — DuckDB مابيرفعش تقدّم جوه الاستعلام.
START_PERCENT: Final = 5
QUERY_PERCENT: Final = 60
DONE_PERCENT: Final = 100

#: أنواع الأعمدة اللي مجموعها ليه معنى في التجميع.
NUMERIC_KINDS: Final = (
    "TINYINT",
    "SMALLINT",
    "INTEGER",
    "BIGINT",
    "HUGEINT",
    "FLOAT",
    "DOUBLE",
    "REAL",
    "DECIMAL",
    "NUMERIC",
)


class SortError(ValueError):
    """الترتيب أو التجميع مش ممكن، والسبب بيتقال للمستخدم."""


@dataclass(frozen=True)
class SortKey:
    """عمود واحد في الترتيب، واتجاهه."""

    column: str
    descending: bool = False

    def sql(self) -> str:
        """العمود باتجاهه، مقتبس عشان اسم فيه مسافة يشتغل."""
        direction = "DESC" if self.descending else "ASC"
        return f"{_quote(self.column)} {direction}"


def _quote(name: str) -> str:
    """اقتبس اسم عمود أو جدول."""
    return '"' + str(name).replace('"', '""') + '"'


def _columns(connection: Any, source: str) -> list[tuple[str, str]]:
    """أعمدة الجدول وأنواعها."""
    return [
        (str(row[0]), str(row[1]).upper())
        for row in connection.execute(f"DESCRIBE {_quote(source)}").fetchall()
    ]


def sortable_columns(connection: Any, source: str) -> list[str]:
    """أعمدة الجدول بترتيبها — اللي ينفع عليها الترتيب."""
    return [name for name, _kind in _columns(connection, source)]


def _target_name(source: str, suffix: str) -> str:
    """اسم جدول الناتج."""
    return f"{source}__{suffix}"


def sorted_table(
    connection: Any,
    source: str,
    keys: Sequence[SortKey],
    *,
    report: Callable[[int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> str:
    """اعمل جدول جديد مرتّب بـ`keys`، وارجع اسمه.

    الجدول الأصلي ما بيتلمسش: الشاشة بتتحوّل على الناتج، و«رجّع الأصلي» بيرجّعها
    على `source` تاني من غير أي نسخة احتياطية.
    """
    if not keys:
        raise SortError("مفيش عمود للترتيب")
    known = set(sortable_columns(connection, source))
    for key in keys:
        if key.column not in known:
            raise SortError(f"العمود «{key.column}» مش في الجدول")
    if should_cancel is not None and should_cancel():
        raise SortError("اتلغى")
    if report is not None:
        report(START_PERCENT)
    target = _target_name(source, "sorted")
    connection.execute(f"DROP TABLE IF EXISTS {_quote(target)}")
    order = ", ".join(key.sql() for key in keys)
    if report is not None:
        report(QUERY_PERCENT)
    connection.execute(
        f"CREATE TABLE {_quote(target)} AS SELECT * FROM {_quote(source)} ORDER BY {order}"  # noqa: S608
    )
    if report is not None:
        report(DONE_PERCENT)
    return target


#: كلمات في اسم العمود بتقول إنه معرّف، مش كمية: رقم قيد، كود حساب، ID…
#: جمعها مالوش معنى، فالتجميع بيسيبها بره المقاييس.
#: عدد الصفوف اللي فوقه قاعدة «القيم الفريدة = مفتاح» بتشتغل.
UNIQUE_RULE_MIN_ROWS: Final = 1000

IDENTIFIER_WORDS: Final = ("رقم", "كود", "مسلسل", "id", "no", "code", "number", "#")


def _identifier_name(name: str) -> bool:
    """هل اسم العمود بيقول إنه معرّف."""
    text = str(name).strip().lower()
    return any(word in text for word in IDENTIFIER_WORDS)


def _unique_columns(connection: Any, source: str, columns: Sequence[str]) -> set[str]:
    """الأعمدة اللي كل قيمة فيها فريدة — دي معرّفات، مش كميات تتجمع.

    استعلام واحد لكل الأعمدة: العدّ الكلي وعدد القيم المختلفة لكل عمود. عمود
    عدده الكلي = عدده المختلف معناه كل صف بقيمة مختلفة، فجمعه = مجموع مفاتيح.
    """
    if not columns:
        return set()
    counts = ", ".join(f"count(DISTINCT {_quote(name)})" for name in columns)
    query = f"SELECT count(*), {counts} FROM {_quote(source)}"  # noqa: S608
    row = connection.execute(query).fetchone()
    if row is None:
        return set()
    total = int(row[0])
    # تحت ١٠٠٠ صف، «كل قيمة فريدة» مش دليل إن العمود مفتاح: ملف ٨ صفوف فيه
    # مبالغ مختلفة كلها، ولو شيلناها التجميع بيضيّع مبالغ حقيقية. القاعدة
    # بتشتغل فوق الحد ده بس، والاسم بيفضل يحكم على أي حجم.
    if total <= UNIQUE_RULE_MIN_ROWS:
        return set()
    return {
        str(name)
        for name, distinct in zip(columns, row[1:], strict=False)
        if int(distinct) == total
    }


def grouped_table(
    connection: Any,
    source: str,
    by: Sequence[str],
    *,
    report: Callable[[int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> str:
    """اعمل جدول مجمّع على `by`: عدد الصفوف ومجموع كل عمود رقمي.

    التجميع بياخد الأعمدة اللي المستخدم اختارها بس، والرقمي بيتجمع والبقية
    بيتعدّ. الناتج جدول جديد في نفس المساحة، والأصل ما بيتلمسش.
    """
    if not by:
        raise SortError("مفيش عمود للتجميع")
    columns = _columns(connection, source)
    known = {name for name, _kind in columns}
    for column in by:
        if column not in known:
            raise SortError(f"العمود «{column}» مش في الجدول")
    candidates = [
        name
        for name, kind in columns
        if name not in by and any(word in kind for word in NUMERIC_KINDS)
    ]
    # الأعمدة اللي اسمها معرّف بتتشال من غير استعلام؛ والباقي بيتفحص مرة واحدة
    # على إن قيمه فريدة (يعني مفتاح مش كمية).
    named_out = [name for name in candidates if _identifier_name(name)]
    numeric = [name for name in candidates if name not in named_out]
    if should_cancel is not None and should_cancel():
        raise SortError("اتلغى")
    unique = _unique_columns(connection, source, numeric)
    numeric = [name for name in numeric if name not in unique]
    if should_cancel is not None and should_cancel():
        raise SortError("اتلغى")
    if report is not None:
        report(START_PERCENT)
    target = _target_name(source, "grouped")
    connection.execute(f"DROP TABLE IF EXISTS {_quote(target)}")
    keys = ", ".join(_quote(column) for column in by)
    measures = [f"count(*) AS {_quote('عدد الصفوف')}"]
    measures += [f"sum({_quote(name)}) AS {_quote('مجموع ' + name)}" for name in numeric]
    if report is not None:
        report(QUERY_PERCENT)
    connection.execute(
        f"CREATE TABLE {_quote(target)} AS SELECT {keys}, {', '.join(measures)} "  # noqa: S608
        f"FROM {_quote(source)} GROUP BY {keys} ORDER BY {keys}"
    )
    if report is not None:
        report(DONE_PERCENT)
    return target
