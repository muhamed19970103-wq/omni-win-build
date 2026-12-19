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

**الشكل المرجعي هو تصدير Odoo** — مكتب المحاسب شغال على Odoo، فأول ملف ميزان
هيوصل غالبًا من هناك. وده معناه تلات حاجات بيتعامل معاها الملف ده:

- عناوين عربية وإنجليزية جنب بعض (``رقم الحساب``/``Code`` · ``اسم الحساب``/``Account`` ·
  ``مدين``/``Debit`` · ``دائن``/``Credit`` · ``الرصيد``/``Balance``).
- أرقام مكتوبة زي ما Odoo بيكتبها: فواصل آلاف، والسالب بين قوسين ``(1,234.00)``،
  وبفاصلة عشرية عربية ``1٬234٫56``، وأرقام عربية ``١٢٣٤``.
- **صف إجمالي في الآخر** مش حساب: بيتشال من الحسابات، وبيتقارن بالمحسوب عشان
  يبان لو التصدير نفسه ناقص صف.

كل الأرقام هنا محسوبة من الجدول نفسه، والوحدات زي ما هي (مش بنحوّل عملة).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Final

import polars as pl

from omni.format.numbers import number_text

#: أسماء الأعمدة المحتملة لكل دور. الأول المطابق بيكسب، وبعده الأطول.
ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "account": (
        "اسم الحساب",
        "الحساب",
        "account",
        "account name",
        "اسم الحساب/account",
    ),
    "code": (
        "رقم الحساب",
        "كود الحساب",
        "رمز الحساب",
        "code",
        "account code",
        "account_code",
    ),
    "debit": ("مدين", "debit", "dr", "debit balance"),
    "credit": ("دائن", "credit", "cr", "credit balance"),
    "balance": ("الرصيد", "رصيد", "balance", "closing balance", "رصيد آخر المدة"),
    "opening": ("رصيد أول المدة", "رصيد افتتاحي", "opening balance", "opening"),
}

#: كلمات صف الإجمالي زي ما بتطلع من Odoo ومن التصديرات اليدوية.
TOTAL_WORDS: Final[tuple[str, ...]] = (
    "الاجمالي",
    "إجمالي",
    "اجمالي",
    "المجموع",
    "مجموع",
    "total",
    "totals",
    "grand total",
    "sum",
)

#: أرقام عربية وفارسية → لاتينية، عشان التحويل لرقم ميفشلش.
_ARABIC_DIGITS: Final = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
    "01234567890123456789",
)

#: حروف عربية بتتكتب بأكتر من شكل، والتوحيد بيخلي المطابقة تشتغل.
_LETTER_FOLD: Final = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ـ": ""})

#: عدد أرقام المجموعة الأخيرة اللي بتخلي الفاصلة فاصلة آلاف.
THOUSANDS_DIGITS: Final = 3

#: حد الشاذ: مضاعف المدى الربيعي.
IQR_FACTOR: Final = 1.5

#: أقل عدد حسابات عشان حدود IQR تتحسب أصلًا.
MIN_ACCOUNTS_FOR_FENCE: Final = 5

#: الفرق اللي بيتقال إنه «مطابق» — نص وحدة عملة.
MATCH_TOLERANCE: Final = 0.01

#: أعمدة الإجمالي اللي بتتقارن بالصف المكتوب في الملف.
RECONCILED: Final[tuple[str, ...]] = ("debit", "credit", "balance")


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
        "عملاء",
        "ذمم مدينة",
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
        "ذمم دائنة",
        "ضريبة القيمة المضافة",
        "ضرائب",
        "ضريبة",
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


