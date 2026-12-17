"""مُهايئات المحرّكات: من جدول مفتوح إلى نتيجة معروضة.

كل مُهايئ بيعلن **محتاجه** من الجدول (`needs`) قبل ما يشتغل، فلو الجدول مش
فيه اللي محتاجه بيقول كده بالعربي بدل ما يخترع بيانات. وكل نتيجة بتحمل
المصدر (اسم العمود/الصف) عشان القارئ يعرف الرقم جاي منين.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Final

#: أقل عدد نقاط لقواعد الضبط: تحتها الرقم مش سلسلة، والنمط مش ذو معنى.
SPC_MINIMUM_POINTS: Final[int] = 8


class EngineError(ValueError):
    """المحرك مش قادر يشتغل على الجدول ده، والسبب مكتوب."""


@dataclass(frozen=True)
class EngineResult:
    """نتيجة محرك بشكل واحد: عنوان، صفوف، وملاحظات."""

    engine: str
    title: str
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    notes: tuple[str, ...] = field(default=())

    def to_dict(self) -> dict[str, object]:
        """النتيجة كبيانات عادية."""
        return {
            "engine": self.engine,
            "title": self.title,
            "columns": list(self.columns),
            "rows": [list(row) for row in self.rows],
            "notes": list(self.notes),
        }


@dataclass(frozen=True)
class Adapter:
    """محرك واحد وطريقة تشغيله على جدول."""

    key: str
    pack: str
    title: str
    #: اللي المحرك محتاجه من الجدول، بالعربي، بيتعرض للمستخدم لو ناقص.
    needs: str
    run: Callable[[Sequence[str], Sequence[Sequence[Any]]], EngineResult]


def _text_columns(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[int]:
    """أعمدة فيها نص فعلًا (مش أرقام ولا فاضي)."""
    found: list[int] = []
    for position in range(len(columns)):
        values = [row[position] for row in rows if position < len(row)]
        if any(isinstance(value, str) and value.strip() for value in values):
            found.append(position)
    return found


def _pii_scan(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> EngineResult:
    """`omni.security.pii`: فين البيانات الشخصية في الجدول ده."""
    from omni.security import pii  # noqa: PLC0415 - المحرك بيتحمّل وقت التشغيل

    text_positions = _text_columns(columns, rows)
    if not text_positions:
        raise EngineError("مفيش عمود نصي في الجدول — فحص البيانات الشخصية بيدوّر في النص.")
    found: list[tuple[str, ...]] = []
    kinds: dict[str, int] = {}
    for row_number, row in enumerate(rows, start=1):
        for position in text_positions:
            if position >= len(row):
                continue
            value = row[position]
            if not isinstance(value, str):
                continue
            for finding in pii.detect(value):
                kinds[finding.kind.value] = kinds.get(finding.kind.value, 0) + 1
                found.append(
                    (
                        str(row_number),
                        str(columns[position]),
                        finding.kind.value,
                        finding.preview,
                    )
                )
    notes: tuple[str, ...] = (
        "الأرقام مخفية في المعاينة — الفحص بيقول نوع البيان ومكانه مش قيمته.",
        f"أعمدة اتفحصت: {len(text_positions)} من {len(columns)}.",
    )
    if not found:
        notes = ("مفيش بيانات شخصية في الأعمدة النصية.", *notes)
    return EngineResult(
        engine="security.pii",
        title="فحص البيانات الشخصية",
        columns=("الصف", "العمود", "النوع", "معاينة مخفية"),
        rows=tuple(found),
        notes=notes,
    )


def _numeric_columns(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> list[int]:
    """أعمدة كل قيمها أرقام (أو فاضية) وفيها رقم واحد على الأقل."""
    found: list[int] = []
    for position in range(len(columns)):
        values = [row[position] for row in rows if position < len(row)]
        numbers = [
            value
            for value in values
            if isinstance(value, (int, float)) and not isinstance(value, bool)
        ]
        others = [
            value for value in values if value is not None and value != "" and value not in numbers
        ]
        if numbers and not others:
            found.append(position)
    return found


def _spc_scan(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> EngineResult:
    """`omni.engineering.spc`: قواعد Western Electric على سلسلة رقمية في الجدول."""
    from decimal import Decimal  # noqa: PLC0415 - محرك بيتحمّل وقت التشغيل

    from omni.engineering import spc  # noqa: PLC0415

    numeric = _numeric_columns(columns, rows)
    if not numeric:
        raise EngineError("مفيش عمود رقمي في الجدول — ضبط العمليات بيشتغل على قياسات.")
    hits: list[tuple[str, ...]] = []
    checked: list[str] = []
    for position in numeric:
        points = [
            Decimal(str(row[position]))
            for row in rows
            if position < len(row)
            and isinstance(row[position], (int, float))
            and not isinstance(row[position], bool)
        ]
        if len(points) < SPC_MINIMUM_POINTS:
            continue
        checked.append(columns[position])
        centre = sum(points, Decimal(0)) / Decimal(len(points))
        spread = sum(((point - centre) ** 2 for point in points), Decimal(0))
        variance = spread / Decimal(len(points) - 1)
        sigma = variance.sqrt()
        if sigma <= 0:
            continue
        for hit in spc.western_electric(points, centre=centre, sigma=sigma):
            hits.append(
                (
                    str(columns[position]),
                    f"{hit.rule} · {hit.name}",
                    str(hit.index + 1),
                    str(points[hit.index].quantize(Decimal("0.0001"))),
                )
            )
    if not checked:
        raise EngineError(
            f"كل الأعمدة الرقمية أقل من {SPC_MINIMUM_POINTS} نقاط — قواعد الضبط محتاجة "
            f"{SPC_MINIMUM_POINTS} على الأقل."
        )
    notes: tuple[str, ...] = (
        f"أعمدة اتفحصت: {', '.join(checked)} · المركز = المتوسط، "
        "والانحراف = الانحراف المعياري للعينة.",
        "رقم الصف هو أول نقطة أكملت النمط — منه تبدأ المراجعة.",
    )
    if not hits:
        notes = ("مفيش نمط خارج الضبط في الأعمدة دي.", *notes)
    return EngineResult(
        engine="engineering.spc",
        title="ضبط العمليات (Western Electric)",
        columns=("العمود", "القاعدة", "الصف", "القيمة"),
        rows=tuple(hits),
        notes=notes,
    )


def _kpi_report(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> EngineResult:
    """`omni.business.kpi`: النِسب اللي مدخلاتها موجودة بأسمائها في الجدول."""
    from omni.business import kpi  # noqa: PLC0415

    wanted = {name for entry in kpi.KPI_LIBRARY for name in entry.requires}
    present = {name: position for position, name in enumerate(columns) if name in wanted}
    if not present:
        names = ", ".join(sorted(wanted))
        raise EngineError(
            f"مفيش عمود باسم مدخل معروف ({names}) — المؤشرات بتحسب من أعمدة "
            "بأسماء صريحة، مش من تخمين."
        )

    def _mean(name: str) -> Decimal | None:
        position = present.get(name)
        if position is None:
            return None
        numbers = [
            Decimal(str(row[position]))
            for row in rows
            if position < len(row)
            and isinstance(row[position], (int, float))
            and not isinstance(row[position], bool)
        ]
        if not numbers:
            return None
        return sum(numbers, Decimal(0)) / Decimal(len(numbers))

    values = {name: _mean(name) for name in present}
    computed = kpi.compute_all({name: value for name, value in values.items() if value is not None})
    rows_out: list[tuple[str, ...]] = []
    for entry in kpi.KPI_LIBRARY:
        value = computed.get(entry.name)
        rows_out.append(
            (
                entry.name,
                entry.formula,
                "—" if value is None else str(Decimal(str(value)).quantize(Decimal("0.0001"))),
                (
                    "ناقص: " + ", ".join(sorted(set(entry.requires) - set(present)))
                    if value is None
                    else ""
                ),
            )
        )
    notes = (
        f"مدخلات موجودة: {', '.join(sorted(present))} · محسوبة من متوسط كل عمود.",
        "أي نسبة مدخلاتها ناقصة بتظهر «—» مع اسم العمود الناقص، مش صفر.",
    )
    return EngineResult(
        engine="business.kpi",
        title="مؤشرات الأداء",
        columns=("المؤشر", "المعادلة", "القيمة", "ملاحظة"),
        rows=tuple(rows_out),
        notes=notes,
    )


ADAPTERS: Final[dict[str, Adapter]] = {
    adapter.key: adapter
    for adapter in (
        Adapter(
            key="spc",
            pack="omni.engineering",
            title="ضبط العمليات (Western Electric)",
            needs="عمود رقمي فيه ٨ نقاط على الأقل",
            run=_spc_scan,
        ),
        Adapter(
            key="kpi",
            pack="omni.business",
            title="مؤشرات الأداء",
            needs="أعمدة بأسماء مدخلات معروفة (revenue · cogs · …)",
            run=_kpi_report,
        ),
        Adapter(
            key="pii",
            pack="omni.security",
            title="فحص البيانات الشخصية",
            needs="عمود نصي واحد على الأقل",
            run=_pii_scan,
        ),
    )
}


def adapter(key: str) -> Adapter:
    """مُهايئ بالاسم، أو خطأ بالاسم اللي المستخدم طلبه."""
    try:
        return ADAPTERS[key]
    except KeyError as error:
        available = ", ".join(sorted(ADAPTERS))
        raise EngineError(f"مفيش محرك اسمه «{key}». المتاح: {available}") from error


def run(key: str, columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> EngineResult:
    """شغّل محرك على جدول."""
    return adapter(key).run(columns, rows)
