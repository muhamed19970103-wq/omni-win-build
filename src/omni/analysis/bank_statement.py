"""كشف البنك: الحركة، والرصيد الجاري بيمشي صح صف بصف.

المراجع مش بيسأل «كام حركة» بس؛ بيسأل: **الرصيد الجاري في الكشف بيتّسلسل
صح؟** لأن كشف فيه رصيد مكسور معناه إما صف ناقص من التصدير، أو رقم اتعدّل، أو
عمود الرصيد مش هو اللي فاكره. عشان كده التحقق هنا **صف بصف**، وكل كسر بيطلع
برقم الصف والفرق بالمبلغ.

الأعمدة اللي بتتقري: التاريخ · البيان · مدين · دائن · الرصيد الجاري، أو
التاريخ · البيان · المبلغ (بإشارته) · الرصيد. الشكلين بيتحولوا لحركة واحدة
موجبة أو سالبة، والباقي واحد.

قاعدة الحساب: `الرصيد الحالي = الرصيد السابق + مدين − دائن`، والمدين هنا
**اللي دخل** (في كشف البنك مدين الحساب = إيداع). الفرق المسموح نص وحدة عملة.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Final

import polars as pl

from omni.analysis.trial_balance import _fold, parse_amount
from omni.format.numbers import number_text

#: أسماء الأعمدة المحتملة لكل دور.
ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "date": ("التاريخ", "تاريخ", "تاريخ الحركة", "date", "value date", "posting date"),
    "description": (
        "البيان",
        "بيان",
        "الوصف",
        "وصف",
        "التفاصيل",
        "description",
        "details",
        "narration",
        "reference",
    ),
    "debit": ("مدين", "إيداع", "ايداع", "وارد", "debit", "deposit", "in"),
    "credit": ("دائن", "سحب", "مسحوب", "صادر", "credit", "withdrawal", "out"),
    "amount": ("المبلغ", "مبلغ", "القيمة", "قيمة", "amount", "value"),
    "balance": (
        "الرصيد",
        "رصيد",
        "الرصيد الجاري",
        "رصيد جاري",
        "الرصيد بعد الحركة",
        "balance",
        "running balance",
    ),
}

#: الفرق المسموح بين الرصيد المحسوب والمكتوب — نص وحدة عملة.
TOLERANCE: Final = 0.01

#: أقصى عدد كسور بيتقال في السطر الرئيسي.
BREAKS_SHOWN: Final = 3


@dataclass(frozen=True)
class StatementRow:
    """حركة واحدة كما هي في الملف."""

    number: int
    when: str
    description: str
    debit: float
    credit: float
    balance: float | None

    @property
    def movement(self) -> float:
        """أثر الحركة على الرصيد: الموجب زوّد والسالب نقّص."""
        return self.debit - self.credit


@dataclass(frozen=True)
class WalkBreak:
    """كسر في تتابع الرصيد: الصف، والمتوقع، والمكتوب، والفرق."""

    number: int
    expected: float
    stated: float
    difference: float

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتصدّر."""
        return {
            "الصف": self.number,
            "المتوقع": round(self.expected, 2),
            "المكتوب": round(self.stated, 2),
            "الفرق": round(self.difference, 2),
        }


@dataclass(frozen=True)
class BankStatementReport:
    """كشف البنك: الحركة، والرصيد الافتتاحي والختامي، وتتابع الرصيد."""

    rows: int
    counted: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    #: رقم الحساب لو الملف بيقوله. فاضي = مفيش رقم، والشاشة مابتعررضش خانة
    #: ولا «—»: رقم الحساب اللي بيتقري غلط أسوأ من إنه ما يظهرش — ده رقم بيحدد
    #: كشف مين ده (قرار ٢٨ ديسمبر ٢٠٢٦).
    account: str | None = None
    opening: float = 0.0
    closing: float = 0.0
    total_in: float = 0.0
    total_out: float = 0.0
    breaks: tuple[WalkBreak, ...] = ()
    checked: bool = False
    unreadable: int = 0
    lines: tuple[StatementRow, ...] = field(default_factory=tuple)

    @property
    def usable(self) -> bool:
        """فيه عمود مبلغ (أو مدين ودائن)؟ من غيرهم مفيش حركة."""
        return ("amount" in self.roles) or {"debit", "credit"} <= set(self.roles)

    @property
    def net(self) -> float:
        """صافي الحركة: الداخل ناقص الخارج."""
        return self.total_in - self.total_out

    def movements_sentence(self) -> str:
        """سطر الحركة: العدد، والداخل، والخارج، والرصيد من كام لكام.

        «من 0.00 إلى 0.00» مش رقم: لما الملف مفيهوش عمود رصيد، الحقيقة إن الرصيد
        مش في الملف — والسطر بيقول كده بدل ما يخترع صفر. الرقم المخترع على شاشة
        محاسب أسوأ من غياب الرقم (DF-305، ٢٩ ديسمبر ٢٠٢٦).
        """
        if not self.usable:
            return "مفيش عمود مبلغ ولا مدين ودائن، فمفيش حركة تتقرا."
        inside = number_text(self.total_in, "money")
        outside = number_text(self.total_out, "money")
        head = f"{self.counted} حركة · داخل {inside} · خارج {outside}"
        if not self.checked:
            return f"{head} · مفيش عمود رصيد في الملف، فمفيش «من كام لكام»."
        opening = number_text(self.opening, "money")
        closing = number_text(self.closing, "money")
        return f"{head} · من {opening} إلى {closing}."

    def headline(self) -> str:
        """جملة واحدة: الحركة، والرصيد، وتتابع الرصيد."""
        return self.movements_sentence() + self.walk_sentence()

    def walk_sentence(self) -> str:
        """سطر تتابع الرصيد: متتابع، ولا مكسور برقم الصف والفرق."""
        if not self.checked:
            return " مفيش عمود رصيد جاري، فالتتابع مش متحقق."
        if not self.breaks:
            return " الرصيد الجاري متتابع صف بصف."
        shown = [
            f"صف {item.number}: المتوقع {number_text(item.expected, 'money')} "
            f"والمكتوب {number_text(item.stated, 'money')} "
            f"(الفرق {number_text(item.difference, 'money')})"
            for item in self.breaks[:BREAKS_SHOWN]
        ]
        more = len(self.breaks) - len(shown)
        text = f" الرصيد مكسور في {len(self.breaks)} صف: " + " · ".join(shown)
        return f"{text} · +{more}" if more > 0 else text

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتسجّل."""
        return {
            "rows": self.rows,
            "counted": self.counted,
            "columns": list(self.columns),
            "roles": dict(self.roles),
            "usable": self.usable,
            "opening": round(self.opening, 2),
            "closing": round(self.closing, 2),
            "total_in": round(self.total_in, 2),
            "total_out": round(self.total_out, 2),
            "checked": self.checked,
            "unreadable": self.unreadable,
            "breaks": [item.to_dict() for item in self.breaks],
        }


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


def _cell(frame: pl.DataFrame, column: str | None, row: int) -> Any:
    """قيمة خلية، أو ``None`` لو العمود مش موجود."""
    if column is None:
        return None
    return frame.get_column(column).to_list()[row]


def _text(value: Any) -> str:
    """نص الخلية كما هو، من غير تنسيق تاريخ (التاريخ بيتعرض زي ما الملف كتبه)."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value).strip()


