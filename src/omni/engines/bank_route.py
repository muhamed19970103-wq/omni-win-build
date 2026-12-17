"""مطابقة كشف بنك (MT940 · CAMT.053 · OFX) على الجدول المفتوح.

`omni.bank` كان بيقرا الكشوف ومفيش طريق ليه من الشاشة. المسار ده بيقرا الكشف
ويطابقه على الجدول: كل حركة في الكشف بتدور على صف بنفس المبلغ والتاريخ.
اللي مش لاقي بيظهر باسمه — «في الكشف بس» أو «في الجدول بس» — مش بيتخفي.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from omni.bank import BankTransaction, StatementError, read_statement
from omni.engines.adapters import EngineError, EngineResult
from omni.format.numbers import number_text

#: أعمدة النتيجة زي ما بتظهر للمستخدم.
COLUMNS = ("الحالة", "التاريخ", "المبلغ", "المرجع", "الوصف")

#: التاريخ بيتكتب تلات أجزاء: سنة وشهر ويوم.
_DATE_PARTS = 3

MATCHED = "مطابق"
STATEMENT_ONLY = "في الكشف بس"
TABLE_ONLY = "في الجدول بس"


def _amount(transaction: BankTransaction) -> Decimal | None:
    """مبلغ الحركة بإشارته: السحب سالب والإيداع موجب."""
    if transaction.credit is not None:
        return Decimal(transaction.credit)
    if transaction.debit is not None:
        return -Decimal(transaction.debit)
    return None


def _date_of(value: Any) -> date | None:
    """التاريخ لو النص ينفع تاريخ، وإلا None."""
    text = str(value).strip()
    for separator in ("-", "/"):
        parts = text.split(separator)
        if len(parts) == _DATE_PARTS and all(part.isdigit() for part in parts):
            numbers = [int(part) for part in parts]
            for year, month, day in (numbers, list(reversed(numbers))):
                try:
                    return date(year, month, day)
                except ValueError:
                    continue
    return None


def _table_amounts(rows: Sequence[Sequence[Any]]) -> list[tuple[int, int, Decimal]]:
    """(صف، عمود، مبلغ) لكل رقم في الجدول."""
    found: list[tuple[int, int, Decimal]] = []
    for row_index, row in enumerate(rows):
        for column_index, value in enumerate(row):
            if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
                found.append((row_index, column_index, Decimal(str(value))))
    return found


def read_statement_transactions(path: str | Path) -> tuple[BankTransaction, ...]:
    """حركات الكشف من ملف، أو خطأ بالعربي بيقول الملف إيه."""
    try:
        statement = read_statement(Path(path))
    except StatementError as error:
        raise EngineError(
            f"مش قادر يقرا الكشف: {error} — الصيغ المدعومة MT940 · CAMT.053 · OFX."
        ) from error
    return tuple(statement.transactions)


def reconcile_statement(
    rows: Sequence[Sequence[Any]], transactions: Sequence[BankTransaction]
) -> EngineResult:
    """طابِق حركات الكشف على صفوف الجدول بالمبلغ والتاريخ."""
    amounts = _table_amounts(rows)
    matched_rows: set[int] = set()
    out: list[tuple[str, ...]] = []
    for transaction in transactions:
        amount = _amount(transaction)
        if amount is None:
            continue
        when = transaction.date
        hit: int | None = None
        for row_index, _column_index, value in amounts:
            if value.quantize(Decimal("0.01")) != amount.quantize(Decimal("0.01")):
                continue
            row_date = None
            for cell in rows[row_index]:
                row_date = _date_of(cell)
                if row_date is not None:
                    break
            if when is not None and row_date is not None and when != row_date:
                continue
            hit = row_index
            break
        if hit is not None:
            matched_rows.add(hit)
        out.append(
            (
                MATCHED if hit is not None else STATEMENT_ONLY,
                when.isoformat() if when is not None else "",
                number_text(amount, "money", places=2),
                transaction.reference,
                transaction.description,
            )
        )
    for row_index in range(len(rows)):
        if row_index in matched_rows:
            continue
        first = rows[row_index][0] if rows[row_index] else ""
        out.append((TABLE_ONLY, str(first), "", "", ""))
    if not out:
        raise EngineError("الكشف مفيهوش حركات — مفيش حاجة تتطابق.")
    matched = sum(1 for row in out if row[0] == MATCHED)
    return EngineResult(
        engine="bank",
        title="مطابقة كشف بنك",
        columns=COLUMNS,
        rows=tuple(out),
        notes=(
            f"{len(transactions)} حركة في الكشف · {matched} مطابقة · "
            f"{sum(1 for row in out if row[0] == STATEMENT_ONLY)} في الكشف بس · "
            f"{sum(1 for row in out if row[0] == TABLE_ONLY)} في الجدول بس.",
            "المطابقة بالمبلغ والتاريخ. الحركة اللي مش لاقية صف بتفضل ظاهرة — مش بتتشال.",
        ),
    )
