"""عمود رقمي مشتق من عمود نصي فيه وحدات أو عملة — والأصل مايتغيّرش.

ملفات كتير بتحطّ الرقم مع الوحدة في نفس الخلية: «١٢ مم»، «1,200.50 ج.م»،
«±0.5». الخلية دي نص، فمفيش مقياس في لوحة المعلومات ولا مجموع في التحليل،
والقارئ بيشوف جدول أرقام مش بيترسم.

الحل هنا **مش** تعديل الخلية: العمود الأصلي بيفضل بايت بايت زي ما المستخدم
كتبه، وبيتضاف جنبه عمود جديد اسمه «القطر (رقم)» بقيمة رقم. المشتق بيتقرا في
الرسم والتحليل، وبيتصدّر كعمود عادي جانب الأصل — مش بدال منه.

القيمة اللي مش قابلة للتحويل بتفضل فاضية. مفيش تخمين: خلية فيها أكتر من رقم
من غير وحدة تفصلهم، أو فيها حروف مش وحدة معروفة، بترجع ``None``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final

import polars as pl

#: اللاحقة اللي بتفرّق العمود المشتق عن الأصل، وبتتقال للمستخدم زي ما هي.
DERIVED_SUFFIX: Final = " (رقم)"

#: أقصى عدد صفوف نشتغل عليه: الملف الكبير بيتقرا كله في الذاكرة عشان العمود،
#: وفوق الحد ده بنسيب الجدول زي ما هو بدل ما ناكل ذاكرة الجهاز.
MAX_ROWS: Final = 200_000

#: نسبة الخلايا اللي لازم تتحوّل قبل ما نعتبر العمود قابل للاشتقاق.
MIN_SHARE: Final = 0.6

#: عدد الخلايا اللي بنعيّنها قبل ما نقرر — الشكل بس، مش القيم.
SAMPLE: Final = 400

#: أرقام عربية-هندية وفارسية، والفواصل العشرية والآلاف اللي بتتكتب بيها.
_DIGITS: Final = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬",
    "01234567890123456789.,",
)

#: وحدات القياس والعملات، الأطول الأول عشان «م²» تتشال قبل «م».
UNITS: Final = (
    "م²",
    "م2",
    "م³",
    "م3",
    "كجم",
    "كج",
    "مم",
    "سم",
    "طن",
    "بوصة",
    "لتر",
    "متر",
    "م",
    "ج.م",
    "جنيه",
    "ريال",
    "درهم",
    "egp",
    "usd",
    "eur",
    "mm",
    "cm",
    "kg",
    "ton",
    "inch",
    "m",
    "$",
    "€",
    "£",
)

_NUMBER: Final = re.compile(r"-?\d+(?:\.\d+)?")

#: الوحدات مرتّبة بالأطول الأول: «ج.م» قبل «م»، وإلا «م» بتاكل آخر حرف ويفضل «ج.».
UNITS_BY_LENGTH: Final = tuple(sorted(UNITS, key=len, reverse=True))

#: أي حرف بعد ما نشيل الوحدات: معناه إن الخلية مش رقم + وحدة.
_LEFTOVER: Final = re.compile(r"[^\W\d_]", re.UNICODE)


@dataclass(frozen=True)
class Derived:
    """عمود مشتق واحد: من فين جاي، واسمه، والوحدة اللي اتشالت منه."""

    source: str
    name: str
    unit: str | None
    parsed: int
    total: int

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتسجّل في نتيجة التحميل والتقرير."""
        return {
            "source": self.source,
            "name": self.name,
            "unit": self.unit,
            "parsed": self.parsed,
            "total": self.total,
        }


def _fold(value: Any) -> str:
    """نص الخلية بأرقام لاتينية وفاصلة عشرية واحدة."""
    text = str(value).strip()
    return text.translate(_DIGITS)


def _strip_unit(text: str) -> tuple[str, str | None]:
    """شيل الوحدة من آخر النص (أو أوله) ورجّع الباقي والوحدة اللي اتشالت."""
    plain = text.strip()
    for unit in UNITS_BY_LENGTH:
        if plain.endswith(unit):
            return plain[: -len(unit)].strip(), unit
        if plain.startswith(unit):
            return plain[len(unit) :].strip(), unit
    return plain, None


def _separators(text: str) -> str:
    """فواصل الآلاف بتتشال، والفاصلة العشرية هي آخر فاصل في النص.

    «1.200,50» أوروبي و«1,200.50» إنجليزي؛ الاتنين واحد بعد ما نعرف مين الأخير.
    """
    if "," in text and "." in text:
        last = max(text.rfind(","), text.rfind("."))
        return text[:last].replace(",", "").replace(".", "") + "." + text[last + 1 :]
    return text.replace(",", "")


