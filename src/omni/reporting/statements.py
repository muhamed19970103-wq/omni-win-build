"""ميزان المراجعة وكشف حساب العميل: تقريرين بيتقراوا أكتر من أي تقرير تاني.

الرقم بيتحسب بره طبقة التقارير، زي كل التقارير هنا. المكان ده بياخد الأرقام
جاهزة (``Decimal``) ومعاها مصدرها، وبيتحقق منها قبل ما يطبع، وبيوقف برسالة
بتقول الصف اللي فيه المشكلة لو مش مطابقة:

* **ميزان المراجعة**: رصيد كل حساب = مدين − دائن، والمجاميع = مجموع الصفوف،
  والميزان اللي مش متوازن مبيتطبعش من غير تفسير من اللي عمله، لأن ميزان مش
  متوازن بيتطبع ساكت معناه إن حد هيبني عليه شغل غلط.
* **كشف الحساب**: كل رصيد تراكمي = اللي قبله + مدين − دائن، وآخر سطر = الرصيد
  الختامي، وأول حركة = الرصيد الافتتاحي + حركتها.

التحقق ده مش حساب: الأرقام اللي بتتطبع هي أرقام اللي عمل التقرير، والقاعدة
بس بتقارنها. والسالبة بتتطبع بين قوسين زي باقي التقارير.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Final

from omni.reporting import engine
from omni.reporting.model import Paragraph, Report, ReportError, Section, Table, TextCell
from omni.reporting.provenance import ProvenanceRef

__all__ = [
    "AccountLine",
    "CustomerStatement",
    "StatementLine",
    "customer_statement",
    "trial_balance",
]

#: الوحدة اللي أرقام التقارير دي بتتكتب بيها، واللي بتخلي القوسين يشتغلوا.
CURRENCY = "جنيه"

#: العملة في النسخة الإنجليزية بتتكتب بالكود (`EGP`)، مش بكلمة: «pounds» في تقرير
#: مصري بتتقرا جنيه إسترليني. القرار ده للمالك (٣١ ديسمبر ٢٠٢٦، DF-204)، والكود
#: اللي جاي أصلًا لاتيني بيمرّ زي ما هو.
CURRENCY_EN: Final[dict[str, str]] = {
    "جنيه": "EGP",
    "دولار": "USD",
    "يورو": "EUR",
    "ريال": "SAR",
    "درهم": "AED",
}


def english_currency(currency: str) -> str:
    """The English form of a currency name: its code, or the name it came with."""
    name = currency.strip()
    return CURRENCY_EN.get(name, name)


@dataclass(frozen=True)
class AccountLine:
    """حساب واحد في ميزان المراجعة، بأرقامه كما جت من الدفتر."""

    code: str
    name_ar: str
    name_en: str
    debit: Decimal
    credit: Decimal
    balance: Decimal
    #: عملة الحساب لو مختلفة عن عملة التقرير. فاضية = عملة التقرير.
    currency: str = ""


@dataclass(frozen=True)
class StatementLine:
    """حركة واحدة في كشف الحساب، والرصيد بعدها كما حسبها اللي عمل التقرير."""

    date: str
    document: str
    debit: Decimal
    credit: Decimal
    balance: Decimal


@dataclass(frozen=True)
class CustomerStatement:
    """كشف حساب عميل واحد: الافتتاحي، حركاته، والختامي."""

    customer_ar: str
    customer_en: str
    opening: Decimal
    closing: Decimal
    lines: tuple[StatementLine, ...]


def _sources(ref: ProvenanceRef) -> dict[str, dict[str, Any]]:
    """المصدر الواحد اللي التقرير بيقوله: ملف على القرص ببصمته."""
    return {
        ref.source_id: {
            "path": ref.path,
            "sha256": ref.sha256,
            "page": ref.page,
            "title": ref.title,
            "title_en": ref.title_en,
        }
    }


def _money(
    label_ar: str,
    label_en: str,
    value: Decimal,
    ref: ProvenanceRef,
    currency: str = CURRENCY,
) -> Any:
    """خانة فلوس: القيمة زي ما جت، ومصدرها معاها، والعملة في ترويسة العمود.

    «جنيه» كانت في كل خلية، وده اللي كان بيكسّر صفوف الميزان على تلات صفحات
    والقارئ بيقراها خمسين مرة بدل الأرقام. العملة بقت في الترويسة مرة واحدة.
    """
    del currency  # العملة بتتكتب في ترويسة العمود
    return engine.number(label_ar, label_en, lambda: value, unit="", ref=ref, places=2)


_CENT = Decimal("0.01")


def _q(value: Decimal) -> Decimal:
    """القيمة اللي بتتطبع فعلًا: قرشين، نص القرش لفوق.

    التقريب بيحصل **مرة واحدة قبل** الجمع والطباعة، عشان مجموع الصفوف اللي
    القارئ بيشوفها يساوي الإجمالي اللي بيشوفه (DF-131). من غير كده 0.005 +
    0.005 بتتطبع 0.01 + 0.01 = 0.02 وإجماليها المطبوع 0.01.
    """
    return value.quantize(_CENT, rounding=ROUND_HALF_UP)


def _rounded_line(line: AccountLine) -> AccountLine:
    """صف الميزان بأرقام القرشين، والرصيد متحسوب من المدين والدائن المقرّبين."""
    debit = _q(line.debit)
    credit = _q(line.credit)
    return AccountLine(
        code=line.code,
        name_ar=line.name_ar,
        name_en=line.name_en,
        currency=line.currency,
        debit=debit,
        credit=credit,
        balance=debit - credit,
    )


def _rounded_customer(customer: CustomerStatement) -> CustomerStatement:
    """كشف العميل بأرقام القرشين، والرصيد التراكمي متحسوب من الحركات المقرّبة."""
    running = _q(customer.opening)
    lines: list[StatementLine] = []
    for line in customer.lines:
        debit = _q(line.debit)
        credit = _q(line.credit)
        running = running + debit - credit
        lines.append(
            StatementLine(
                date=line.date,
                document=line.document,
                debit=debit,
                credit=credit,
                balance=running,
            )
        )
    return CustomerStatement(
        customer_ar=customer.customer_ar,
        customer_en=customer.customer_en,
        opening=_q(customer.opening),
        closing=running,
        lines=tuple(lines),
    )


def _check_trial_balance(
    accounts: Sequence[AccountLine],
    debit_total: Decimal,
    credit_total: Decimal,
    balance_total: Decimal,
    unbalanced_ar: str,
) -> None:
    """الميزان مطابق للي بيقوله عن نفسه؟ وإلا مفيش تقرير."""
    for line in accounts:
        if line.balance != line.debit - line.credit:
            raise ReportError(
                f"{line.code} {line.name_ar}: الرصيد {line.balance} مش مدين − دائن"
                f" ({line.debit} − {line.credit})"
            )
    if sum((line.debit for line in accounts), Decimal(0)) != debit_total:
        raise ReportError("إجمالي المدين اللي اتقال مش مجموع المدين في الصفوف")
    if sum((line.credit for line in accounts), Decimal(0)) != credit_total:
        raise ReportError("إجمالي الدائن اللي اتقال مش مجموع الدائن في الصفوف")
    if sum((line.balance for line in accounts), Decimal(0)) != balance_total:
        raise ReportError("إجمالي الأرصدة اللي اتقال مش مجموع الأرصدة في الصفوف")
    if debit_total != credit_total and not unbalanced_ar:
        raise ReportError(
            f"الميزان مش متوازن: مدين {debit_total} ودائن {credit_total}."
            " لازم تفسير من اللي عمل التقرير قبل ما يتطبع"
        )


def trial_balance(
    *,
    accounts: Sequence[AccountLine],
    debit_total: Decimal,
    credit_total: Decimal,
    balance_total: Decimal,
    ref: ProvenanceRef,
    root: str | Path = ".",
    client_ar: str = "",
    client_en: str = "",
    stamp: str = "",
    as_of_ar: str = "",
    as_of_en: str = "",
    currency: str = CURRENCY,
    note_ar: str = "",
    note_en: str = "",
    unbalanced_ar: str = "",
    unbalanced_en: str = "",
) -> Report:
    """ميزان مراجعة جاهز للطبع: حساب لكل صف، والمجاميع تحتهم."""
    _check_trial_balance(accounts, debit_total, credit_total, balance_total, unbalanced_ar)
    # التقريب مرة واحدة قبل الطباعة والجمع: المطبوع لازم يجمع للمطبوع (DF-131).
    accounts = tuple(_rounded_line(line) for line in accounts)
    debit_total = sum((line.debit for line in accounts), Decimal(0))
    credit_total = sum((line.credit for line in accounts), Decimal(0))
    balance_total = sum((line.balance for line in accounts), Decimal(0))
    _check_trial_balance(accounts, debit_total, credit_total, balance_total, unbalanced_ar)
    # عملات مختلطة: عمود «العملة» بيظهر، وكل عملة ليها إجماليها. الجمع بين
    # جنيه ودولار في رقم واحد رقم غلط في تقرير بيتقدم لعميل، فمفيش جمع كلي.
    currencies = [line.currency or currency for line in accounts]
    mixed = len(set(currencies)) > 1
    suffix = "" if mixed else f" ({currency})"
    suffix_en = "" if mixed else f" ({english_currency(currency)})"

    def _row(line: AccountLine, label: str) -> list[Any]:
        """صف حساب واحد، أو صف إجمالي لما `label` تتبعت."""
        cells: list[Any] = [line.code, TextCell(line.name_ar, line.name_en)]
        if mixed:
            cells.append(line.currency or currency)
        cells.extend(
            (
                _money(f"{label} مدين", f"{label} debit", line.debit, ref, currency),
                _money(f"{label} دائن", f"{label} credit", line.credit, ref, currency),
                _money(
                    f"{label} رصيد مدين",
                    f"{label} debit balance",
                    line.balance if line.balance > 0 else Decimal(0),
                    ref,
                    currency,
                ),
                _money(
                    f"{label} رصيد دائن",
                    f"{label} credit balance",
                    -line.balance if line.balance < 0 else Decimal(0),
                    ref,
                    currency,
                ),
            )
        )
        return cells

    rows: list[list[Any]] = [_row(line, line.code) for line in accounts]
    if mixed:
        # سطر إجمالي لكل عملة على حدة — مفيش سطر بيجمع عملتين.
        for name in sorted(set(currencies)):
            group = [line for line in accounts if (line.currency or currency) == name]
            rows.append(
                [
                    "",
                    TextCell(f"الإجمالي ({name})", f"Total ({english_currency(name)})"),
                    name,
                    _money(
                        f"إجمالي المدين {name}",
                        f"total debit {name}",
                        sum((line.debit for line in group), Decimal(0)),
                        ref,
                        currency,
                    ),
                    _money(
                        f"إجمالي الدائن {name}",
                        f"total credit {name}",
                        sum((line.credit for line in group), Decimal(0)),
                        ref,
                        currency,
                    ),
                    _money(
                        f"إجمالي رصيد مدين {name}",
                        f"total debit balance {name}",
                        sum((line.balance for line in group if line.balance > 0), Decimal(0)),
                        ref,
                        currency,
                    ),
                    _money(
                        f"إجمالي رصيد دائن {name}",
                        f"total credit balance {name}",
                        sum((-line.balance for line in group if line.balance < 0), Decimal(0)),
                        ref,
                        currency,
                    ),
                ]
            )
    else:
        debit_balances = sum((line.balance for line in accounts if line.balance > 0), Decimal(0))
        credit_balances = sum((-line.balance for line in accounts if line.balance < 0), Decimal(0))
        rows.append(
            [
                "",
                TextCell("الإجمالي", "Total"),
                _money("إجمالي المدين", "total debit", debit_total, ref, currency),
                _money("إجمالي الدائن", "total credit", credit_total, ref, currency),
                _money("إجمالي رصيد مدين", "total debit balances", debit_balances, ref, currency),
                _money("إجمالي رصيد دائن", "total credit balances", credit_balances, ref, currency),
            ]
        )
    blocks: list[Paragraph | Table] = []
    if mixed:
        mixed_note = "الجدول فيه أكتر من عملة: كل عملة ليها إجماليها، ومفيش جمع بين عملتين."
        mixed_en = (
            "More than one currency: each one has its own totals, and no total adds two currencies."
        )
        blocks.append(engine.paragraph(mixed_note, mixed_en))
    if note_ar or note_en:
        blocks.append(engine.paragraph(note_ar, note_en))
    # العنوان في ترويسة كل صفحة، فالقسم مش بيكرر نفس الكلمة: بيقول التاريخ،
    # والجدول بيقول اللي جواه.
    heading_ar = "أرصدة الحسابات" + (f" كما في {as_of_ar}" if as_of_ar else "")
    heading_en = "Account balances" + (f" as at {as_of_en}" if as_of_en else "")
    headers_ar = ["كود الحساب", "اسم الحساب"]
    headers_en = ["Account", "Name"]
    if mixed:
        headers_ar.append("العملة")
        headers_en.append("Currency")
    headers_ar.extend(
        [
            f"مدين{suffix}",
            f"دائن{suffix}",
            f"رصيد مدين{suffix}",
            f"رصيد دائن{suffix}",
        ]
    )
    headers_en.extend(
        [
            f"Debit{suffix_en}",
            f"Credit{suffix_en}",
            f"Debit balance{suffix_en}",
            f"Credit balance{suffix_en}",
        ]
    )
    blocks.append(
        engine.table(
            "أرصدة الحسابات المدينة والدائنة",
            "Debit and credit balances",
            headers_ar,
            headers_en,
            rows,
        )
    )
    if unbalanced_ar or unbalanced_en:
        blocks.append(engine.paragraph(unbalanced_ar, unbalanced_en))
    section = engine.section(heading_ar, heading_en, blocks)
    return engine.build(
        "ميزان المراجعة",
        "Trial balance",
        profession="accountant",
        sections=[section],
        sources=_sources(ref),
        root=root,
        client_ar=client_ar,
        client_en=client_en,
        stamp=stamp,
    )


def _check_statement(customer: CustomerStatement) -> None:
    """الرصيد التراكمي مطابق للحركات؟ وإلا مفيش كشف."""
    running = customer.opening
    for line in customer.lines:
        expected = running + line.debit - line.credit
        if line.balance != expected:
            raise ReportError(
                f"{customer.customer_ar} — {line.date} {line.document}:"
                f" الرصيد {line.balance} مش {running} + {line.debit} − {line.credit}"
            )
        running = line.balance
    if running != customer.closing:
        raise ReportError(
            f"{customer.customer_ar}: الرصيد الختامي {customer.closing} مش آخر رصيد {running}"
        )


def customer_statement(
    *,
    customers: Sequence[CustomerStatement],
    ref: ProvenanceRef,
    root: str | Path = ".",
    client_ar: str = "",
    client_en: str = "",
    stamp: str = "",
    currency: str = CURRENCY,
) -> Report:
    """كشف حساب لكل عميل، وكل عميل بيبدأ صفحة جديدة."""
    if not customers:
        raise ReportError("كشف الحساب محتاج عميل واحد على الأقل")
    sections: list[Section] = []
    for index, customer in enumerate(customers):
        _check_statement(customer)
        # نفس القاعدة: التقريب قبل الجمع، فالحركات المطبوعة تجمع للرصيد المطبوع.
        shown = _rounded_customer(customer)
        rows: list[list[Any]] = [
            [
                "",
                "رصيد افتتاحي",
                "",
                "",
                _money(f"{shown.customer_ar} افتتاحي", "opening", shown.opening, ref, currency),
            ]
        ]
        for line in shown.lines:
            label = f"{shown.customer_ar} {line.date} {line.document}"
            rows.append(
                [
                    line.date,
                    line.document,
                    _money(f"{label} مدين", "debit", line.debit, ref, currency),
                    _money(f"{label} دائن", "credit", line.credit, ref, currency),
                    _money(f"{label} رصيد", "balance", line.balance, ref, currency),
                ]
            )
        rows.append(
            [
                "",
                "الرصيد الختامي",
                "",
                "",
                _money(f"{shown.customer_ar} ختامي", "closing", shown.closing, ref, currency),
            ]
        )
        sections.append(
            engine.section(
                f"كشف حساب {customer.customer_ar}",
                f"Statement — {customer.customer_en}",
                [
                    engine.table(
                        "حركة الحساب",
                        "Account movements",
                        [
                            "التاريخ",
                            "المستند",
                            f"مدين ({currency})",
                            f"دائن ({currency})",
                            f"الرصيد ({currency})",
                        ],
                        [
                            "Date",
                            "Document",
                            f"Debit ({currency})",
                            f"Credit ({currency})",
                            f"Balance ({currency})",
                        ],
                        rows,
                    )
                ],
                break_before=index > 0,
            )
        )
    return engine.build(
        "كشوف حساب العملاء",
        "Customer statements",
        profession="accountant",
        sections=sections,
        sources=_sources(ref),
        root=root,
        client_ar=client_ar,
        client_en=client_en,
        stamp=stamp,
    )
