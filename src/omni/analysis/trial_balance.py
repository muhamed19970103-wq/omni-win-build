"""أدوات ميزان المراجعة: مطابقة الأرصدة · مدين/دائن · البنود غير العادية · مقارنة بفترة.

ميزان المراجعة هو العمود الفقري لشغل المراجع، وأدواته أربعة بأسئلة مختلفة:

1. **مطابقة الأرصدة:** مجموع المدين يساوي مجموع الدائن؟ وكل حساب رصيده = مدين −
   دائن؟ الفرق بيتقال بالرقم، مش «فيه فرق».
2. **مدين/دائن:** إجمالي كل جانب، وعدد الحسابات، والحسابات اللي إشارتها غريبة
   (رصيد سالب في حساب أصله مدين، أو العكس).
3. **البنود غير العادية:** حساب رصيده صفر وليه حركة، أو رصيده بعيد جدًا عن باقي
   الحسابات (حدود IQR)، أو حساب بلا اسم.
4. **مقارنة بفترة:** رصيد أول المدة مقابل آخر المدة لما العمودين موجودين، مع
   أكبر الحركات وأكبرها نسبة.

كل الأرقام هنا محسوبة من الجدول نفسه، والوحدات زي ما هي (مش بنحوّل عملة).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Final

import polars as pl

#: أسماء الأعمدة المحتملة لكل دور. الأول المطابق بيكسب.
ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "account": ("اسم الحساب", "الحساب", "كود الحساب", "رقم الحساب", "account", "account name"),
    "debit": ("مدين", "debit", "dr"),
    "credit": ("دائن", "credit", "cr"),
    "balance": ("الرصيد", "رصيد", "balance", "closing balance", "رصيد آخر المدة"),
    "opening": ("رصيد أول المدة", "رصيد افتتاحي", "opening balance", "opening"),
}

#: حد الشاذ: مضاعف المدى الربيعي.
IQR_FACTOR: Final = 1.5

#: أقل عدد حسابات عشان حدود IQR تتحسب أصلًا.
MIN_ACCOUNTS_FOR_FENCE: Final = 5

#: الفرق اللي بيتقال إنه «مطابق» — نص وحدة عملة.
MATCH_TOLERANCE: Final = 0.01


#: نوع الحساب من اسمه: أصل · التزام · مصروف · إيراد · حق ملكية.
#: الترتيب مهم: «أصول ثابتة» قبل «أصول»، و«إيرادات» قبل «إيراد».
ACCOUNT_TYPES: Final[dict[str, tuple[str, ...]]] = {
    "asset": (
        "أصول",
        "أصل",
        "أصول ثابتة",
        "أصول متداولة",
        "نقدية",
        "بنك",
        "صندوق",
        "مدينون",
        "مخزون",
        "asset",
        "cash",
        "bank",
        "receivable",
        "inventory",
    ),
    "liability": (
        "التزامات",
        "التزام",
        "خصوم",
        "دائنون",
        "موردون",
        "قروض",
        "liability",
        "payable",
        "loan",
        "creditor",
    ),
    "equity": (
        "حقوق الملكية",
        "رأس المال",
        "راس المال",
        "أرباح محتجزة",
        "equity",
        "capital",
        "retained",
    ),
    "revenue": ("إيرادات", "إيراد", "ايراد", "مبيعات", "revenue", "sales", "income"),
    "expense": (
        "مصروفات",
        "مصروف",
        "تكلفة",
        "تكاليف",
        "رواتب",
        "إيجار",
        "expense",
        "cost",
        "salary",
        "rent",
    ),
}

#: اسم النوع بالعربي في الملاحظات اللي بيقراها المستخدم.
TYPE_LABELS: Final[dict[str, str]] = {
    "asset": "أصل",
    "liability": "التزام",
    "equity": "حقوق ملكية",
    "revenue": "إيراد",
    "expense": "مصروف",
    "unknown": "حساب",
}

#: الجانب الطبيعي لكل نوع حساب: الأصل والمصروف مدين، والباقي دائن.
NATURAL_SIDE: Final[dict[str, str]] = {
    "asset": "debit",
    "expense": "debit",
    "liability": "credit",
    "equity": "credit",
    "revenue": "credit",
}


@dataclass(frozen=True)
class AccountLine:
    """سطر حساب واحد: أرقامه من الملف، والحكم عليه مكتوب بسببه."""

    name: str
    debit: float
    credit: float
    balance: float
    side: str
    account_type: str
    reasons: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتصدّر بالحروف."""
        return {
            "الحساب": self.name,
            "مدين": round(self.debit, 2),
            "دائن": round(self.credit, 2),
            "الرصيد": round(self.balance, 2),
            "الجانب": "مدين" if self.side == "debit" else "دائن",
            "النوع": self.account_type,
            "ملاحظات": " · ".join(self.reasons),
        }


