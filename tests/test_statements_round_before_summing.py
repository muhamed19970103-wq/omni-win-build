"""المطبوع في التقارير لازم يجمع للمطبوع (DF-131).

القيم كانت بتتقرّب وقت الطباعة (قرشين) والمجاميع بتتحسب من القيم الخام،
فصفوف مجموعها 0.03 بيطلع إجماليها المطبوع 0.02. دلوقتي التقريب بيحصل مرة
واحدة قبل الجمع، والمجاميع بتتحسب من نفس الأرقام اللي القارئ بيشوفها.
"""

from __future__ import annotations

import hashlib
from decimal import Decimal
from pathlib import Path

import pytest

from omni.reporting import statements
from omni.reporting.provenance import ProvenanceRef


@pytest.fixture
def ref(tmp_path: Path) -> ProvenanceRef:
    """مصدر حقيقي على القرص ببصمته، لأن التقرير بيرفض رقم من غير مصدر."""
    source = tmp_path / "tb.xlsx"
    source.write_bytes(b"trial balance source")
    return ProvenanceRef(
        source_id="tb",
        path="tb.xlsx",
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        title="ميزان المراجعة",
    )


def _printed(report: statements.Report, row_label: str) -> list[Decimal]:
    """قيم صف واحد زي ما هي متطبوعة فعلًا."""
    for section in report.sections:
        for block in section.blocks:
            rows = getattr(block, "rows", ())
            for row in rows:
                if any(getattr(cell, "label_ar", "") == row_label for cell in row):
                    return [
                        cell.value for cell in row if isinstance(cell, statements.engine.NumberCell)
                    ]
    raise AssertionError(f"الصف {row_label} مش موجود في التقرير")


def test_the_printed_rows_of_a_trial_balance_add_up_to_the_printed_total(
    ref: ProvenanceRef, tmp_path: Path
) -> None:
    """٣ صفوف كل واحد 0.005: المطبوع 0.01 لكل صف، والإجمالي المطبوع لازم يبقى 0.03."""
    accounts = [
        statements.AccountLine(
            f"100{i}",
            f"حساب {i}",
            f"Account {i}",
            Decimal("0.005"),
            Decimal("0.00"),
            Decimal("0.005"),
        )
        for i in range(1, 4)
    ]
    report = statements.trial_balance(
        accounts=accounts,
        debit_total=Decimal("0.015"),
        credit_total=Decimal("0.00"),
        balance_total=Decimal("0.015"),
        ref=ref,
        root=tmp_path,
        unbalanced_ar="فرق تقريب مفتوح",
    )
    printed_rows = [_printed(report, f"100{i} مدين")[0] for i in range(1, 4)]
    printed_total = _printed(report, "إجمالي المدين")[0]
    assert printed_rows == [Decimal("0.01")] * 3, printed_rows
    assert sum(printed_rows) == printed_total, (printed_rows, printed_total)


def test_the_printed_movements_of_a_customer_statement_add_up_to_the_closing(
    ref: ProvenanceRef, tmp_path: Path
) -> None:
    """نفس القاعدة في كشف العميل: الافتتاحي + الحركات المطبوعة = الختامي المطبوع."""
    lines = tuple(
        statements.StatementLine(
            date=f"2026-12-0{i}",
            document=f"INV-{i}",
            debit=Decimal("0.005"),
            credit=Decimal("0.00"),
            balance=Decimal("0.005") * i,
        )
        for i in range(1, 4)
    )
    customer = statements.CustomerStatement(
        customer_ar="عميل تجريبي",
        customer_en="Test customer",
        opening=Decimal("0.00"),
        closing=Decimal("0.015"),
        lines=lines,
    )
    report = statements.customer_statement(customers=[customer], ref=ref, root=tmp_path)
    printed_movements = sum(
        _printed(report, f"عميل تجريبي 2026-12-0{i} INV-{i} مدين")[0] for i in range(1, 4)
    )
    printed_closing = _printed(report, "عميل تجريبي ختامي")[0]
    assert printed_movements == printed_closing, (printed_movements, printed_closing)