def _lines(frame: pl.DataFrame, roles: dict[str, str]) -> tuple[list[StatementRow], int]:
    """كل حركة بأرقامها، وعدد الخلايا اللي فيها نص مش رقم."""
    debit_column = roles.get("debit")
    credit_column = roles.get("credit")
    amount_column = roles.get("amount")
    balance_column = roles.get("balance")
    date_column = roles.get("date")
    description_column = roles.get("description")
    lines: list[StatementRow] = []
    unreadable = 0
    for index in range(frame.height):
        numbers: dict[str, float] = {}
        for role, column in (
            ("debit", debit_column),
            ("credit", credit_column),
            ("amount", amount_column),
            ("balance", balance_column),
        ):
            raw = _cell(frame, column, index)
            number = parse_amount(raw)
            if number is None and str(raw or "").strip():
                unreadable += 1
            numbers[role] = 0.0 if number is None else number
        if amount_column is not None and debit_column is None:
            # عمود مبلغ واحد: الموجب داخل والسالب خارج.
            debit = numbers["amount"] if numbers["amount"] > 0 else 0.0
            credit = -numbers["amount"] if numbers["amount"] < 0 else 0.0
        else:
            debit = numbers["debit"]
            credit = numbers["credit"]
        lines.append(
            StatementRow(
                number=index + 1,
                when=_text(_cell(frame, date_column, index)),
                description=_text(_cell(frame, description_column, index)),
                debit=debit,
                credit=credit,
                balance=numbers["balance"] if balance_column is not None else None,
            )
        )
    return lines, unreadable


def _walk(lines: list[StatementRow]) -> tuple[float, float, list[WalkBreak]]:
    """امشِ على الرصيد صف بصف، وارجع الافتتاحي والختامي والكسور."""
    with_balance = [line for line in lines if line.balance is not None]
    if not with_balance:
        return 0.0, 0.0, []
    first_balance = float(with_balance[0].balance or 0.0)
    opening = first_balance - with_balance[0].movement
    breaks: list[WalkBreak] = []
    previous = opening
    for line in with_balance:
        expected = previous + line.movement
        stated = float(line.balance or 0.0)
        if abs(expected - stated) > TOLERANCE:
            breaks.append(
                WalkBreak(
                    number=line.number,
                    expected=expected,
                    stated=stated,
                    difference=stated - expected,
                )
            )
        # الأساس للصف اللي بعده هو **المتوقع** مش المكتوب: خلية رصيد غلط في
        # صف واحد بتطلّع كسر واحد عند الصف الغلط، بدل كسرين — واحد في الصف
        # الغلط وواحد في اللي بعده كأنه هو الغلط.
        previous = expected
    return opening, float(with_balance[-1].balance or 0.0), breaks


def analyse_bank_statement(frame: pl.DataFrame | None) -> BankStatementReport:
    """كشف البنك من الجدول: الحركة، والرصيد، وتتابع الرصيد صف بصف."""
    if frame is None or frame.height == 0:
        return BankStatementReport(rows=0, counted=0, columns=(), roles={})
    columns = [str(name) for name in frame.columns]
    roles = _assign_roles(columns)
    empty = BankStatementReport(
        rows=int(frame.height), counted=0, columns=tuple(columns), roles=roles
    )
    if not empty.usable:
        return empty
    lines, unreadable = _lines(frame, roles)
    opening, closing, breaks = _walk(lines)
    return BankStatementReport(
        rows=empty.rows,
        counted=len(lines),
        columns=empty.columns,
        roles=roles,
        opening=opening,
        closing=closing,
        total_in=sum(line.debit for line in lines),
        total_out=sum(line.credit for line in lines),
        breaks=tuple(breaks),
        checked="balance" in roles,
        unreadable=unreadable,
        lines=tuple(lines),
    )