@dataclass(frozen=True)
class BalanceCheck:
    """نتيجة مطابقة الأرصدة."""

    debit_total: float
    credit_total: float
    difference: float
    balanced: bool
    rows_off: int

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتعرض في التقرير."""
        return {
            "debit_total": round(self.debit_total, 2),
            "credit_total": round(self.credit_total, 2),
            "difference": round(self.difference, 2),
            "balanced": self.balanced,
            "rows_off": self.rows_off,
        }


@dataclass(frozen=True)
class SideTotals:
    """إجمالي المدين والدائن، وعدد الحسابات على كل جانب."""

    debit_accounts: int
    credit_accounts: int
    zero_accounts: int
    abnormal: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتعرض في التقرير."""
        return {
            "debit_accounts": self.debit_accounts,
            "credit_accounts": self.credit_accounts,
            "zero_accounts": self.zero_accounts,
            "abnormal": list(self.abnormal),
        }


@dataclass(frozen=True)
class TrialBalanceReport:
    """تقرير ميزان المراجعة كامل: الأربعة أدوات في كائن واحد."""

    rows: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    balance: BalanceCheck | None
    sides: SideTotals | None
    unusual: tuple[str, ...] = ()
    period: dict[str, Any] = field(default_factory=dict)
    lines: tuple[AccountLine, ...] = ()

    @property
    def usable(self) -> bool:
        """الجدول فيه حساب ومدين ودائن؟ من غيرهم مفيش ميزان مراجعة."""
        return {"account", "debit", "credit"} <= set(self.roles)

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتسجّل في التقرير."""
        return {
            "rows": self.rows,
            "columns": list(self.columns),
            "roles": dict(self.roles),
            "usable": self.usable,
            "balance": self.balance.to_dict() if self.balance else None,
            "sides": self.sides.to_dict() if self.sides else None,
            "unusual": list(self.unusual),
            "period": dict(self.period),
            "lines": [line.to_dict() for line in self.lines],
        }

    def headline(self) -> str:
        """جملة واحدة تلخّص المطابقة — اللي القارئ بيقراه أولًا."""
        if self.balance is None:
            return "مفيش أعمدة مدين ودائن، فمفيش مطابقة تتقال."
        if self.balance.balanced:
            return (
                f"الميزان مطابق: مدين {self.balance.debit_total:,.2f} "
                f"= دائن {self.balance.credit_total:,.2f}."
            )
        return (
            f"الميزان مش مطابق: الفرق {self.balance.difference:,.2f} "
            f"(مدين {self.balance.debit_total:,.2f} · دائن {self.balance.credit_total:,.2f})."
        )


def _find_role(columns: list[str], role: str) -> str | None:
    """اسم العمود اللي بيقوم بالدور ده، أو None."""
    names = ROLE_NAMES[role]
    folded = {column.strip().lower(): column for column in columns}
    for name in names:
        match = folded.get(name.lower())
        if match is not None:
            return match
    # مطابقة جزئية أخيرة: «مدين (ج.م)» لازم تلاقي «مدين».
    for name in names:
        for column in columns:
            if name.lower() in column.strip().lower():
                return column
    return None


def _numeric(frame: pl.DataFrame, column: str | None) -> list[float]:
    """قيم العمود كأرقام، واللي مش رقم بيتساب بره الحساب."""
    if column is None:
        return []
    values: list[float] = []
    for value in frame.get_column(column).to_list():
        if value is None:
            continue
        try:
            values.append(float(value))
        except (TypeError, ValueError):
            continue
    return values


def _balance_check(
    frame: pl.DataFrame, debit: str, credit: str, balance: str | None
) -> BalanceCheck:
    """مجموع المدين والدائن، وعدد الصفوف اللي رصيدها مش مدين − دائن."""
    debits = _numeric(frame, debit)
    credits = _numeric(frame, credit)
    debit_total = sum(debits)
    credit_total = sum(credits)
    difference = debit_total - credit_total
    off = 0
    if balance is not None and len(debits) == len(credits) == len(_numeric(frame, balance)):
        balances = _numeric(frame, balance)
        off = sum(
            1
            for one, other, stated in zip(debits, credits, balances, strict=True)
            if abs((one - other) - stated) > MATCH_TOLERANCE
        )
    return BalanceCheck(
        debit_total=debit_total,
        credit_total=credit_total,
        difference=difference,
        balanced=abs(difference) <= MATCH_TOLERANCE and off == 0,
        rows_off=off,
    )


def _sides(frame: pl.DataFrame, debit: str, credit: str, account: str) -> SideTotals:
    """عدد الحسابات على كل جانب، والحسابات اللي إشارتها غريبة."""
    abnormal: list[str] = []
    debit_accounts = 0
    credit_accounts = 0
    zero_accounts = 0
    debits = _numeric(frame, debit)
    credits = _numeric(frame, credit)
    names = [str(value) for value in frame.get_column(account).to_list()]
    for index, name in enumerate(names):
        one = debits[index] if index < len(debits) else 0.0
        other = credits[index] if index < len(credits) else 0.0
        if abs(one) <= MATCH_TOLERANCE and abs(other) <= MATCH_TOLERANCE:
            zero_accounts += 1
            continue
        if one > 0:
            debit_accounts += 1
        if other > 0:
            credit_accounts += 1
        # حساب على الجانبين في نفس الصف: إشارة محتاجة مراجعة.
        if one > 0 and other > 0:
            abnormal.append(name)
    return SideTotals(
        debit_accounts=debit_accounts,
        credit_accounts=credit_accounts,
        zero_accounts=zero_accounts,
        abnormal=tuple(abnormal),
    )


def _account_type(name: str) -> str:
    """نوع الحساب من اسمه، أو «unknown» لما الاسم مايقولش."""
    folded = str(name).strip().lower()
    best = "unknown"
    best_length = 0
    for kind, words in ACCOUNT_TYPES.items():
        for word in words:
            if word in folded and len(word) > best_length:
                best = kind
                best_length = len(word)
    return best


def _lines(
    frame: pl.DataFrame, account: str, debit: str, credit: str, balance: str | None
) -> tuple[AccountLine, ...]:
    """سطر لكل حساب: أرقامه من الملف، وكل ملاحظة بسببها.

    الملاحظات اللي بتتقال (وكلها بسبب مكتوب):
    - حساب على الجانبين في نفس الصف.
    - رصيد على عكس طبيعة نوعه: أصل/مصروف دائن، أو التزام/ملكية/إيراد مدين.
    - رصيد سالب في حساب أصل.
    - حساب بلا اسم.
    """
    names = [str(value) for value in frame.get_column(account).to_list()]
    debits = _numeric(frame, debit)
    credits = _numeric(frame, credit)
    balances = _numeric(frame, balance) if balance is not None else []
    lines: list[AccountLine] = []
    for index, name in enumerate(names):
        one = debits[index] if index < len(debits) else 0.0
        other = credits[index] if index < len(credits) else 0.0
        stated = balances[index] if index < len(balances) else one - other
        side = (
            "debit"
            if stated > MATCH_TOLERANCE
            else "credit"
            if stated < -MATCH_TOLERANCE
            else "zero"
        )
        kind = _account_type(name)
        reasons: list[str] = []
        if not name.strip():
            reasons.append("حساب بلا اسم")
        if one > MATCH_TOLERANCE and other > MATCH_TOLERANCE:
            reasons.append("حركة على الجانبين في نفس الصف")
        natural = NATURAL_SIDE.get(kind)
        if natural is not None and side not in {"zero", natural}:
            reasons.append(
                f"{TYPE_LABELS.get(kind, 'حساب')} برصيد {'دائن' if side == 'credit' else 'مدين'} "
                f"(طبيعته {'مدين' if natural == 'debit' else 'دائن'})"
            )
        if kind == "asset" and stated < -MATCH_TOLERANCE:
            reasons.append("رصيد سالب في حساب أصل")
        lines.append(
            AccountLine(
                name=name,
                debit=one,
                credit=other,
                balance=stated,
                side=side,
                account_type=kind,
                reasons=tuple(reasons),
            )
        )
    return tuple(lines)


def _unusual(frame: pl.DataFrame, balance: str | None, account: str) -> tuple[str, ...]:
    """البنود غير العادية: صفر بحركة، أو رصيد بعيد عن باقي الحسابات، أو بلا اسم."""
    found: list[str] = []
    names = [str(value) for value in frame.get_column(account).to_list()]
    for name in names:
        if not name.strip() or name.strip().lower() in {"none", "nan", "null"}:
            found.append("حساب بلا اسم")
            break
    if balance is None:
        return tuple(found)
    values = _numeric(frame, balance)
    if len(values) < MIN_ACCOUNTS_FOR_FENCE:
        return tuple(found)
    ordered = sorted(values)
    middle = len(ordered) // 2
    lower = ordered[:middle]
    upper = ordered[middle:]
    q1 = lower[len(lower) // 2]
    q3 = upper[len(upper) // 2]
    spread = q3 - q1
    low_fence = q1 - IQR_FACTOR * spread
    high_fence = q3 + IQR_FACTOR * spread
    for name, value in zip(names, values, strict=False):
        if value < low_fence or value > high_fence:
            found.append(f"{name}: {value:,.2f} خارج المدى ({low_fence:,.2f} – {high_fence:,.2f})")
    return tuple(found)


def _period_compare(
    frame: pl.DataFrame, opening: str | None, balance: str | None
) -> dict[str, Any]:
    """مقارنة أول المدة بآخرها لما العمودين موجودين."""
    if opening is None or balance is None:
        return {}
    first = _numeric(frame, opening)
    last = _numeric(frame, balance)
    if not first or len(first) != len(last):
        return {}
    moves = [round(b - a, 2) for a, b in zip(first, last, strict=True)]
    # النسبة لكل حساب: التغيير ÷ أول المدة، والفاضي بيفضل فاضي (مش قسمة على صفر).
    percents = [
        round((b - a) / a * 100, 2) if abs(a) > MATCH_TOLERANCE else None
        for a, b in zip(first, last, strict=True)
    ]
    biggest = max(range(len(moves)), key=lambda index: abs(moves[index])) if moves else 0
    return {
        "opening_total": round(sum(first), 2),
        "closing_total": round(sum(last), 2),
        "change": round(sum(last) - sum(first), 2),
        "biggest_move": moves[biggest] if moves else 0.0,
        "biggest_percent": percents[biggest] if percents else None,
        "moved_rows": sum(1 for move in moves if abs(move) > MATCH_TOLERANCE),
        "percents": percents,
    }


def analyse_trial_balance(frame: pl.DataFrame | None) -> TrialBalanceReport:
    """تقرير ميزان المراجعة من الجدول المفتوح.

    الجدول اللي مش فيه حساب ومدين ودائن بيرجع تقرير `usable=False` مع الأعمدة
    اللي لقاها: الشاشة بتقول «مش ميزان مراجعة» بدل ما تعرض أرقام مالهاش معنى.
    """
    if frame is None or frame.height == 0:
        return TrialBalanceReport(rows=0, columns=(), roles={}, balance=None, sides=None)
    columns = [str(name) for name in frame.columns]
    roles: dict[str, str] = {}
    for role in ROLE_NAMES:
        found = _find_role(columns, role)
        if found is not None:
            roles[role] = found
    report = TrialBalanceReport(
        rows=int(frame.height),
        columns=tuple(columns),
        roles=roles,
        balance=None,
        sides=None,
    )
    if not report.usable:
        return report
    debit = roles["debit"]
    credit = roles["credit"]
    account = roles["account"]
    balance = roles.get("balance")
    return TrialBalanceReport(
        rows=report.rows,
        columns=report.columns,
        roles=roles,
        balance=_balance_check(frame, debit, credit, balance),
        sides=_sides(frame, debit, credit, account),
        unusual=_unusual(frame, balance, account),
        period=_period_compare(frame, roles.get("opening"), balance),
        lines=_lines(frame, account, debit, credit, balance),
    )
