"""تحليل المصاريف والإيرادات والبنود: أين ذهب المبلغ، ومن أين جاء، وأي بند شاذ.

التلاتة سؤال واحد بأتجاهين: صفوف فيها **مبلغ** وعنوان (بند أو تصنيف أو اسم عميل)،
والتحليل بيقول:

1. **الإجمالي والعدد:** مجموع المبلغ، وعدد الصفوف اللي اتحسبت، وعدد اللي اتساب.
2. **التوزيع:** كل بند بمبلغه ونسبته من الإجمالي، مرتّب من الأكبر.
3. **التركيز:** أكبر بند ونصيبه، وأول تلاتة ونصيبهم — عشان «٩٠٪ من المصاريف في
   بندين» تبان من غير ما القارئ يجمع بإيده.
4. **الشاذ:** بند بعيد عن باقي البنود (حدود IQR)، ومبلغ سالب (مرتجع أو قيد عكسي)،
   وصف بلا عنوان.
5. **بالشهر:** لما فيه عمود تاريخ، مجموع كل شهر، وأكبر شهر ونسبته.

الفرق بين المصروف والإيراد مش في الحساب: هو في **إشارة** ما بيتقالش. الاتنين
بيتحسبوا بنفس الطريقة، والفرق إن المصروف بيتقرا «فلوس خرجت» والإيراد «فلوس دخلت».

كل رقم هنا محسوب من صف في الملف، ومفيش رقم بيتكتب بإيد.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any, Final

import polars as pl

from omni.analysis.trial_balance import _fold, parse_amount
from omni.format.numbers import number_text

#: أسماء الأعمدة المحتملة لكل دور. الأول المطابق بيكسب، وبعده الأطول.
ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "amount": (
        "المبلغ",
        "مبلغ",
        "القيمة",
        "قيمة",
        "الإجمالي",
        "الاجمالي",
        "إجمالي",
        "اجمالي",
        "الصافي",
        "صافي",
        "amount",
        "value",
        "total",
        "net",
        "debit",
        "مدين",
    ),
    "label": (
        "البند",
        "بند",
        "التصنيف",
        "تصنيف",
        "النوع",
        "نوع",
        "البيان",
        "بيان",
        "الوصف",
        "وصف",
        "اسم العميل",
        "العميل",
        "المورد",
        "category",
        "item",
        "description",
        "account",
        "vendor",
        "customer",
    ),
    "date": ("التاريخ", "تاريخ", "date", "شهر", "month", "period", "الفترة"),
}

#: حد الشاذ: مضاعف المدى الربيعي.
IQR_FACTOR: Final = 1.5

#: أقل عدد بنود عشان حدود IQR تتحسب أصلًا.
MIN_CATEGORIES_FOR_FENCE: Final = 5

#: أكبر عدد بنود بتتعرض في التوزيع.
TOP_CATEGORIES: Final = 12

#: أكبر عدد صفوف بتتعرض في «أكبر البنود».
TOP_ROWS: Final = 5

#: أقصر نص بيتقرا كتاريخ سنة-شهر (زي «2026-03»).
MONTH_TEXT_LENGTH: Final = 7

#: نص وحدة عملة: الفرق اللي بيتقال إنه صفر.
TOLERANCE: Final = 0.01


@dataclass(frozen=True)
class MoneyLine:
    """بند واحد: مبلغه ونسبته من الإجمالي."""

    label: str
    amount: float
    share: float
    rows: int

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتصدّر."""
        return {
            "البند": self.label,
            "المبلغ": round(self.amount, 2),
            "النسبة": round(self.share, 2),
            "الصفوف": self.rows,
        }


#: أسماء أعمدة مبلغ عامة: مش بتقول حاجة عن الملف، فالسطر بيفضل بالكلمة العامة.
GENERIC_AMOUNT_COLUMNS: Final[frozenset[str]] = frozenset(
    {
        "amount",
        "value",
        "total",
        "sum",
        "price",
        "المبلغ",
        "مبلغ",
        "القيمة",
        "قيمة",
        "الإجمالي",
        "الاجمالي",
        "إجمالي",
        "اجمالي",
        "السعر",
        "سعر",
    }
)


def amount_column_name(report: MoneyReport) -> str:
    """اسم عمود المبلغ زي ما هو مكتوب في الملف، أو ``""`` لو الاسم عام.

    «مصاريف 1,200.50» على ملف عموده اسمه «إيجار المحل» بيقول كلمة من عندنا؛
    القارئ محتاج اسم العمود اللي في ملفه هو.
    """
    name = str(report.roles.get("amount", "")).strip()
    return "" if name.lower() in GENERIC_AMOUNT_COLUMNS else name


