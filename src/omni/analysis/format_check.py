"""فحص التنسيق: عيوب في شكل البيانات نفسها، قبل أي تحليل عليها.

الفحص بيقرا الجدول المفتوح بس، ما بيغيّرش ولا صف. كل نتيجة بتقول العمود
وكم صف فيه المشكلة وأمثلة من القيم، عشان المستخدم يشوف بعينه ويصلّح.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import duckdb

from omni.branding.catalog import t
from omni.branding.counts import count_of

#: أنواع الفحص اللي الشاشة بتعرضها، بترتيب الأهمية.
KINDS: dict[str, str] = {
    "numbers_as_text": "أرقام متخزّنة كنص",
    "whitespace": "مسافات زايدة في الأطراف",
    "mixed_dates": "تواريخ بأكثر من شكل",
    "empty_header": "عنوان عمود فاضي",
    "duplicate_header": "عنوان عمود مكرر",
    "blank_rows": "صفوف فاضية بالكامل",
}


#: أقل عدد أشكال تاريخ مختلفة يخلّي العمود «مخلوط».
DATE_SHAPES_THAT_MEAN_MIXED = 2


class FormatCheckError(Exception):
    """الفحص مش ممكن على الجدول ده."""


@dataclass(frozen=True, slots=True)
class FormatFinding:
    """عيوب نوع واحد في عمود واحد."""

    kind: str
    column: str
    rows: int
    examples: tuple[str, ...] = ()

    @property
    def label(self) -> str:
        """الاسم العربي للنوع، للعرض."""
        return KINDS.get(self.kind, self.kind)

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the screen and the report."""
        return {
            "kind": self.kind,
            "label": self.label,
            "column": self.column,
            "rows": self.rows,
            "examples": list(self.examples),
        }


