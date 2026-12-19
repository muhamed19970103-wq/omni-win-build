"""كاشف أخطاء عام: صف واحد يقول فيه إيه، وعمود واحد يقول فيه إيه.

الأداة دي مش نوع ملف — بتشتغل على أي جدول مفتوح، وبترجع المحركات اللي موجودة
أصلًا (`format_check` لعيوب الشكل، `anomaly.iqr_flags` للشواذ الرقمية، واستعلام
التكرار لصفوف مكررة بالكامل) في جدول نتائج واحد: النوع، الصف، العمود، التفصيل.

الكشف قراية بس: البيانات ما بتتغيّرش، فـ«رجّع الأصلي» بيرجّع الشاشة للجدول
اللي كان قبل الكشف.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Final

from omni.analysis.anomaly import iqr_flags
from omni.analysis.format_check import FormatCheckError, check_format

__all__ = ["ERROR_KINDS", "ErrorReport", "FindError", "find_errors"]

#: أنواع الملاحظات، بالترتيب اللي بتظهر بيه في الجدول.
KIND_FORMAT: Final = "تنسيق"
KIND_DUPLICATE: Final = "صف مكرر"
KIND_OUTLIER: Final = "قيمة شاذة"
ERROR_KINDS: Final = (KIND_FORMAT, KIND_DUPLICATE, KIND_OUTLIER)

#: أسماء عيوب الشكل بالعربي — التفصيل الإنجليزي من المحرك مش بيتعرض للمستخدم.
FORMAT_AR: Final = {
    "numbers_as_text": "أرقام مخزّنة كنص",
    "whitespace": "مسافات زايدة حوالين القيمة",
    "mixed_dates": "تواريخ بصيغ مختلفة في نفس العمود",
    "empty_header": "عنوان عمود فاضي",
    "duplicate_header": "عنوان عمود متكرر",
    "blank_rows": "صفوف فاضية",
}

#: أقصى عدد ملاحظات في الجدول: الشاشة مش مكان لمليون سطر.
MAX_FINDINGS: Final = 5000

#: أقصى عدد صفوف بيدخل حساب الشواذ: IQR على ١٠ مليون صف مش أداة فحص سريعة.
MAX_OUTLIER_ROWS: Final = 200_000

#: أقل عدد قيم يقدر IQR يحكم عليها. أقل من كده «مفيش مقياس» مش «مفيش شواذ».
MIN_OUTLIER_POINTS: Final = 4


class FindError(Exception):
    """الكشف ما قدرش يشتغل، برسالة تشرح السبب."""


@dataclass(frozen=True, slots=True)
class ErrorReport:
    """حصيلة الكشف: جدول النتائج، وعدد كل نوع."""

    source: str
    rows: int
    table: str
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        """كل الملاحظات."""
        return sum(self.counts.values())

    def to_dict(self) -> dict[str, Any]:
        """للشاشة والتقرير."""
        return {
            "source": self.source,
            "rows": self.rows,
            "table": self.table,
            "counts": dict(self.counts),
            "total": self.total,
        }


def _quote(name: str) -> str:
    """اسم جدول أو عمود مهروب بالتنصيص."""
    return '"' + str(name).replace('"', '""') + '"'


def _columns(connection: Any, source: str) -> list[tuple[str, str]]:
    """أسماء الأعمدة وأنواعها."""
    rows = connection.execute(f"DESCRIBE {_quote(source)}").fetchall()
    return [(str(row[0]), str(row[1]).upper()) for row in rows]


def _target(source: str) -> str:
    """اسم جدول النتائج."""
    return f"{source}__errors"


def _has_rowid(connection: Any, source: str) -> bool:
    """هل الجدول له `rowid`؟ (الجداول الأساسية ليها، والـviews لأ)."""
    try:
        connection.execute(f"SELECT rowid FROM {_quote(source)} LIMIT 1").fetchone()  # noqa: S608
    except Exception:  # الـview مش بيقبل rowid
        return False
    return True


def _row_key(connection: Any, source: str) -> str:
    """التعبير اللي بيقول رقم الصف: `rowid` أو رقم الصف في الترتيب."""
    if _has_rowid(connection, source):
        return "rowid"
    return "row_number() OVER ()"


def _duplicate_findings(connection: Any, source: str, columns: list[str]) -> list[tuple[Any, ...]]:
    """صفوف مكررة بالكامل: كل الأعمدة زي بعض، والملاحظة على الزيادة بس."""
    if not columns:
        return []
    key = _row_key(connection, source)
    names = ", ".join(_quote(name) for name in columns)
    query = (
        f"SELECT {key} AS row_key, {names} FROM {_quote(source)} "  # noqa: S608
        f"QUALIFY row_number() OVER (PARTITION BY {names}) > 1 LIMIT {MAX_FINDINGS}"
    )
    rows = connection.execute(query).fetchall()
    return [(KIND_DUPLICATE, int(row[0]), "", "الصف مكرر بالكامل في كل الأعمدة") for row in rows]


def _numeric_columns(connection: Any, source: str) -> list[str]:
    """الأعمدة اللي ليها مقياس رقمي."""
    kinds = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "FLOAT", "DOUBLE", "DECIMAL")
    return [name for name, kind in _columns(connection, source) if kind.startswith(kinds)]


def _outlier_findings(connection: Any, source: str, column: str) -> list[tuple[Any, ...]]:
    """الشواذ في عمود رقمي واحد، برقم الصف."""
    key = _row_key(connection, source)
    quoted = _quote(column)
    rows = connection.execute(
        f"SELECT {key}, {quoted} FROM {_quote(source)} "  # noqa: S608
        f"WHERE {quoted} IS NOT NULL LIMIT {MAX_OUTLIER_ROWS}"
    ).fetchall()
    if len(rows) < MIN_OUTLIER_POINTS:
        return []
    keys = [int(row[0]) for row in rows]
    values = [float(row[1]) for row in rows]
    flags = iqr_flags(values)
    return [
        (
            KIND_OUTLIER,
            keys[flag.index],
            column,
            f"{flag.value} خارج مدى العمود — القيمة دي أبعد من أي قيمة تانية فيه",
        )
        for flag in flags
    ]


def _format_findings(connection: Any, source: str) -> list[tuple[Any, ...]]:
    """عيوب شكل الجدول: عنوان فاضي، أرقام كنص، تواريخ مختلفة، خلايا فاضية."""
    try:
        report = check_format(connection, source)
    except FormatCheckError:
        return []
    return [
        (
            KIND_FORMAT,
            None,
            finding.column,
            f"{FORMAT_AR.get(finding.kind, finding.kind)} في {finding.rows} صف",
        )
        for finding in report.findings
    ]


def find_errors(
    connection: Any,
    source: str,
    *,
    report: Callable[[int], None] | None = None,
    should_cancel: Callable[[], bool] | None = None,
) -> ErrorReport:
    """اكشف أخطاء الجدول واكتب النتيجة في جدول جديد، وارجع حصيلتها."""
    columns = [name for name, _kind in _columns(connection, source)]
    if not columns:
        raise FindError("الجدول مفيش فيه أعمدة تتفحص.")
    total_rows = connection.execute(f"SELECT count(*) FROM {_quote(source)}").fetchone()  # noqa: S608
    rows = int(total_rows[0]) if total_rows is not None else 0

    findings: list[tuple[Any, ...]] = []
    steps: list[tuple[str, Callable[[], list[tuple[Any, ...]]]]] = [
        ("تنسيق", lambda: _format_findings(connection, source)),
        ("تكرار", lambda: _duplicate_findings(connection, source, columns)),
    ]
    for column in _numeric_columns(connection, source):
        # `partial` بدل lambda افتراضية: mypy مش بيعرف يستنتج نوعها.
        steps.append((f"شواذ {column}", partial(_outlier_findings, connection, source, column)))

    for index, (_name, step) in enumerate(steps):
        if should_cancel is not None and should_cancel():
            raise FindError("اتلغى")
        findings.extend(step())
        if report is not None:
            report(int((index + 1) * 90 / max(len(steps), 1)))

    target = _target(source)
    connection.execute(f"DROP TABLE IF EXISTS {_quote(target)}")
    connection.execute(
        f"CREATE TABLE {_quote(target)} "
        # «الصف» نص مش رقم: رقم الصف مش كمية، وجمعه في صف الإجمالي بيدّي رقم
        # مالوش معنى (٢ + ٦ = ٨).
        '("النوع" VARCHAR, "الصف" VARCHAR, "العمود" VARCHAR, "التفصيل" VARCHAR)'
    )
    if findings:
        connection.executemany(
            f"INSERT INTO {_quote(target)} VALUES (?, ?, ?, ?)",  # noqa: S608
            [
                (
                    finding[0],
                    None if finding[1] is None else str(finding[1]),
                    finding[2],
                    finding[3],
                )
                for finding in findings[:MAX_FINDINGS]
            ],
        )
    counts: dict[str, int] = {}
    for finding in findings[:MAX_FINDINGS]:
        counts[str(finding[0])] = counts.get(str(finding[0]), 0) + 1
    if report is not None:
        report(100)
    return ErrorReport(source=source, rows=rows, table=target, counts=counts)
