"""الفواتير والإقرارات من الجدول: صافي · ضريبة · إجمالي، والمطابقة، والناقص.

ده شغل المكتب اليومي مع ETA، والسؤال مش «كام فاتورة» بس. الأسئلة اللي بتوقف
الإقرار:

1. **المطابقة صف بصف:** الإجمالي = الصافي + الضريبة؟ الفاتورة اللي إجماليها
   مش كده بتطلع برقمها والفرق بالمبلغ — مش «فيه فواتير غلط».
2. **الإجمالي العام:** مجموع الصافي ومجموع الضريبة ومجموع الإجمالي، ومقارنة
   الإجمالي بمجموع الصافي + الضريبة على مستوى الملف كله.
3. **الناقص:** فاتورة بلا رقم، وفاتورة بلا تاريخ، وسطر مالهوش مبلغ خالص.
4. **نسب الضريبة:** كل نسبة ظهرت في الملف وعدد الفواتير عليها — النسبة الغريبة
   (٠٪ وسط ١٤٪) بتطلع من غير ما حد يدوّر عليها.

الأعمدة بتتقري بأسمائها العربية والإنجليزية (صافي/قيمة · ضريبة/ض.ق.م/VAT ·
إجمالي/Gross/Total · رقم الفاتورة/Invoice · التاريخ/Date). وكل رقم هنا محسوب
من صف في الملف، ومفيش رقم بيتكتب بإيد.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Final

import polars as pl

from omni.analysis.roles import assign_roles
from omni.analysis.trial_balance import parse_amount
from omni.format.numbers import number_text

#: دور كل عمود: الأسماء اللي بتتعرف بيها في تصدير ETA وإكسل.
ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "net": (
        "صافي",
        "الصافي",
        "القيمة",
        "قيمة البيع",
        "المبلغ قبل الضريبة",
        "الصافي قبل الضريبة",
        # صيغ ETA الشائعة في تصدير الفواتير: «قبل الضريبة» لوحدها،
        # و«الإجمالي قبل الضريبة»، و«قيمة الفاتورة قبل الضريبة».
        "قبل الضريبة",
        "الإجمالي قبل الضريبة",
        "الاجمالي قبل الضريبة",
        "قيمة الفاتورة قبل الضريبة",
        "إجمالي قبل الضريبة",
        "صافي الفاتورة",
        "net",
        "net amount",
        "subtotal",
        "amount",
    ),
    "tax": (
        "ضريبة",
        "الضريبة",
        "ض.ق.م",
        "ض ق م",
        "قيمة الضريبة",
        "vat",
        "tax",
        "vat amount",
        "tax amount",
    ),
    "gross": (
        "إجمالي",
        "الإجمالي",
        "إجمالي الفاتورة",
        "اجمالي الفاتورة",
        "الاجمالي",
        "total",
        "gross",
        "gross amount",
        "total amount",
    ),
    "number": (
        "رقم الفاتورة",
        "رقم",
        "الرقم",
        "كود الفاتورة",
        "invoice",
        "invoice number",
        "invoice no",
        "reference",
        "ref",
    ),
    "date": ("التاريخ", "تاريخ", "تاريخ الفاتورة", "date", "invoice date"),
}

#: الفرق المسموح بين الإجمالي والصافي + الضريبة (نص وحدة عملة).
TOLERANCE: Final = 0.01

#: أقرب من كده لنسبة صحيحة يعني النسبة هي دي (١٤٪ مش ١٣٫٩٧٪).
RATE_ROUNDING: Final = 0.05


@dataclass(frozen=True)
class InvoiceBreak:
    """فاتورة إجماليها مش صافيها + ضريبتها."""

    row: int
    reference: str
    net: float
    tax: float
    gross: float

    @property
    def expected(self) -> float:
        """الإجمالي اللي المفروض يكون في الملف."""
        return self.net + self.tax

    @property
    def difference(self) -> float:
        """الفرق بين اللي في الملف واللي المفروض."""
        return self.gross - self.expected

    def sentence(self) -> str:
        """جملة الصف: رقمه، ومرجعه، والفرق بالمبلغ."""
        where = f"صف {self.row}" if not self.reference else f"صف {self.row} ({self.reference})"
        return (
            f"{where}: الإجمالي {number_text(self.gross, 'money')} "
            f"والمفروض {number_text(self.expected, 'money')} "
            f"— فرق {number_text(self.difference, 'money')}."
        )


@dataclass
class InvoiceTableReport:
    """قراءة الفواتير من الجدول: أرقام الملف، والمطابقة، والناقص."""

    rows: int
    counted: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    net_total: float = 0.0
    tax_total: float = 0.0
    gross_total: float = 0.0
    breaks: tuple[InvoiceBreak, ...] = ()
    missing_number: int = 0
    missing_date: int = 0
    without_amount: int = 0
    unreadable: int = 0
    rates: dict[str, int] = field(default_factory=dict)

    @property
    def usable(self) -> bool:
        """فيه صافي وضريبة (أو إجمالي)؟ من غيرهم مفيش إقرار."""
        return "net" in self.roles and ("tax" in self.roles or "gross" in self.roles)

    @property
    def expected_total(self) -> float:
        """مجموع الصافي + مجموع الضريبة."""
        return self.net_total + self.tax_total

    @property
    def balanced(self) -> bool:
        """إجمالي الملف كله = صافيه + ضريبته، ومفيش فاتورة مكسورة."""
        if not self.breaks:
            return abs(self.gross_total - self.expected_total) <= TOLERANCE
        return False

    def matching_sentence(self) -> str:
        """سطر المطابقة: إجمالي الملف مقابل صافي + ضريبة، وعدد المكسور."""
        if not self.usable:
            return "مفيش عمود صافي وضريبة (أو إجمالي)، فمفيش إقرار يتقرا."
        gross = number_text(self.gross_total, "money")
        net = number_text(self.net_total, "money")
        tax = number_text(self.tax_total, "money")
        expected = number_text(self.expected_total, "money")
        head = f"صافي {net} + ضريبة {tax} = {expected}، والإجمالي في الملف {gross}."
        if self.balanced:
            return f"{head} مطابق."
        if self.breaks:
            return f"{head} مكسور في {len(self.breaks)} فاتورة."
        return f"{head} فرق {number_text(self.gross_total - self.expected_total, 'money')}."

    def missing_sentence(self) -> str:
        """سطر الناقص: بلا رقم، بلا تاريخ، وبلا مبلغ."""
        parts = []
        if self.missing_number:
            parts.append(f"{self.missing_number} بلا رقم فاتورة")
        if self.missing_date:
            parts.append(f"{self.missing_date} بلا تاريخ")
        if self.without_amount:
            parts.append(f"{self.without_amount} بلا مبلغ")
        if self.unreadable:
            parts.append(f"{self.unreadable} خلية مش رقم")
        if not parts:
            return "كل فاتورة ليها رقم وتاريخ ومبلغ."
        return "ناقص: " + " · ".join(parts) + "."

    def headline(self) -> str:
        """سطر واحد للحصيلة: العدد، والإجمالي، ونسبة الضريبة الفعلية."""
        total = number_text(self.gross_total, "money")
        share = f"{(self.tax_total / self.net_total * 100):.1f}%" if self.net_total else "—"
        return f"عدد الفواتير {self.counted} · إجمالي {total} · الضريبة {share} من الصافي."

    def details(self) -> tuple[str, ...]:
        """سطور التفاصيل: الفواتير المكسورة، ونسب الضريبة اللي في الملف."""
        lines = [break_.sentence() for break_ in self.breaks]
        if self.rates:
            rates = " · ".join(f"{rate}: {count}" for rate, count in self.rates.items())
            lines.append(f"نسب الضريبة في الملف — {rates}.")
        return tuple(lines)

    def to_dict(self) -> dict[str, Any]:
        """الوصف كامل للأرشفة والتستات."""
        return {
            "usable": self.usable,
            "rows": self.rows,
            "counted": self.counted,
            "roles": dict(self.roles),
            "net_total": round(self.net_total, 2),
            "tax_total": round(self.tax_total, 2),
            "gross_total": round(self.gross_total, 2),
            "balanced": self.balanced,
            "breaks": [break_.sentence() for break_ in self.breaks],
            "missing_number": self.missing_number,
            "missing_date": self.missing_date,
            "without_amount": self.without_amount,
            "unreadable": self.unreadable,
            "rates": dict(self.rates),
        }


def _is_blank(value: Any) -> bool:
    """خلية فاضية: None أو نص أبيض."""
    return value is None or not str(value).strip()


def _rate_key(net: float, tax: float) -> str:
    """نسبة الضريبة على الفاتورة زي ما بتظهر في الإقرار: 14% · 0% · 5%."""
    if not net:
        return "—"
    percent = tax / net * 100
    nearest = round(percent)
    if abs(percent - nearest) < RATE_ROUNDING:
        return f"{nearest}%"
    return f"{percent:.2f}%"


def _count_row(
    report: InvoiceTableReport, row: dict[str, Any], index: int, breaks: list[InvoiceBreak]
) -> bool:
    """صف واحد: يتجمّع، ويتقاس، ويتسجل لو مكسور. بيرجّع True لو دخل الحساب."""
    roles = report.roles
    net = parse_amount(row.get(roles["net"])) if "net" in roles else None
    tax = parse_amount(row.get(roles["tax"])) if "tax" in roles else None
    gross = parse_amount(row.get(roles["gross"])) if "gross" in roles else None
    if net is None and tax is None and gross is None:
        report.without_amount += 1
        return False
    if net is None or (tax is None and gross is None):
        report.unreadable += 1
        return False
    tax = 0.0 if tax is None else tax
    gross = net + tax if gross is None else gross
    report.counted += 1
    report.net_total += net
    report.tax_total += tax
    report.gross_total += gross
    if abs(gross - (net + tax)) > TOLERANCE:
        reference = ""
        if "number" in roles:
            raw = row.get(roles["number"])
            reference = "" if _is_blank(raw) else str(raw).strip()
        breaks.append(InvoiceBreak(row=index, reference=reference, net=net, tax=tax, gross=gross))
    if "number" in roles and _is_blank(row.get(roles["number"])):
        report.missing_number += 1
    if "date" in roles and _is_blank(row.get(roles["date"])):
        report.missing_date += 1
    return True


def analyse_invoice_table(frame: pl.DataFrame | None) -> InvoiceTableReport:
    """اقرا الفواتير من الجدول: صافي · ضريبة · إجمالي، والمطابقة، والناقص."""
    if frame is None or frame.height == 0:
        return InvoiceTableReport(rows=0, counted=0, columns=(), roles={})
    columns = tuple(str(column) for column in frame.columns)
    roles = assign_roles(list(columns), ROLE_NAMES)
    report = InvoiceTableReport(rows=frame.height, counted=0, columns=columns, roles=dict(roles))
    if not report.usable:
        return report
    breaks: list[InvoiceBreak] = []
    rates: dict[str, int] = {}
    for index, row in enumerate(frame.iter_rows(named=True), start=1):
        if _count_row(report, row, index, breaks):
            key = _rate_key(
                parse_amount(row.get(roles["net"])) or 0.0,
                parse_amount(row.get(roles["tax"])) or 0.0,
            )
            rates[key] = rates.get(key, 0) + 1
    report.breaks = tuple(breaks)
    report.rates = dict(sorted(rates.items(), key=lambda item: -item[1]))
    return report