@dataclass(frozen=True)
class MoneyReport:
    """تحليل مصاريف أو إيرادات أو بنود: التوزيع والتركيز والشاذ والشهور."""

    rows: int
    counted: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    total: float
    lines: tuple[MoneyLine, ...] = ()
    largest_rows: tuple[MoneyLine, ...] = ()
    unusual: tuple[str, ...] = ()
    months: tuple[MoneyLine, ...] = ()
    median: float = 0.0
    mean: float = 0.0
    negatives: int = 0
    unreadable: int = 0
    direction: str = "expense"

    @property
    def usable(self) -> bool:
        """فيه عمود مبلغ؟ من غيره مفيش تحليل فلوس."""
        return "amount" in self.roles

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتسجّل."""
        return {
            "rows": self.rows,
            "counted": self.counted,
            "columns": list(self.columns),
            "roles": dict(self.roles),
            "usable": self.usable,
            "total": round(self.total, 2),
            "lines": [line.to_dict() for line in self.lines],
            "largest_rows": [line.to_dict() for line in self.largest_rows],
            "unusual": list(self.unusual),
            "months": [line.to_dict() for line in self.months],
            "median": round(self.median, 2),
            "mean": round(self.mean, 2),
            "negatives": self.negatives,
            "unreadable": self.unreadable,
            "direction": self.direction,
        }

    def top_share(self) -> float:
        """نصيب أكبر بند من الإجمالي، بالنسبة المئوية."""
        return self.lines[0].share if self.lines else 0.0

    def top_three_share(self) -> float:
        """نصيب أول تلات بنود موجبة مجتمعة.

        البند السالب (مرتجع) بيقلّل النصيب، فجمعه مع الموجب كان بيطلع أكتر من
        ١٠٠٪ («أول تلاتة ١٠٠.٩٪») وده رقم ميتقراش.
        """
        return round(sum(line.share for line in self.lines[:3] if line.share > 0), 2)

    def headline(self) -> str:
        """جملة واحدة: الإجمالي، والعدد، وأكبر بند بنصيبه."""
        if not self.usable:
            return "مفيش عمود مبلغ، فمفيش فلوس تتحلل."
        word = "مصاريف" if self.direction == "expense" else "إيرادات"
        if not self.lines:
            return f"{word}: الإجمالي {number_text(self.total, 'money')} من {self.counted} صف."
        top = self.lines[0]
        sentence = (
            f"{word}: الإجمالي {number_text(self.total, 'money')} من {self.counted} صف · "
            f"أكبر بند «{top.label}» بـ{number_text(top.amount, 'money')} "
            f"({top.share:.1f}%) · أول تلاتة {self.top_three_share():.1f}%."
        )
        if self.negatives:
            sentence += f" · {self.negatives} صف بمبلغ سالب."
        return sentence


def _assign_roles(columns: list[str]) -> dict[str, str]:
    """دور كل عمود: مطابقة تامة الأول، وبعدها جزئية بالأطول."""
    folded = {_fold(column): column for column in columns}
    roles: dict[str, str] = {}
    taken: set[str] = set()
    for role, names in ROLE_NAMES.items():
        for name in names:
            hit = folded.get(_fold(name))
            if hit is not None and hit not in taken:
                roles[role] = hit
                taken.add(hit)
                break
    for role, names in ROLE_NAMES.items():
        if role in roles:
            continue
        best: str | None = None
        best_length = 0
        for name in names:
            for column in columns:
                if column in taken:
                    continue
                if _fold(name) in _fold(column) and len(name) > best_length:
                    best = column
                    best_length = len(name)
        if best is not None:
            roles[role] = best
            taken.add(best)
    return roles


def _month_of(value: Any) -> str | None:
    """الشهر من خلية تاريخ، أو ``None`` لو مش تاريخ."""
    if value is None:
        return None
    if isinstance(value, datetime | date):
        return f"{value.year:04d}-{value.month:02d}"
    text = str(value).strip()
    if not text:
        return None
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%m/%d/%Y", "%Y-%m"):
        try:
            parsed = datetime.strptime(text[:10], pattern).replace(tzinfo=UTC)
        except ValueError:
            continue
        return f"{parsed.year:04d}-{parsed.month:02d}"
    # «2026-03» أو «مارس 2026»: الشهر الأول من النص كفاية لو كان سنة-شهر.
    if len(text) >= MONTH_TEXT_LENGTH and text[:4].isdigit() and text[4] in "-/":
        month = text[5:7]
        if month.isdigit():
            return f"{text[:4]}-{int(month):02d}"
    return None


def _shares(amounts: dict[str, float], counts: dict[str, int], total: float) -> list[MoneyLine]:
    """بنود بمبالغها ونسبها، من الأكبر للأصغر."""
    lines = [
        MoneyLine(
            label=label,
            amount=amount,
            share=round(amount / total * 100, 2) if abs(total) > TOLERANCE else 0.0,
            rows=counts[label],
        )
        for label, amount in amounts.items()
    ]
    lines.sort(key=lambda line: (-abs(line.amount), line.label))
    return lines


def _unusual(values: list[float], labels: list[str]) -> tuple[str, ...]:
    """بند بعيد عن باقي البنود (IQR)، ومبلغ سالب، وبند بلا عنوان."""
    found: list[str] = []
    if any(not label.strip() for label in labels):
        found.append("صف بلا عنوان")
    negatives = [label for label, value in zip(labels, values, strict=True) if value < -TOLERANCE]
    if negatives:
        found.append(f"مبلغ سالب في {len(negatives)} صف (مرتجع أو قيد عكسي): {negatives[0]}")
    if len(values) < MIN_CATEGORIES_FOR_FENCE:
        return tuple(found)
    ordered = sorted(values)
    middle = len(ordered) // 2
    lower = ordered[:middle]
    upper = ordered[middle:]
    q1 = lower[len(lower) // 2]
    q3 = upper[len(upper) // 2]
    spread = q3 - q1
    high = q3 + IQR_FACTOR * spread
    low = q1 - IQR_FACTOR * spread
    for label, value in zip(labels, values, strict=True):
        if value > high or value < low:
            amount = number_text(value, "money")
            span = f"{number_text(low, 'money')} – {number_text(high, 'money')}"
            found.append(f"{label}: {amount} خارج المدى ({span})")
    return tuple(found)


def analyse_money(frame: pl.DataFrame | None, *, direction: str = "expense") -> MoneyReport:
    """تحليل مصاريف أو إيرادات من الجدول: مبلغ، توزيع، تركيز، شاذ، وشهور."""
    if frame is None or frame.height == 0:
        return MoneyReport(rows=0, counted=0, columns=(), roles={}, total=0.0, direction=direction)
    columns = [str(name) for name in frame.columns]
    roles = _assign_roles(columns)
    empty = MoneyReport(
        rows=int(frame.height),
        counted=0,
        columns=tuple(columns),
        roles=roles,
        total=0.0,
        direction=direction,
    )
    if not empty.usable:
        return empty
    amounts = frame.get_column(roles["amount"]).to_list()
    labels_column = roles.get("label")
    labels = (
        [str(value or "").strip() for value in frame.get_column(labels_column).to_list()]
        if labels_column
        else ["—"] * frame.height
    )
    dates_column = roles.get("date")
    dates = frame.get_column(dates_column).to_list() if dates_column else [None] * frame.height

    values: list[float] = []
    kept_labels: list[str] = []
    kept_months: list[str] = []
    unreadable = 0
    for index, raw in enumerate(amounts):
        number = parse_amount(raw)
        if number is None:
            if str(raw or "").strip():
                unreadable += 1
            continue
        values.append(number)
        kept_labels.append(labels[index] if index < len(labels) else "")
        month = _month_of(dates[index]) if index < len(dates) else None
        kept_months.append(month or "")
    total = sum(values)
    # النسب على مجموع **الموجب**: المرتجع بيقلّل الصافي، فالقسمة عليه كانت
    # بتخلّي «أول تلاتة» ١٠٠.٩٪. النصيب هنا نصيب من الإنفاق، والصافي يفضل
    # هو الإجمالي اللي بيتقال.
    gross = sum(value for value in values if value > 0) or 0.0
    by_label: dict[str, float] = {}
    count_label: dict[str, int] = {}
    for label, value in zip(kept_labels, values, strict=True):
        key = label or "بلا عنوان"
        by_label[key] = by_label.get(key, 0.0) + value
        count_label[key] = count_label.get(key, 0) + 1
    lines = _shares(by_label, count_label, gross)
    by_month: dict[str, float] = {}
    count_month: dict[str, int] = {}
    for month, value in zip(kept_months, values, strict=True):
        if not month:
            continue
        by_month[month] = by_month.get(month, 0.0) + value
        count_month[month] = count_month.get(month, 0) + 1
    month_gross = sum(value for value in by_month.values() if value > 0) or 0.0
    median = statistics.median(values) if values else 0.0
    return MoneyReport(
        rows=empty.rows,
        counted=len(values),
        columns=empty.columns,
        roles=roles,
        total=total,
        lines=tuple(lines[:TOP_CATEGORIES]),
        largest_rows=tuple(
            MoneyLine(
                label=label or "بلا عنوان",
                amount=value,
                share=round(value / gross * 100, 2) if abs(gross) > TOLERANCE else 0.0,
                rows=1,
            )
            for label, value in sorted(
                zip(kept_labels, values, strict=True), key=lambda pair: -abs(pair[1])
            )[:TOP_ROWS]
        ),
        unusual=_unusual(values, kept_labels),
        # الشهور بترتيب الزمن مش بترتيب المبلغ: السلسلة الزمنية هي اللي بتتفهم.
        months=tuple(
            sorted(_shares(by_month, count_month, month_gross), key=lambda line: line.label)
        ),
        median=median,
        mean=total / len(values) if values else 0.0,
        negatives=sum(1 for value in values if value < -TOLERANCE),
        unreadable=unreadable,
        direction=direction,
    )


def analyse_expenses(frame: pl.DataFrame | None) -> MoneyReport:
    """تحليل المصاريف: نفس التحليل، بكلمة «مصاريف»."""
    return analyse_money(frame, direction="expense")


def analyse_revenue(frame: pl.DataFrame | None) -> MoneyReport:
    """تحليل الإيرادات: نفس التحليل، بكلمة «إيرادات»."""
    return analyse_money(frame, direction="revenue")