@dataclass(frozen=True, slots=True)
class FormatReport:
    """حصيلة الفحص على جدول واحد."""

    source: str
    rows: int
    columns: int
    findings: tuple[FormatFinding, ...] = field(default=())

    @property
    def clean(self) -> bool:
        """مفيش ولا عيب — الجدول جاهز للتحليل زي ما هو."""
        return not self.findings

    def by_kind(self, kind: str) -> tuple[FormatFinding, ...]:
        """نتايج نوع واحد بس."""
        return tuple(finding for finding in self.findings if finding.kind == kind)

    def summary(self) -> str:
        """سطر واحد بالأرقام: كام عيب، وحجم الجدول اللي الفحص اتشغّل عليه."""
        columns = count_of(self.columns, "report.columns", latin=True)
        rows = count_of(self.rows, "components.table.rows", latin=True, group=True)
        if self.clean:
            return t("shell.format.clean", columns=columns, rows=rows)
        return t(
            "shell.format.summary",
            flaws=count_of(len(self.findings), "shell.format.noun.flaw", latin=True),
            rows=rows,
            columns=columns,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the screen."""
        return {
            "source": self.source,
            "rows": self.rows,
            "columns": self.columns,
            "clean": self.clean,
            "summary": self.summary(),
            "findings": [finding.to_dict() for finding in self.findings],
        }


def _quote(name: str) -> str:
    """Quote an identifier so any column name works."""
    return '"' + name.replace('"', '""') + '"'


def _columns(connection: duckdb.DuckDBPyConnection, source: str) -> list[tuple[str, str]]:
    """أسماء الأعمدة وأنواعها، بترتيب الجدول."""
    described = connection.execute(f"DESCRIBE {_quote(source)}").fetchall()
    return [(str(row[0]), str(row[1]).upper()) for row in described]


def _scalar(
    connection: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> int:
    """رقم واحد من استعلام، بصفر لو مفيش نتيجة."""
    found = connection.execute(sql, params or []).fetchone()
    return int(found[0]) if found and found[0] is not None else 0


def _examples(
    connection: duckdb.DuckDBPyConnection, sql: str, params: list[Any] | None = None
) -> tuple[str, ...]:
    """أول 3 قيم بتوضّح المشكلة."""
    found = connection.execute(sql, params or []).fetchall()
    return tuple(str(row[0]) for row in found[:3])


def _text_findings(
    connection: duckdb.DuckDBPyConnection, source: str, column: str
) -> list[FormatFinding]:
    """عيوب التنسيق في عمود نصّي واحد."""
    quoted = _quote(column)
    cast = f"CAST({quoted} AS VARCHAR)"
    findings: list[FormatFinding] = []

    numeric = f"regexp_matches(trim({cast}), '^-?[0-9]+(\\.[0-9]+)?$')"
    rows = _scalar(
        connection,
        f"SELECT count(*) FROM {_quote(source)} WHERE {cast} IS NOT NULL AND {numeric}",  # noqa: S608
    )
    if rows:
        examples = _examples(
            connection,
            f"SELECT {cast} FROM {_quote(source)} WHERE {cast} IS NOT NULL AND {numeric} LIMIT 3",  # noqa: S608
        )
        findings.append(FormatFinding("numbers_as_text", column, rows, examples))

    spaces = f"{cast} <> trim({cast})"
    rows = _scalar(
        connection,
        f"SELECT count(*) FROM {_quote(source)} WHERE {cast} IS NOT NULL AND {spaces}",  # noqa: S608
    )
    if rows:
        examples = _examples(
            connection,
            f"SELECT {cast} FROM {_quote(source)} WHERE {cast} IS NOT NULL AND {spaces} LIMIT 3",  # noqa: S608
        )
        findings.append(FormatFinding("whitespace", column, rows, examples))

    iso = f"regexp_matches(trim({cast}), '^[0-9]{{4}}-[0-9]{{1,2}}-[0-9]{{1,2}}$')"
    slashed = f"regexp_matches(trim({cast}), '^[0-9]{{1,2}}[/.-][0-9]{{1,2}}[/.-][0-9]{{2,4}}$')"
    shaped = _scalar(
        connection,
        f"SELECT count(DISTINCT CASE WHEN {iso} THEN 'iso' WHEN {slashed} THEN 'other' END) "  # noqa: S608
        f"FROM {_quote(source)} WHERE {cast} IS NOT NULL",
    )
    # شكلين مختلفين على الأقل = العمود مش متسق، والتصفية والتجميع بيغلطوا.
    if shaped >= DATE_SHAPES_THAT_MEAN_MIXED:
        rows = _scalar(
            connection,
            f"SELECT count(*) FROM {_quote(source)} WHERE {cast} IS NOT NULL AND {slashed}",  # noqa: S608
        )
        examples = _examples(
            connection,
            f"SELECT {cast} FROM {_quote(source)} WHERE {cast} IS NOT NULL AND {slashed} LIMIT 3",  # noqa: S608
        )
        findings.append(FormatFinding("mixed_dates", column, rows, examples))
    return findings


def check_format(connection: duckdb.DuckDBPyConnection, source: str) -> FormatReport:
    """افحص شكل الجدول: عناوين، فراغات، أرقام كنص، تواريخ مختلفة، صفوف فاضية."""
    columns = _columns(connection, source)
    if not columns:
        raise FormatCheckError(f"الجدول {source} مفيش فيه أعمدة")
    rows = _scalar(connection, f"SELECT count(*) FROM {_quote(source)}")  # noqa: S608

    findings: list[FormatFinding] = []
    seen: dict[str, int] = {}
    for name, _kind in columns:
        seen[name] = seen.get(name, 0) + 1
    for name, count in seen.items():
        if not name.strip() or name.startswith("column_"):
            findings.append(FormatFinding("empty_header", name, count))
        if count > 1:
            findings.append(FormatFinding("duplicate_header", name, count))

    for name, kind in columns:
        if kind in {"VARCHAR", "TEXT", "STRING"}:
            findings.extend(_text_findings(connection, source, name))

    if rows and columns:
        every = " AND ".join(f"{_quote(name)} IS NULL" for name, _kind in columns)
        blank = _scalar(connection, f"SELECT count(*) FROM {_quote(source)} WHERE {every}")  # noqa: S608
        if blank:
            findings.append(FormatFinding("blank_rows", "", blank))

    return FormatReport(source=source, rows=rows, columns=len(columns), findings=tuple(findings))