def parse_amount(value: Any) -> float | None:  # noqa: PLR0912 - بيفك صيغ كتير
    """رقم من خلية كما بيكتبها Odoo أو إكسل، أو ``None`` لو مش رقم.

    بيفهم: ``1,234.56`` · ``(1,234.56)`` سالب · ``1٬234٫56`` عربي ·
    ``١٢٣٤٫٥`` أرقام عربية · ``1234-`` سالب في الآخر · ``1.234,56`` أوروبي.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        number = float(value)
        return None if math.isnan(number) or math.isinf(number) else number
    text = str(value).translate(_ARABIC_DIGITS).strip()
    if not text:
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1].strip()
    if text.endswith("-"):
        negative = True
        text = text[:-1].strip()
    if text.startswith("-"):
        negative = True
        text = text[1:].strip()
    elif text.startswith("+"):
        text = text[1:].strip()
    cleaned = "".join(char for char in text if char.isdigit() or char in ".,٬٫")
    cleaned = cleaned.replace("٬", ",").replace("٫", ".")
    if not any(char.isdigit() for char in cleaned):
        return None
    if "." in cleaned and "," in cleaned:
        # الأخير هو الفاصل العشري، والتاني فاصل آلاف.
        if cleaned.rfind(".") > cleaned.rfind(","):
            cleaned = cleaned.replace(",", "")
        else:
            cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        head, _, tail = cleaned.rpartition(",")
        cleaned = (
            cleaned.replace(",", "")
            if head and len(tail) == THOUSANDS_DIGITS
            else cleaned.replace(",", ".")
        )
    try:
        number = float(cleaned)
    except ValueError:  # pragma: no cover - الحماية من نص غريب بعد التنضيف
        return None
    return -number if negative else number


def _fold(text: Any) -> str:
    """نص موحّد للمقارنة: حروف عربية موحّدة، حروف صغيرة، ومسافات واحدة."""
    folded = str(text or "").translate(_LETTER_FOLD).lower()
    return " ".join(folded.split())


@dataclass(frozen=True)
class BalanceRow:
    """صف واحد كما هو في الملف، بأرقامه المحوّلة وعلامة «صف إجمالي»."""

    name: str
    code: str
    debit: float
    credit: float
    balance: float
    opening: float | None = None
    is_total: bool = False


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
    code: str = ""

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتصدّر بالحروف."""
        return {
            "رقم الحساب": self.code,
            "الحساب": self.name,
            "مدين": round(self.debit, 2),
            "دائن": round(self.credit, 2),
            "الرصيد": round(self.balance, 2),
            "الجانب": "مدين"
            if self.side == "debit"
            else "دائن"
            if self.side == "credit"
            else "صفر",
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
    #: صف الإجمالي كما كتبه الملف (مش محسوب هنا)، ونتيجة مقارنته بالمحسوب.
    file_totals: dict[str, float] = field(default_factory=dict)
    reconcile: dict[str, Any] = field(default_factory=dict)
    #: عدد صفوف الإجمالي اللي اتشالت من الحسابات.
    excluded_rows: int = 0
    #: خلايا فيها نص مش رقم، فمتحسبتش — بتتقال عشان الرقم الناقص يبان.
    unreadable: int = 0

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
            "file_totals": dict(self.file_totals),
            "reconcile": dict(self.reconcile),
            "excluded_rows": self.excluded_rows,
            "unreadable": self.unreadable,
        }

    def headline(self) -> str:
        """جملة واحدة تلخّص المطابقة — اللي القارئ بيقراه أولًا."""
        if self.balance is None:
            return "مفيش أعمدة مدين ودائن، فمفيش مطابقة تتقال."
        debit = number_text(self.balance.debit_total, "money")
        credit = number_text(self.balance.credit_total, "money")
        if self.balance.balanced:
            sentence = f"الميزان مطابق: مدين {debit} = دائن {credit}."
        else:
            difference = number_text(self.balance.difference, "money")
            sentence = f"الميزان مش مطابق: الفرق {difference} (مدين {debit} · دائن {credit})."
        return sentence + self.reconcile_sentence()

    def reconcile_sentence(self) -> str:
        """سطر مقارنة صف الإجمالي المكتوب في الملف بالمحسوب من الصفوف."""
        if not self.reconcile:
            return ""
        if self.reconcile.get("matches"):
            return " الإجمالي في الملف مطابق للمحسوب من الصفوف."
        parts = [
            f"{label} في الملف {number_text(self.file_totals.get(role, 0.0), 'money')} "
            f"والمحسوب {number_text(self.reconcile['fields'][role]['computed'], 'money')}"
            for role, label in (("debit", "مدين"), ("credit", "دائن"))
            if role in self.reconcile.get("fields", {})
            and abs(self.reconcile["fields"][role]["difference"]) > MATCH_TOLERANCE
        ]
        detail = " · ".join(parts) if parts else "فرق في الرصيد"
        return f" الإجمالي في الملف مش مطابق للمحسوب: {detail}."


