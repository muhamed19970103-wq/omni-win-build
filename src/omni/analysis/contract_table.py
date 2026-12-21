"""العقود من الجدول: الأطراف، والتواريخ، والمبالغ، واللي خلص أو هيخلص.

سؤال المراجع في العقود مش «كام عقد». الأسئلة اللي بتتسأل فعلًا:

1. **التواريخ:** تاريخ البداية والنهاية، وكام عقد **خلص** (نهايته قبل النهاردة)،
   وكام **هيخلص** خلال ٣٠ يوم — دي اللي بتتجدّد لوحدها لو محدش اتصرّف.
2. **الأطراف:** الطرف الأول والتاني، وكام عقد ناقصه طرف.
3. **المبالغ:** مجموع قيم العقود، وأكبر عقد، وكام عقد بلا مبلغ.

النهاردة بيتاخد من برّه (`today`) عشان الحساب يبقى قابل للتست، ومفيش تاريخ
مكتوب في الكود. وكل رقم محسوب من صف في الملف.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, Final

import polars as pl

from omni.analysis.roles import assign_roles
from omni.analysis.trial_balance import parse_amount
from omni.format.numbers import number_text

#: الأيام اللي العقد فيها يعتبر «هيخلص قريب».
SOON_DAYS: Final = 30

ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "number": ("رقم العقد", "رقم", "كود العقد", "contract", "contract number", "reference"),
    "first": ("الطرف الأول", "الطرف الاول", "first party", "party a"),
    "second": ("الطرف التاني", "الطرف الثاني", "second party", "party b", "العميل", "المورد"),
    "start": ("تاريخ البداية", "تاريخ البداية ", "بداية العقد", "start", "start date", "from"),
    "end": ("تاريخ النهاية", "تاريخ الانتهاء", "نهاية العقد", "end", "end date", "to", "expiry"),
    "amount": ("قيمة العقد", "المبلغ", "القيمة", "amount", "value", "total"),
}


@dataclass
class ContractTableReport:
    """قراءة العقود من الجدول: العدد، والقيمة، واللي خلص، والناقص."""

    rows: int
    counted: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    today: date | None = None
    total_value: float = 0.0
    biggest: tuple[str, float] | None = None
    expired: tuple[str, ...] = ()
    expiring: tuple[str, ...] = ()
    missing_start: int = 0
    missing_end: int = 0
    missing_party: int = 0
    without_amount: int = 0
    unreadable_dates: int = 0
    parties: dict[str, int] = field(default_factory=dict)

    @property
    def usable(self) -> bool:
        """فيه تاريخ (بداية أو نهاية) أو مبلغ؟ من غيرهم مفيش عقد يتقرا."""
        return bool({"start", "end"} & set(self.roles)) or "amount" in self.roles

    def headline(self) -> str:
        """سطر الحصيلة: العدد، والقيمة، واللي خلص، واللي هيخلص."""
        value = number_text(self.total_value, "money")
        return (
            f"عدد العقود {self.counted} · القيمة {value} · "
            f"خلص {len(self.expired)} · هيخلص خلال {SOON_DAYS} يوم {len(self.expiring)}."
        )

    def dates_sentence(self) -> str:
        """سطر التواريخ: خلص ولا لسه، وأول اللي خلص."""
        if not self.usable:
            return "مفيش تاريخ بداية أو نهاية ولا مبلغ، فمفيش عقد يتقرا."
        if not self.expired and not self.expiring:
            return "مفيش عقد خلص ولا عقد هيخلص خلال الشهر الجاي."
        parts = []
        if self.expired:
            parts.append("خلص: " + " · ".join(self.expired[:3]))
        if self.expiring:
            parts.append("هيخلص قريب: " + " · ".join(self.expiring[:3]))
        return "؛ ".join(parts) + "."

    def missing_sentence(self) -> str:
        """سطر الناقص: تواريخ وأطراف ومبالغ."""
        parts = []
        if self.missing_start:
            parts.append(f"{self.missing_start} بلا تاريخ بداية")
        if self.missing_end:
            parts.append(f"{self.missing_end} بلا تاريخ نهاية")
        if self.missing_party:
            parts.append(f"{self.missing_party} بلا طرف")
        if self.without_amount:
            parts.append(f"{self.without_amount} بلا مبلغ")
        if self.unreadable_dates:
            parts.append(f"{self.unreadable_dates} تاريخ مش مقروء")
        if not parts:
            return "كل عقد ليه تاريخه وطرفه ومبلغه."
        return "ناقص: " + " · ".join(parts) + "."

    def details(self) -> tuple[str, ...]:
        """سطور التفاصيل: العقود اللي خلصت، واللي هيخلص، وأكبر عقد."""
        # اللي خلص واللي هيخلص اتقالوا في `dates_sentence`، فمش بيتكرروا هنا.
        lines = []
        if self.biggest is not None:
            lines.append(f"أكبر عقد {self.biggest[0]}: {number_text(self.biggest[1], 'money')}.")
        return tuple(lines)

    def to_dict(self) -> dict[str, Any]:
        """الوصف كامل للأرشفة والتستات."""
        return {
            "usable": self.usable,
            "rows": self.rows,
            "counted": self.counted,
            "roles": dict(self.roles),
            "total_value": round(self.total_value, 2),
            "expired": list(self.expired),
            "expiring": list(self.expiring),
            "missing_start": self.missing_start,
            "missing_end": self.missing_end,
            "missing_party": self.missing_party,
            "without_amount": self.without_amount,
            "parties": dict(self.parties),
        }


def _as_date(value: Any) -> date | None:
    """تاريخ من خلية: تاريخ، أو نص بصيغة يوم/شهر/سنة."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value).strip()
    if not text:
        return None
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            # التاريخ يوم/شهر/سنة بس: مفيش ساعة ولا منطقة، فالقراءة naive مقصودة.
            return datetime.strptime(text[:10], pattern).date()  # noqa: DTZ007
        except ValueError:
            continue
    return None


