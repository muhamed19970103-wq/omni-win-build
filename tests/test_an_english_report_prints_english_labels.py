"""تقرير إنجليزي بيطبع عناوينه إنجليزي — والاسم اللي في الموديل عربي ما بيطلعش مكانه.

DF-204 (١٢ ديسمبر ٢٠٢٦): الخلايا النصية كانت بتتطبع بـ`str(cell)` في اللغتين، فكشف
الحساب الإنجليزي كان بيطلع فيه «الإجمالي» واسم الحساب العربي. الخلية النصية بقت
`TextCell(عربي, إنجليزي)` والمصدّرين بيختاروا اللغة.
"""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

import pytest

from omni.reporting import html, statements, word, xlsx
from omni.reporting.provenance import ProvenanceRef, file_sha256

ARABIC = re.compile(r"[\u0600-\u06FF]+")


def _report(tmp_path: Path):
    source = tmp_path / "ledger.csv"
    source.write_text("code,name,debit,credit\n100,Cash,10,0\n", encoding="utf-8")
    reference = ProvenanceRef(
        source_id="ledger",
        path="ledger.csv",
        sha256=file_sha256(source),
        quote="ledger",
        anchor="ledger",
        title="الدفتر",
        title_en="Ledger",
    )
    accounts = (
        statements.AccountLine(
            code="100",
            name_ar="النقدية",
            name_en="Cash",
            debit=Decimal("100.00"),
            credit=Decimal("0"),
            balance=Decimal("100.00"),
        ),
        statements.AccountLine(
            code="200",
            name_ar="الموردون",
            name_en="Suppliers",
            debit=Decimal("0"),
            credit=Decimal("100.00"),
            balance=Decimal("-100.00"),
        ),
    )
    return statements.trial_balance(
        accounts=accounts,
        debit_total=Decimal("100"),
        credit_total=Decimal("100"),
        balance_total=Decimal("0"),
        ref=reference,
        root=tmp_path,
    )


def test_the_english_page_carries_the_english_labels(tmp_path: Path) -> None:
    page = html.to_html(_report(tmp_path), lang="en")
    assert "Cash" in page and "Suppliers" in page, "أسماء الحسابات الإنجليزية مش في الصفحة"
    assert "Total" in page, "سطر الإجمالي مش إنجليزي"
    assert "النقدية" not in page, "اسم الحساب العربي طلع في صفحة إنجليزية"
    assert "الإجمالي" not in page, "«الإجمالي» طلعت في صفحة إنجليزية"
    # العملة في الإنجليزي كود ISO: «pounds» في تقرير مصري بتتقرا جنيه إسترليني.
    assert "EGP" in page, "العملة الإنجليزية مش بالكود"
    assert "جنيه" not in page, "«جنيه» طلعت في صفحة إنجليزية"
    assert "Ledger" in page, "عنوان المصدر الإنجليزي مش في الصفحة"
    # الصفحة الإنجليزية مالهاش حرف عربي واحد: العنوان، الأسماء، العملة، الملحق.
    assert ARABIC.findall(page) == [], f"حروف عربية في صفحة إنجليزية: {ARABIC.findall(page)[:8]}"


def test_the_arabic_page_keeps_its_arabic(tmp_path: Path) -> None:
    page = html.to_html(_report(tmp_path), lang="ar")
    assert "النقدية" in page and "الإجمالي" in page
    assert "جنيه" in page, "العملة العربية اختفت من الصفحة العربية"
    assert "Cash" not in page and "EGP" not in page


def test_the_same_labels_travel_into_word_and_excel(tmp_path: Path) -> None:
    from docx import Document  # noqa: PLC0415
    from openpyxl import load_workbook  # noqa: PLC0415

    report = _report(tmp_path)
    document = Document(word.to_docx(report, tmp_path / "en.docx", lang="en"))
    text = "\n".join(cell.text for table in document.tables for row in table.rows for cell in row.cells)
    assert "Cash" in text and "النقدية" not in text, "Word الإنجليزي فيه اسم عربي"

    workbook = load_workbook(xlsx.to_xlsx(report, tmp_path / "en.xlsx", lang="en"))
    values = [
        str(cell.value)
        for sheet in workbook.worksheets
        for row in sheet.iter_rows()
        for cell in row
        if isinstance(cell.value, str)
    ]
    joined = "\n".join(values)
    assert "Cash" in joined and "النقدية" not in joined, "Excel الإنجليزي فيه اسم عربي"
