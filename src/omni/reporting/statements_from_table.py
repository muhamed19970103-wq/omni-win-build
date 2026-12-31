"""ميزان مراجعة وكشف حساب من الجدول المفتوح.

`omni.reporting.statements` كان بيبني التقريرين من أرقام جاهزة، ومفيش طريق
من الجدول اللي محمد فاتحه للتقارير دي. الوحدة دي بتاخد اسم الجدول وأسماء
الأعمدة، ولو عمود ناقص بتقول اسمه بالعربي بدل ما تخترع رقم.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from omni.core.sql_ident import quote_name
from omni.reporting import statements
from omni.reporting.provenance import ProvenanceRef
from omni.reporting.table_report import (
    _export_source,
    _plain,
    _sha256,
    _source_id,
    write_report,
)

#: أسماء الأعمدة المقبولة، بالعربي والإنجليزي. أول اسم موجود هو اللي يتستخدم.
CODE_NAMES = ("كود الحساب", "رقم الحساب", "الحساب", "code", "account", "account_code")
NAME_NAMES = ("اسم الحساب", "الحساب", "name", "account_name")
DEBIT_NAMES = ("مدين", "debit", "debits")
#: عمود العملة اختياري: لو موجود، كل صف بياخد عملته والتقرير بيفصل الإجماليات.
CURRENCY_NAMES = ("العملة", "currency", "cur", "ccy")
CREDIT_NAMES = ("دائن", "credit", "credits")
#: عمود الرصيد المطبوع، لو الجدول فيه واحد — بيتقارن بالمحسوب مش بيتصدّق.
BALANCE_NAMES = ("رصيد", "الرصيد", "balance")
#: عمود العميل: بيفصل الكشف لكل عميل لو الجدول فيه أكتر من واحد.
CUSTOMER_NAMES = ("عميل", "العميل", "customer", "client")


class StatementRouteError(ValueError):
    """الجدول المفتوح مش فيه اللي التقرير محتاجه."""


def _columns(connection: Any, view: str) -> list[str]:
    """أسماء أعمدة الجدول كما هي في القاعدة."""
    described = connection.execute(f"DESCRIBE SELECT * FROM {_plain(view)}").fetchall()  # noqa: S608
    return [str(row[0]) for row in described]


def _pick(columns: Sequence[str], names: Sequence[str], what: str) -> str:
    """أول اسم عمود موجود من القائمة، أو خطأ بيسمّي المطلوب."""
    for name in names:
        for column in columns:
            if column.strip().lower() == name.strip().lower():
                return column
    raise StatementRouteError(f"الجدول مفيهوش عمود {what}. المطلوب واحد من: {' · '.join(names)}.")


def _amount(value: Any) -> Decimal:
    """الخلية كمبلغ. الفاضي صفر، وأي نص مش رقم بيوقف التقرير باسمه."""
    if value is None or value == "":
        return Decimal(0)
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return Decimal(str(value))
    text = str(value).strip().replace(",", "").replace("،", "")
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    try:
        return Decimal(text)
    except InvalidOperation as error:
        raise StatementRouteError(f"خلية مش رقم: «{value}» — التقرير مش بيخمّن.") from error


def _provenance(connection: Any, view: str, out: Path) -> ProvenanceRef:
    """مصدر مشاور عليه: نفس الجدول متصدَّر على القرص بهاشه."""
    source = _export_source(connection, _plain(view), out.with_name(f"{out.stem}-source.xlsx"))
    return ProvenanceRef(
        source_id=_source_id(),
        path=source.name,
        sha256=_sha256(source),
        title=_plain(view),
        # التقرير الإنجليزي بيكتب «Ledger» مش الاسم العربي ولا اسم الملف: اسم
        # الملف مش بيقول للمراجع الأجنبي إيه ده (قرار المالك، ٣١ ديسمبر ٢٠٢٦، DF-204).
        title_en="Ledger",
    )


def trial_balance_from_table(
    connection: Any,
    view: str,
    out: str | Path,
    *,
    moment: datetime | None = None,
    client_ar: str = "",
    as_of_ar: str = "",
) -> Path:
    """ابنِ ميزان مراجعة من الجدول المفتوح واكتبه، ورجّع مكانه."""
    columns = _columns(connection, view)
    code = _pick(columns, CODE_NAMES, "كود الحساب")
    name = _pick(columns, NAME_NAMES, "اسم الحساب")
    debit_column = _pick(columns, DEBIT_NAMES, "مدين")
    credit_column = _pick(columns, CREDIT_NAMES, "دائن")
    selected = ", ".join(quote_name(column) for column in (code, name, debit_column, credit_column))
    currency_column = next((name for name in CURRENCY_NAMES if name in columns), "")
    if currency_column:
        selected = f"{selected}, {quote_name(currency_column)}"
    query = f"SELECT {selected} FROM {quote_name(_plain(view))}"  # noqa: S608 - أسماء من الجدول
    lines: list[statements.AccountLine] = []
    for row in connection.execute(query).fetchall():
        row_code, row_name, row_debit, row_credit = row[:4]
        row_currency = str(row[4] or "") if currency_column else ""
        debit = _amount(row_debit)
        credit = _amount(row_credit)
        lines.append(
            statements.AccountLine(
                code=str(row_code),
                name_ar=str(row_name),
                name_en=str(row_name),
                debit=debit,
                credit=credit,
                balance=debit - credit,
                currency=row_currency,
            )
        )
    if not lines:
        raise StatementRouteError("الجدول فاضي — مفيش حسابات في ميزان المراجعة.")
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    stamp = (moment or datetime.now().astimezone()).strftime("%Y-%m-%d")
    debit_total = sum((line.debit for line in lines), Decimal(0))
    credit_total = sum((line.credit for line in lines), Decimal(0))
    balance_total = sum((line.balance for line in lines), Decimal(0))
    unbalanced = ""
    if debit_total != credit_total:
        # ميزان مش متوازن بيتكتب بمجاميعه الحقيقية وبسطر بيقول إنه مش متوازن.
        unbalanced = (
            f"الميزان مش متوازن: المدين {debit_total} والدائن {credit_total}، "
            f"الفرق {debit_total - credit_total}."
        )
    report = statements.trial_balance(
        accounts=lines,
        debit_total=debit_total,
        credit_total=credit_total,
        balance_total=balance_total,
        ref=_provenance(connection, view, target),
        root=target.parent,
        client_ar=client_ar,
        stamp=stamp,
        as_of_ar=as_of_ar,
        unbalanced_ar=unbalanced,
    )
    return write_report(report, target)


#: أعمدة كشف الحساب: التاريخ والمستند اختياريين، المدين والدائن أساسيين.
DATE_NAMES = ("التاريخ", "date", "day")
DOCUMENT_NAMES = ("المستند", "المرجع", "رقم المستند", "document", "reference", "ref")


def customer_statement_from_table(
    connection: Any,
    view: str,
    out: str | Path,
    *,
    customer_ar: str,
    moment: datetime | None = None,
) -> Path:
    """ابنِ كشف حساب من الجدول المفتوح: حركات برصيد جاري، واكتبه."""
    columns = _columns(connection, view)
    debit_column = _pick(columns, DEBIT_NAMES, "مدين")
    credit_column = _pick(columns, CREDIT_NAMES, "دائن")
    date_column = next((name for name in DATE_NAMES if name in columns), "")
    document_column = next((name for name in DOCUMENT_NAMES if name in columns), "")
    selected = [quote_name(column) for column in (date_column, document_column) if column]
    selected.extend(quote_name(column) for column in (debit_column, credit_column))
    query = f"SELECT {', '.join(selected)} FROM {quote_name(_plain(view))}"  # noqa: S608 - أسماء من الجدول
    lines: list[statements.StatementLine] = []
    running = Decimal(0)
    for row in connection.execute(query).fetchall():
        position = 0
        when = ""
        if date_column:
            when = str(row[position])
            position += 1
        document = ""
        if document_column:
            document = str(row[position])
            position += 1
        debit = _amount(row[position])
        credit = _amount(row[position + 1])
        running += debit - credit
        lines.append(
            statements.StatementLine(
                date=when, document=document, debit=debit, credit=credit, balance=running
            )
        )
    if not lines:
        raise StatementRouteError("الجدول فاضي — مفيش حركات في كشف الحساب.")
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    stamp = (moment or datetime.now().astimezone()).strftime("%Y-%m-%d")
    report = statements.customer_statement(
        customers=(
            statements.CustomerStatement(
                customer_ar=customer_ar,
                customer_en=customer_ar,
                opening=Decimal(0),
                closing=running,
                lines=tuple(lines),
            ),
        ),
        ref=_provenance(connection, view, target),
        root=target.parent,
        stamp=stamp,
    )
    return write_report(report, target)
