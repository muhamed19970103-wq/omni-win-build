"""مُهايئات المحرّكات: من جدول مفتوح إلى نتيجة معروضة.

كل مُهايئ بيعلن **محتاجه** من الجدول (`needs`) قبل ما يشتغل، فلو الجدول مش
فيه اللي محتاجه بيقول كده بالعربي بدل ما يخترع بيانات. وكل نتيجة بتحمل
المصدر (اسم العمود/الصف) عشان القارئ يعرف الرقم جاي منين.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, Final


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


ADAPTERS: Final[dict[str, Adapter]] = {
    adapter.key: adapter
    for adapter in (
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
