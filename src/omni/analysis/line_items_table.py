"""البنود من الجدول: أرصدة مدينة ودائنة، والإشارة الغريبة، والأعمار.

«تحليل البنود» في شغل المكتب بيسأل تلات حاجات:

1. **الجانبين:** مجموع المدين ومجموع الدائن وصافي الفرق، وعدد البنود على كل جانب.
2. **الإشارة الغريبة:** بند في جانب مدين ومبلغه سالب (أو العكس) — ده إما مرتجع
   أو قيد عكسي أو خطأ في التصدير، وكلهم لازم يبانوا.
3. **الأعمار:** البند اللي ليه تاريخ بيتوزّع على ٠–٣٠ · ٣١–٦٠ · ٦١–٩٠ ·
   أكثر من ٩٠ يوم من النهاردة، عشان «القديم كام» يبقى رقم مش إحساس.

النهاردة بتتاخد من برّه (`today`) عشان الحساب يبقى قابل للتست. وكل رقم محسوب
من صف في الملف.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Final

import polars as pl

from omni.analysis.contract_table import _as_date
from omni.analysis.roles import assign_roles
from omni.analysis.trial_balance import parse_amount
from omni.format.numbers import number_text

#: حدود الأعمار بالأيام، وآخر خانة مفتوحة.
AGING_BUCKETS: Final[tuple[tuple[str, int, int | None], ...]] = (
    ("0-30", 0, 30),
    ("31-60", 31, 60),
    ("61-90", 61, 90),
    ("أكثر من 90", 91, None),
)

ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "item": ("البند", "اسم البند", "البيان", "الوصف", "item", "description", "account"),
    "debit": ("مدين", "مدينة", "debit", "dr"),
    "credit": ("دائن", "دائنة", "credit", "cr"),
    "amount": ("المبلغ", "القيمة", "amount", "value"),
    "date": ("التاريخ", "تاريخ", "تاريخ البند", "date", "due date", "invoice date"),
}


@dataclass
class LineItemsTableReport:
    """قراءة البنود من الجدول: الجانبين، والإشارة، والأعمار."""

    rows: int
    counted: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    today: date | None = None
    debit_total: float = 0.0
    credit_total: float = 0.0
    debit_rows: int = 0
    credit_rows: int = 0
    zero_rows: int = 0
    abnormal: tuple[str, ...] = ()
    aging: dict[str, float] = field(default_factory=dict)
    without_date: int = 0
    unreadable: int = 0

    @property
    def usable(self) -> bool:
        """فيه مدين ودائن، أو مبلغ واحد؟ من غيرهم مفيش بند."""
        return {"debit", "credit"} <= set(self.roles) or "amount" in self.roles

    @property
    def net(self) -> float:
        """صافي البنود: المدين ناقص الدائن."""
        return self.debit_total - self.credit_total

    def headline(self) -> str:
        """سطر الحصيلة: عدد البنود، والجانبين، والصافي."""
        if not self.usable:
            return "مفيش عمود مدين ودائن ولا مبلغ، فمفيش بنود تتقرا."
        return (
            f"عدد البنود {self.counted} · مدين {number_text(self.debit_total, 'money')} · "
            f"دائن {number_text(self.credit_total, 'money')} · "
            f"الصافي {number_text(self.net, 'money')}."
        )

    def sign_sentence(self) -> str:
        """سطر الإشارة: بند في جانب ومبلغه بالعكس، أو مفيش."""
        if not self.abnormal:
            return "مفيش بند إشارته بالعكس."
        return f"{len(self.abnormal)} بند إشارته بالعكس: " + " · ".join(self.abnormal[:3]) + "."

    def aging_sentence(self) -> str:
        """سطر الأعمار: توزيع المبالغ على الخانات."""
        if not self.aging:
            return "مفيش عمود تاريخ، فمفيش أعمار."
        parts = [
            f"{bucket} يوم: {number_text(value, 'money')}" for bucket, value in self.aging.items()
        ]
        return "الأعمار — " + " · ".join(parts) + "."

    def details(self) -> tuple[str, ...]:
        """سطور التفاصيل: البنود اللي إشارتها بالعكس، واللي بلا تاريخ."""
        # البنود المقلوبة اتقالت في `sign_sentence`، فمش بتتكرر هنا.
        lines = []
        if self.without_date:
            lines.append(f"{self.without_date} بند بلا تاريخ (مش داخل الأعمار).")
        return tuple(lines)

    def to_dict(self) -> dict[str, Any]:
        """الوصف كامل للأرشفة والتستات."""
        return {
            "usable": self.usable,
            "rows": self.rows,
            "counted": self.counted,
            "roles": dict(self.roles),
            "debit_total": round(self.debit_total, 2),
            "credit_total": round(self.credit_total, 2),
            "net": round(self.net, 2),
            "debit_rows": self.debit_rows,
            "credit_rows": self.credit_rows,
            "abnormal": list(self.abnormal),
            "aging": {bucket: round(value, 2) for bucket, value in self.aging.items()},
            "without_date": self.without_date,
        }


def _bucket_for(age_days: int) -> str | None:
    """خانة العمر: ٠–٣٠ · ٣١–٦٠ · ٦١–٩٠ · أكثر من ٩٠."""
    for label, low, high in AGING_BUCKETS:
        if age_days >= low and (high is None or age_days <= high):
            return label
    return None


def analyse_line_items_table(
    frame: pl.DataFrame | None, *, today: date | None = None
) -> LineItemsTableReport:
    """اقرا البنود من الجدول: الجانبين، والإشارة، والأعمار."""
    if frame is None or frame.height == 0:
        return LineItemsTableReport(rows=0, counted=0, columns=(), roles={})
    columns = tuple(str(column) for column in frame.columns)
    roles = assign_roles(list(columns), ROLE_NAMES)
    report = LineItemsTableReport(
        rows=frame.height,
        counted=0,
        columns=columns,
        roles=dict(roles),
        today=today or datetime.now(UTC).date(),
    )
    if not report.usable:
        return report
    aging: dict[str, float] = {label: 0.0 for label, _low, _high in AGING_BUCKETS}
    abnormal: list[str] = []
    for index, row in enumerate(frame.iter_rows(named=True), start=1):
        _read_line_row(report, row, index, aging, abnormal)
    report.aging = {label: value for label, value in aging.items() if value}
    report.abnormal = tuple(abnormal)
    return report


def _read_line_row(
    report: LineItemsTableReport,
    row: dict[str, Any],
    index: int,
    aging: dict[str, float],
    abnormal: list[str],
) -> None:
    """بند واحد: جانبه، وإشارته، وعمره."""
    roles = report.roles
    debit = parse_amount(row.get(roles["debit"])) if "debit" in roles else None
    credit = parse_amount(row.get(roles["credit"])) if "credit" in roles else None
    if debit is None and credit is None:
        amount = parse_amount(row.get(roles["amount"])) if "amount" in roles else None
        if amount is None:
            report.unreadable += 1
            return
        if amount >= 0:
            debit = amount
        else:
            credit = -amount
    debit = debit or 0.0
    credit = credit or 0.0
    report.counted += 1
    report.debit_total += debit
    report.credit_total += credit
    if debit and not credit:
        report.debit_rows += 1
        if debit < 0:
            abnormal.append(f"صف {index} (مدين سالب {number_text(debit, 'money')})")
    elif credit and not debit:
        report.credit_rows += 1
        if credit < 0:
            abnormal.append(f"صف {index} (دائن سالب {number_text(credit, 'money')})")
    else:
        report.zero_rows += 1
    if "date" not in roles or report.today is None:
        return
    when = _as_date(row.get(roles["date"]))
    if when is None:
        report.without_date += 1
        return
    bucket = _bucket_for((report.today - when).days)
    if bucket is not None:
        aging[bucket] += abs(debit) + abs(credit)
