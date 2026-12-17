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

#: أقل عدد قيم لخط الأساس: قيمتين مش خط أساس.
BASELINE_MINIMUM_VALUES: Final[int] = 3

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
    #: `analysis` بيشتغل على الجدول، و`status` كارت حالة بيقول الحقيقة عن الباك.
    kind: str = "analysis"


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
        # Decimal كمان: الجدول المعروض بيوصل بالـDecimal، ولو المحرك ماعدّهوش
        # رقم كان هيقول «مفيش عمود رقمي» على جدول كله أرقام.
        numbers = [
            value
            for value in values
            if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)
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
            and isinstance(row[position], (int, float, Decimal))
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
            and isinstance(row[position], (int, float, Decimal))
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


def _baseline_scan(columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> EngineResult:
    """`omni.datasci.baseline`: خط الأساس (المتوسط) وخطأه على عمود رقمي."""
    from omni.datasci import baseline  # noqa: PLC0415

    numeric = _numeric_columns(columns, rows)
    if not numeric:
        raise EngineError("مفيش عمود رقمي — خط الأساس بيقيس أرقام.")
    out: list[tuple[str, ...]] = []
    for position in numeric:
        values = [
            row[position]
            for row in rows
            if position < len(row)
            and isinstance(row[position], (int, float, Decimal))
            and not isinstance(row[position], bool)
        ]
        if len(values) < BASELINE_MINIMUM_VALUES:
            continue
        mean = baseline.mean_baseline(values)
        errors = [abs(Decimal(str(value)) - mean) for value in values]
        mae = sum(errors, Decimal(0)) / Decimal(len(errors))
        out.append(
            (
                str(columns[position]),
                str(len(values)),
                str(mean.quantize(Decimal("0.0001"))),
                str(mae.quantize(Decimal("0.0001"))),
            )
        )
    if not out:
        raise EngineError(
            f"كل الأعمدة الرقمية أقل من {BASELINE_MINIMUM_VALUES} قيم — "
            f"خط الأساس محتاج {BASELINE_MINIMUM_VALUES} على الأقل."
        )
    notes = (
        "خط الأساس = المتوسط، والخطأ = متوسط الفرق المطلق. أي موديل لازم يغلب الرقم ده.",
        "الرقم ده مرجع مش تنبؤ — مفيش تدريب ولا تقسيم بيانات.",
    )
    return EngineResult(
        engine="datasci.baseline",
        title="خط الأساس (المتوسط)",
        columns=("العمود", "عدد القيم", "المتوسط", "متوسط الخطأ المطلق"),
        rows=tuple(out),
        notes=notes,
    )


def _public_callables(module: Any) -> tuple[str, ...]:
    """أسماء الدوال والأصناف العامة في باك مش معلن `__all__`.

    الباك اللي `__init__` بتاعه مش بيستورد موديولاته (زي `omni.service`) مش
    بيرجّع حاجة من `getmembers`، فبنمشي على الموديولات نفسها.
    """
    from importlib import import_module  # noqa: PLC0415
    from inspect import getmembers, isclass, isfunction  # noqa: PLC0415
    from pkgutil import iter_modules  # noqa: PLC0415

    found: list[str] = []
    path = getattr(module, "__path__", None)
    if path is not None:
        for info in iter_modules(path):
            try:
                child = import_module(f"{module.__name__}.{info.name}")
            except ImportError:  # pragma: no cover - موديول اختياري
                continue
            found.extend(
                name
                for name, value in getmembers(child)
                if not name.startswith("_") and (isfunction(value) or isclass(value))
            )
    if not found:
        found = [
            name
            for name, value in getmembers(module)
            if not name.startswith("_") and (isfunction(value) or isclass(value))
        ]
    return tuple(dict.fromkeys(found))


def status_cards() -> tuple[EngineResult, ...]:
    """كروت حالة للباكّات اللي مش محركات تحليل: وظايفها الحقيقية، بلا أزرار وهمية."""
    from importlib import import_module  # noqa: PLC0415

    cards: list[EngineResult] = []
    for key, pack, why in (
        ("bank", "omni.bank", "بيقرا كشوف بنك (MT940 · CAMT.053 · OFX) من ملف، مش من جدول."),
        ("batch", "omni.batch", "تشغيل دفعات ومهام مجدولة — مفيش واجهة تشغيل ليها لسه."),
        ("service", "omni.service", "خدمة HTTP ومصادقة — بتشتغل من سطر الأوامر مش من الشاشة."),
        ("notebook", "omni.notebook", "عروض نوتبوك — مفيش محرك تنفيذ متوصل."),
    ):
        try:
            module = import_module(pack)
        except ImportError:  # pragma: no cover - الباك موجود دايمًا في الشجرة
            continue
        names = tuple(getattr(module, "__all__", ()))
        if not names:
            # باك من غير `__all__`: نسمّي الدوال العامة اللي فيه بدل ما نقول صفر.
            names = _public_callables(module)
        cards.append(
            EngineResult(
                engine=key,
                title=f"{pack} — مش موصول للواجهة",
                columns=("الوظيفة", "الحالة"),
                rows=tuple((name, "متاحة في الكود، مش من الشاشة") for name in names[:12]),
                notes=(why, f"{len(names)} وظيفة معلنة في الباك."),
            )
        )
    return tuple(cards)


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
            key="baseline",
            pack="omni.datasci",
            title="خط الأساس (المتوسط)",
            needs="عمود رقمي فيه ٣ قيم على الأقل",
            run=_baseline_scan,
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