def analyse_contract_table(
    frame: pl.DataFrame | None, *, today: date | None = None
) -> ContractTableReport:
    """اقرا العقود من الجدول: التواريخ، والأطراف، والمبالغ."""
    if frame is None or frame.height == 0:
        return ContractTableReport(rows=0, counted=0, columns=(), roles={})
    columns = tuple(str(column) for column in frame.columns)
    roles = assign_roles(list(columns), ROLE_NAMES)
    report = ContractTableReport(
        rows=frame.height,
        counted=0,
        columns=columns,
        roles=dict(roles),
        today=today or datetime.now(UTC).date(),
    )
    if not report.usable:
        return report
    for index, row in enumerate(frame.iter_rows(named=True), start=1):
        _read_contract_row(report, row, index)
    return report


def _read_contract_row(report: ContractTableReport, row: dict[str, Any], index: int) -> None:
    """عقد واحد: مبلغه، وتوابعه، وطرفه، وهل خلص ولا هيخلص."""
    roles = report.roles
    label = _label(row, roles, index)
    report.counted += 1
    _read_amount(report, row, label)
    end = _read_dates(report, row)
    party_columns = [roles[key] for key in ("first", "second") if key in roles]
    if party_columns and all(_blank(row.get(column)) for column in party_columns):
        report.missing_party += 1
    if end is not None and report.today is not None:
        if end < report.today:
            report.expired = (*report.expired, label)
        elif (end - report.today).days <= SOON_DAYS:
            report.expiring = (*report.expiring, label)
    if "second" in roles:
        party = row.get(roles["second"])
        if not _blank(party):
            name = str(party).strip()
            report.parties[name] = report.parties.get(name, 0) + 1


def _read_amount(report: ContractTableReport, row: dict[str, Any], label: str) -> None:
    """قيمة العقد: بتتجمع، وبلا مبلغ بيتعدّ."""
    if "amount" not in report.roles:
        return
    amount = parse_amount(row.get(report.roles["amount"]))
    if amount is None:
        report.without_amount += 1
        return
    report.total_value += amount
    if report.biggest is None or amount > report.biggest[1]:
        report.biggest = (label, amount)


def _read_dates(report: ContractTableReport, row: dict[str, Any]) -> date | None:
    """تواريخ العقد: البداية والنهاية، والناقص والمش مقروء بيتعدّوا."""
    roles = report.roles
    start = _as_date(row.get(roles["start"])) if "start" in roles else None
    end = _as_date(row.get(roles["end"])) if "end" in roles else None
    if "start" in roles and start is None:
        report.missing_start += 1
    if "end" in roles and end is None:
        if _blank(row.get(roles["end"])):
            report.missing_end += 1
        else:
            report.unreadable_dates += 1
    return end


def _blank(value: Any) -> bool:
    """خلية فاضية."""
    return value is None or not str(value).strip()


def _label(row: dict[str, Any], roles: dict[str, str], index: int) -> str:
    """اسم العقد في السطور: رقمه لو موجود، وإلا رقم الصف."""
    if "number" in roles and not _blank(row.get(roles["number"])):
        return str(row[roles["number"]]).strip()
    return f"صف {index}"
