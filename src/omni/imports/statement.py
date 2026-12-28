"""كشف البنك كجدول: من كائن `Statement` لصفوف يقدر المشروع يفتحها.

القارئ (`omni.readers.bank`) بيرجّع كائنات، والمشروع كله بيشتغل على جداول،
والحلقة اللي بينهم كانت ناقصة — مكتبة بنك كاملة مالهاش طريق للشاشة. الملف ده
هو الحلقة: صفوف بعمودين منفصلين للمدين والدائن، لأن دي طريقة المراجعين،
وبصفّين للرصيد الافتتاحي والختامي عشان `fiscal.bank` يعرفهم.

كل رقم هنا `Decimal` جاي من القارئ، ومفيش نص بيتحوّل لرقم في الطبقة دي.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from omni.readers.bank import Statement, detect_statement_format, read_statement_file

__all__ = [
    "CLOSING_DESCRIPTION",
    "OPENING_DESCRIPTION",
    "STATEMENT_COLUMNS",
    "STATEMENT_FIELDS",
    "read_statement_table",
    "statement_rows",
]

#: أعمدة الجدول اللي بيتحفظ في المشروع. الأسماء عربية زي باقي جداول الاستيراد،
#: و`fiscal.bank.parse_statement_rows` بيقراها.
STATEMENT_COLUMNS: tuple[str, ...] = (
    "التاريخ",
    "تاريخ القيمة",
    "المرجع",
    "مدين",
    "دائن",
    "البيان",
    "الطرف الآخر",
    "الرصيد",
    "العملة",
)

#: اسم العمود في `STATEMENT_COLUMNS` لكل حقل بنعرضه، بمفتاح الحقل اللي هو آخر
#: جزء من مفتاح الكتالوج `shell.bank.columns.<field>`. الأسماء هنا عربية لأنها
#: عقد بيانات مع `fiscal.bank`، والشاشة بتشوف الحقل بس ومش بتكتب عربي.
STATEMENT_FIELDS: dict[str, str] = {
    "date": "التاريخ",
    "reference": "المرجع",
    "debit": "مدين",
    "credit": "دائن",
    "description": "البيان",
    "balance": "الرصيد",
}

OPENING_DESCRIPTION = "رصيد افتتاحي"
CLOSING_DESCRIPTION = "رصيد ختامي"


def _row(
    *,
    day: str,
    reference: str | None,
    debit: Decimal | None,
    credit: Decimal | None,
    description: str | None,
    counterparty: str | None,
    balance: Decimal | None,
    currency: str | None,
    value_date: str | None = None,
) -> tuple[Any, ...]:
    """صف واحد بالترتيب اللي في `STATEMENT_COLUMNS`."""
    return (
        day,
        value_date or day,
        reference or "",
        debit,
        credit,
        description or "",
        counterparty or "",
        balance,
        currency or "",
    )


def statement_rows(statement: Statement) -> list[tuple[Any, ...]]:
    """كشف واحد كصفوف: الرصيد الافتتاحي، الحركات، الرصيد الختامي.

    المدين والدائن عمودين منفصلين، وكل واحد موجب. الصف اللي ملهوش اتجاه
    مش هيتخمّن: `StatementLine.direction` جاي من القارئ، وأي قيمة تانية
    بتترفض بدل ما تتحول لمدين.
    """
    rows: list[tuple[Any, ...]] = []
    first_day = statement.lines[0].value_date if statement.lines else ""
    if statement.opening_balance is not None:
        rows.append(
            _row(
                day=first_day,
                reference=statement.reference,
                debit=None,
                credit=None,
                description=OPENING_DESCRIPTION,
                counterparty=None,
                balance=statement.opening_balance,
                currency=statement.currency,
            )
        )
    for line in statement.lines:
        if line.direction not in ("debit", "credit"):
            raise ValueError(
                f"a statement line has direction {line.direction!r}; "
                "a line is debit or credit, and it is not guessed"
            )
        debit = line.amount if line.direction == "debit" else None
        credit = line.amount if line.direction == "credit" else None
        rows.append(
            _row(
                day=line.value_date,
                reference=line.reference,
                debit=debit,
                credit=credit,
                description=line.description,
                counterparty=line.counterparty,
                balance=line.balance_after,
                currency=line.currency or statement.currency,
                value_date=line.value_date,
            )
        )
    last_day = statement.lines[-1].value_date if statement.lines else first_day
    if statement.closing_balance is not None:
        rows.append(
            _row(
                day=last_day,
                reference=statement.reference,
                debit=None,
                credit=None,
                description=CLOSING_DESCRIPTION,
                counterparty=None,
                balance=statement.closing_balance,
                currency=statement.currency,
            )
        )
    return rows


def read_statement_table(path: Path) -> tuple[str, list[tuple[Any, ...]]]:
    """الصيغة اللي اتقرا بيها الملف، وصفوفه."""
    fmt, rows, _account, _opening = read_statement_details(path)
    return fmt, rows


def read_statement_details(
    path: Path,
) -> tuple[str, list[tuple[Any, ...]], str | None, Decimal | None]:
    """الصيغة والصفوف، ومعاهم رقم الحساب والرصيد الافتتاحي **لو الملف قالهم**.

    الاتنين `None` لما الملف ميقولهمش. مفيش تخمين: رقم الحساب اللي بيتقري غلط
    أسوأ من إنه ما يظهرش — ده رقم بيحدد كشف مين ده (قرار ٢٨ ديسمبر ٢٠٢٦).
    """
    statement = read_statement_file(path)
    return (
        detect_statement_format(path) or statement.fmt,
        statement_rows(statement),
        statement.account,
        statement.opening_balance,
    )


#: أسماء الأعمدة اللي بنعرف بيها شكل الكشف في جدول PDF.
_DATE_NAMES = ("التاريخ", "تاريخ", "date", "التاريخ الميلادي")
_DESC_NAMES = ("البيان", "وصف", "الوصف", "بيان", "description", "details")
_DEBIT_NAMES = ("مدين", "خصم", "debit", "withdrawal", "المسحوب")
_CREDIT_NAMES = ("دائن", "إيداع", "credit", "deposit", "الموضوع")
_AMOUNT_NAMES = ("المبلغ", "amount", "قيمة الحركة")
_BALANCE_NAMES = ("الرصيد", "balance")


def _pick_column(header: list[str], names: tuple[str, ...]) -> int | None:
    """ترتيب أول عمود في `header` اسمه من `names` (مقارنة مشدّدة بعد التنظيف)."""
    cleaned = [str(name).strip().lower() for name in header]
    for wanted in names:
        wanted_lower = wanted.strip().lower()
        for position, name in enumerate(cleaned):
            if name == wanted_lower or wanted_lower in name:
                return position
    return None


def statement_rows_from_blocks(blocks: list[object]) -> list[tuple[object, ...]]:
    """حوّل جداول PDF لصفوف كشف. بيرجّع [] لو مفيش جدول شكله كشف.

    الشرط: عمود تاريخ + (مبلغ أو مدين/دائن). الكشف اللي مالوش تاريخ مش كشف،
    واللي مالوش مبلغ مش حركة — بنرفضهم بدل ما نعرض جدول عام على إنه حركات.
    """
    best: list[tuple[object, ...]] = []
    for block in blocks or []:
        header = [str(name) for name in getattr(block, "header", []) or []]
        rows = list(getattr(block, "rows", []) or [])
        if not header or not rows:
            continue
        date_at = _pick_column(header, _DATE_NAMES)
        debit_at = _pick_column(header, _DEBIT_NAMES)
        credit_at = _pick_column(header, _CREDIT_NAMES)
        amount_at = _pick_column(header, _AMOUNT_NAMES)
        balance_at = _pick_column(header, _BALANCE_NAMES)
        desc_at = _pick_column(header, _DESC_NAMES)
        if date_at is None or (amount_at is None and debit_at is None and credit_at is None):
            continue
        built: list[tuple[object, ...]] = []
        for row in rows:
            cells = list(row)
            if date_at >= len(cells):
                continue
            date = cells[date_at]
            if date in (None, ""):
                continue
            description = cells[desc_at] if desc_at is not None and desc_at < len(cells) else ""
            debit = cells[debit_at] if debit_at is not None and debit_at < len(cells) else None
            credit = cells[credit_at] if credit_at is not None and credit_at < len(cells) else None
            # جدول بعمود مبلغ واحد: الإشارة هي اللي بتقول مدين ولا دائن.
            if (
                amount_at is not None
                and amount_at < len(cells)
                and debit in (None, "")
                and credit in (None, "")
            ):
                amount = cells[amount_at]
                text = str(amount).strip()
                if text.startswith("-"):
                    debit, credit = text, None
                else:
                    debit, credit = None, text
            balance = (
                cells[balance_at] if balance_at is not None and balance_at < len(cells) else None
            )
            built.append((date, description, debit, credit, balance))
        if len(built) > len(best):
            best = built
    return best