def _assign_roles(columns: list[str]) -> dict[str, str]:
    """دور كل عمود: مطابقة تامة الأول لكل الأدوار، وبعدين مطابقة جزئية بالأطول.

    المطابقة التامة الأول بتمنع «رقم الحساب» إنه يتقرا كـ«الحساب»، وده كان
    بيخلي اسم الحساب يبقى رقم في تصدير Odoo.
    """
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


def _raw_rows(frame: pl.DataFrame, roles: dict[str, str]) -> tuple[list[BalanceRow], int]:
    """كل صفوف الملف بأرقامها، وعدد الخلايا اللي فيها نص مش رقم."""
    balance = roles.get("balance")
    opening = roles.get("opening")
    # الأعمدة بتتحوّل لقوايم مرة واحدة برّه الحلقة. `_cell` كان بينادي
    # `to_list()` على العمود كله في كل خلية، فالتكلفة كانت تربيعية: ٣٠ ثانية
    # على ٢٠ ألف صف. نفس القيم بالحرف، بس الحلقة بقت خطّية.
    columns: dict[str, list[Any] | None] = {
        role: (frame.get_column(roles[role]).to_list() if roles.get(role) else None)
        for role in ("account", "code", "debit", "credit", "balance", "opening")
    }
    account_values = columns["account"] or []
    code_values = columns["code"]
    # الأعمدة اللي موجودة بس بتتحوّل: العمود الغايب كان بيتنادى عليه
    # `parse_amount(None)` لكل صف في كل دور.
    debit_values = columns["debit"]
    credit_values = columns["credit"]
    balance_values = columns["balance"]
    opening_values = columns["opening"]
    rows: list[BalanceRow] = []
    unreadable = 0
    height = frame.height
    for index in range(height):
        raw_name = account_values[index] if index < len(account_values) else ""
        name = raw_name.strip() if isinstance(raw_name, str) else str(raw_name or "").strip()
        code_text = ""
        if code_values is not None and index < len(code_values):
            raw_code = code_values[index]
            code_text = (
                raw_code.strip() if isinstance(raw_code, str) else str(raw_code or "").strip()
            )
        # جمع الأعمدة الموجودة بس، من غير قاموس لكل صف: الحلقة دي بتتنفّذ على
        # كل صف في الملف، وأي شغل زايد فيها بيتضرب في عدد الصفوف.
        debit = credit = stated = 0.0
        opening_value = 0.0
        if debit_values is not None:
            raw = debit_values[index] if index < len(debit_values) else None
            number = parse_amount(raw)
            if number is None and raw is not None and str(raw).strip():
                unreadable += 1
            debit = 0.0 if number is None else number
        if credit_values is not None:
            raw = credit_values[index] if index < len(credit_values) else None
            number = parse_amount(raw)
            if number is None and raw is not None and str(raw).strip():
                unreadable += 1
            credit = 0.0 if number is None else number
        if balance_values is not None:
            raw = balance_values[index] if index < len(balance_values) else None
            number = parse_amount(raw)
            if number is None and raw is not None and str(raw).strip():
                unreadable += 1
            stated = 0.0 if number is None else number
        if opening_values is not None:
            raw = opening_values[index] if index < len(opening_values) else None
            number = parse_amount(raw)
            if number is None and raw is not None and str(raw).strip():
                unreadable += 1
            opening_value = 0.0 if number is None else number
        if balance is None:
            stated = debit - credit
        rows.append(
            BalanceRow(
                name=name,
                code=code_text,
                debit=debit,
                credit=credit,
                balance=stated,
                opening=opening_value if opening is not None else None,
            )
        )
    return rows, unreadable


def _words(text: Any) -> list[str]:
    """كلمات الخلية، بعد ما الفواصل بين اللغتين (``Total/الإجمالي``) تبقى مسافات."""
    folded = _fold(text)
    for separator in ("/", "|", "·", ":", "-", "_"):
        folded = folded.replace(separator, " ")
    return [word for word in folded.split() if word]


def _looks_total(row: BalanceRow) -> bool:
    """الصف ده صف إجمالي مكتوب في الملف، بالاسم أو بالكود."""
    return any(word in TOTAL_WORDS for text in (row.name, row.code) for word in _words(text))


def _is_exact_total(row: BalanceRow) -> bool:
    """كل كلمة في اسمه أو كوده كلمة إجمالي: ``Total/الإجمالي`` مثلًا."""
    for text in (row.name, row.code):
        words = _words(text)
        if words and all(word in TOTAL_WORDS for word in words):
            return True
    return False