def parse_number(value: Any) -> tuple[float | None, str | None]:
    """خلية نصية → (رقم، الوحدة) أو (None، ...) لما التحويل مش مضمون.

    «١٢ مم» → (12.0, "مم") · «1,200.50 ج.م» → (1200.5, "ج.م") ·
    «±0.5» → (0.5, None) · «١٢ ± ٠٫٥» → (12.0, None) · «غير متاح» → (None, None).
    """
    if value is None:
        return None, None
    text = _fold(value).replace(" ", "")
    if not text:
        return None, None
    if "±" in text:
        # التفاوت: الرقم الاسمي هو اللي قبل العلامة، ولو مفيش يبقى اللي بعدها.
        head, _, tail = text.partition("±")
        nominal, _unit = _strip_unit(head)
        text = head if _NUMBER.fullmatch(_separators(nominal)) else tail
    body, unit = _strip_unit(text)
    body = _separators(body)
    if not body or _LEFTOVER.search(body):
        return None, unit
    match = _NUMBER.fullmatch(body)
    if match is None:
        return None, unit
    try:
        return float(match.group()), unit
    except ValueError:  # pragma: no cover - النمط نفسه بيمنعها
        return None, unit


def _candidates(frame: pl.DataFrame) -> list[str]:
    """الأعمدة النصية اللي شكلها رقم + وحدة أو عملة."""
    found: list[str] = []
    for name, dtype in zip(frame.columns, frame.dtypes, strict=True):
        if dtype not in (pl.Utf8, pl.String):
            continue
        sample = frame.get_column(name).drop_nulls().head(SAMPLE)
        if sample.len() == 0:
            continue
        values = [parse_number(cell) for cell in sample.to_list()]
        parsed = sum(1 for number, _unit in values if number is not None)
        if parsed and parsed / sample.len() >= MIN_SHARE:
            found.append(str(name))
    return found


def _column_values(frame: pl.DataFrame, name: str) -> tuple[list[float | None], str | None]:
    """القيم الرقمية لكل صف، وأشهر وحدة في العمود."""
    numbers: list[float | None] = []
    units: dict[str, int] = {}
    for cell in frame.get_column(name).to_list():
        number, unit = parse_number(cell)
        numbers.append(number)
        if number is not None and unit:
            units[unit] = units.get(unit, 0) + 1
    common = max(units, key=lambda key: units[key]) if units else None
    return numbers, common


def with_derived(frame: pl.DataFrame) -> tuple[pl.DataFrame, list[Derived]]:
    """الجدول زي ما هو + عمود رقمي جانب كل عمود نصي فيه وحدات.

    بيرجع الجدول الجديد والأعمدة اللي اتضافت (وصف كل واحد). لو مفيش عمود
    قابل للاشتقاق بيرجع الجدول الأصلي زي ما هو، بنفس الكائن.
    """
    if frame.height > MAX_ROWS or frame.height == 0:
        return frame, []
    added: list[Derived] = []
    result = frame
    for name in _candidates(frame):
        derived_name = f"{name}{DERIVED_SUFFIX}"
        if derived_name in frame.columns:
            continue
        numbers, unit = _column_values(frame, name)
        parsed = sum(1 for number in numbers if number is not None)
        if not parsed:
            continue
        result = result.with_columns(pl.Series(derived_name, numbers, dtype=pl.Float64))
        added.append(
            Derived(
                source=name,
                name=derived_name,
                unit=unit,
                parsed=parsed,
                total=int(frame.height),
            )
        )
    return result, added


def without_derived(frame: pl.DataFrame) -> pl.DataFrame:
    """الجدول من غير الأعمدة المشتقة: التصنيف بيتقال على الأصل مش على حسابه."""
    keep = [name for name in frame.columns if not name.endswith(DERIVED_SUFFIX)]
    return frame.select(keep) if len(keep) != len(frame.columns) else frame


def derived_names(derived: list[Derived]) -> list[str]:
    """أسماء الأعمدة المشتقة — للتقرير والتصدير."""
    return [item.name for item in derived]


def note(derived: list[Derived]) -> str:
    """جملة واحدة بتقول إن فيه عمود مشتق، وإيه أصله."""
    if not derived:
        return ""
    parts = [f"{item.name} من {item.source}" for item in derived]
    return "، ".join(parts)