def _split_totals(rows: list[BalanceRow]) -> tuple[list[BalanceRow], list[BalanceRow]]:
    """افصل صفوف الإجمالي عن الحسابات.

    صف الإجمالي اللي اسمه «إجمالي» بالظبط بيتشال دايمًا. أما صف اسمه زي
    «إجمالي المبيعات» (حساب حقيقي) فبيتشال بس لو أرقامه هي مجموع باقي
    الصفوف — عشان حساب اسمه فيه كلمة إجمالي ما يختفيش من الميزان.
    """
    candidates = [row for row in rows if _looks_total(row)]
    if not candidates:
        return rows, []
    accounts = [row for row in rows if row not in candidates]
    sums = {
        role: sum(getattr(row, role) for row in accounts) for role in ("debit", "credit", "balance")
    }
    totals: list[BalanceRow] = []
    kept: list[BalanceRow] = []
    for row in candidates:
        exact = _is_exact_total(row)
        matches = all(
            abs(getattr(row, role) - sums[role]) <= MATCH_TOLERANCE
            for role in ("debit", "credit")
            if abs(sums[role]) > MATCH_TOLERANCE or abs(getattr(row, role)) > MATCH_TOLERANCE
        )
        if exact or matches:
            totals.append(row)
        else:
            kept.append(row)
    del kept  # الصفوف اللي شبه الإجمالي ومش إجمالي بترجع مكانها في ترتيبها
    total_ids = {id(row) for row in totals}
    return [row for row in rows if id(row) not in total_ids], totals


def _balance_check(rows: list[BalanceRow], has_balance: bool) -> BalanceCheck:
    """مجموع المدين والدائن، وعدد الصفوف اللي رصيدها مش مدين − دائن."""
    debit_total = sum(row.debit for row in rows)
    credit_total = sum(row.credit for row in rows)
    difference = debit_total - credit_total
    off = 0
    if has_balance:
        off = sum(
            1 for row in rows if abs((row.debit - row.credit) - row.balance) > MATCH_TOLERANCE
        )
    return BalanceCheck(
        debit_total=debit_total,
        credit_total=credit_total,
        difference=difference,
        balanced=abs(difference) <= MATCH_TOLERANCE and off == 0,
        rows_off=off,
    )


def _sides(rows: list[BalanceRow]) -> SideTotals:
    """عدد الحسابات على كل جانب، والحسابات اللي إشارتها غريبة."""
    abnormal: list[str] = []
    debit_accounts = 0
    credit_accounts = 0
    zero_accounts = 0
    for row in rows:
        if abs(row.debit) <= MATCH_TOLERANCE and abs(row.credit) <= MATCH_TOLERANCE:
            zero_accounts += 1
            continue
        if row.debit > 0:
            debit_accounts += 1
        if row.credit > 0:
            credit_accounts += 1
        if row.debit > MATCH_TOLERANCE and row.credit > MATCH_TOLERANCE:
            abnormal.append(row.name)
    return SideTotals(
        debit_accounts=debit_accounts,
        credit_accounts=credit_accounts,
        zero_accounts=zero_accounts,
        abnormal=tuple(abnormal),
    )


def _account_type(name: str) -> str:
    """نوع الحساب من اسمه، أو «unknown» لما الاسم مايقولش."""
    folded = _fold(name)
    best = "unknown"
    best_length = 0
    for kind, words in ACCOUNT_TYPES.items():
        for word in words:
            if _fold(word) in folded and len(word) > best_length:
                best = kind
                best_length = len(word)
    return best


def _lines(rows: list[BalanceRow], has_balance: bool) -> tuple[AccountLine, ...]:
    """سطر لكل حساب: أرقامه من الملف، وكل ملاحظة بسببها.

    الملاحظات اللي بتتقال (وكلها بسبب مكتوب):
    - حساب على الجانبين في نفس الصف.
    - رصيد على عكس طبيعة نوعه: أصل/مصروف دائن، أو التزام/ملكية/إيراد مدين.
    - رصيد سالب في حساب أصل.
    - حساب بلا اسم.
    """
    del has_balance  # الرصيد محسوب في الصف نفسه لما العمود مش موجود
    lines: list[AccountLine] = []
    for row in rows:
        stated = row.balance
        side = (
            "debit"
            if stated > MATCH_TOLERANCE
            else "credit"
            if stated < -MATCH_TOLERANCE
            else "zero"
        )
        kind = _account_type(row.name)
        reasons: list[str] = []
        if not row.name.strip():
            reasons.append("حساب بلا اسم")
        if row.debit > MATCH_TOLERANCE and row.credit > MATCH_TOLERANCE:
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
                name=row.name,
                code=row.code,
                debit=row.debit,
                credit=row.credit,
                balance=stated,
                side=side,
                account_type=kind,
                reasons=tuple(reasons),
            )
        )
    return tuple(lines)


def _unusual(rows: list[BalanceRow], has_balance: bool) -> tuple[str, ...]:
    """البنود غير العادية: صفر بحركة، أو رصيد بعيد عن باقي الحسابات، أو بلا اسم."""
    found: list[str] = []
    if any(not row.name.strip() or _fold(row.name) in {"none", "nan", "null"} for row in rows):
        found.append("حساب بلا اسم")
    if not has_balance or len(rows) < MIN_ACCOUNTS_FOR_FENCE:
        return tuple(found)
    ordered = sorted(row.balance for row in rows)
    middle = len(ordered) // 2
    lower = ordered[:middle]
    upper = ordered[middle:]
    q1 = lower[len(lower) // 2]
    q3 = upper[len(upper) // 2]
    spread = q3 - q1
    low_fence = q1 - IQR_FACTOR * spread
    high_fence = q3 + IQR_FACTOR * spread
    for row in rows:
        if row.balance < low_fence or row.balance > high_fence:
            found.append(
                f"{row.name}: {number_text(row.balance, 'money')} خارج المدى "
                f"({number_text(low_fence, 'money')} – {number_text(high_fence, 'money')})"
            )
    return tuple(found)


def _period_compare(rows: list[BalanceRow]) -> dict[str, Any]:
    """مقارنة أول المدة بآخرها لما العمودين موجودين."""
    if not rows or any(row.opening is None for row in rows):
        return {}
    first = [float(row.opening or 0.0) for row in rows]
    last = [row.balance for row in rows]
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


def _reconcile(
    rows: list[BalanceRow], totals: list[BalanceRow]
) -> tuple[dict[str, float], dict[str, Any]]:
    """قارن صف الإجمالي المكتوب في الملف بالمحسوب من الحسابات."""
    if not totals:
        return {}, {}
    file_total = totals[-1]
    computed = {
        "debit": sum(row.debit for row in rows),
        "credit": sum(row.credit for row in rows),
        "balance": sum(row.balance for row in rows),
    }
    fields = {
        role: {
            "file": round(getattr(file_total, role), 2),
            "computed": round(computed[role], 2),
            "difference": round(getattr(file_total, role) - computed[role], 2),
        }
        for role in RECONCILED
    }
    return (
        {role: round(getattr(file_total, role), 2) for role in RECONCILED},
        {
            "fields": fields,
            "matches": all(
                abs(field["difference"]) <= MATCH_TOLERANCE for field in fields.values()
            ),
        },
    )


def analyse_trial_balance(frame: pl.DataFrame | None) -> TrialBalanceReport:
    """تقرير ميزان المراجعة من الجدول المفتوح.

    الجدول اللي مش فيه حساب ومدين ودائن بيرجع تقرير `usable=False` مع الأعمدة
    اللي لقاها: الشاشة بتقول «مش ميزان مراجعة» بدل ما تعرض أرقام مالهاش معنى.
    """
    if frame is None or frame.height == 0:
        return TrialBalanceReport(rows=0, columns=(), roles={}, balance=None, sides=None)
    columns = [str(name) for name in frame.columns]
    roles = _assign_roles(columns)
    empty = TrialBalanceReport(
        rows=int(frame.height), columns=tuple(columns), roles=roles, balance=None, sides=None
    )
    if not empty.usable:
        return empty
    raw, unreadable = _raw_rows(frame, roles)
    accounts, totals = _split_totals(raw)
    has_balance = "balance" in roles
    file_totals, reconcile = _reconcile(accounts, totals)
    return TrialBalanceReport(
        rows=empty.rows,
        columns=empty.columns,
        roles=roles,
        balance=_balance_check(accounts, has_balance),
        sides=_sides(accounts),
        unusual=_unusual(accounts, has_balance),
        period=_period_compare(accounts),
        lines=_lines(accounts, has_balance),
        file_totals=file_totals,
        reconcile=reconcile,
        excluded_rows=len(totals),
        unreadable=unreadable,
    )
