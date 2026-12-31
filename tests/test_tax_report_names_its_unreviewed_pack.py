"""تقرير ضريبي مبني من نتيجة حزمة قواعد: اللافتة بتسمّي الحزمة، مرة واحدة، في التلات صيغ.

DF-23 (١١ ديسمبر ٢٠٢٦) قال إن الميكانيزم موجود ومتست في المحرك، ومفيش باني تقارير
بيوصّله — فالورق مابيسمّيش حزمة. الشرط اللي البند حدده للقفل: تست على **التقرير
كامله** مش على المحرك لوحده. ده هو.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from docx import Document
from openpyxl import load_workbook

from omni.fiscal.taxcase import compute_case
from omni.reporting import html, tax_report, word, xlsx
from omni.rules.approval import NOT_APPROVED_AR, PACKS_AR

INPUTS = {"amount": "10000", "day": "2026-06-01"}


def _built(tmp_path: Path) -> tuple[Any, Any]:
    outcome = compute_case("wht_services", INPUTS)
    built = tax_report.build_tax_report(
        outcome, INPUTS, out=tmp_path / "tax.docx", root=Path(__file__).resolve().parents[1]
    )
    return outcome, built


def _docx_text(report, tmp_path: Path) -> str:
    document = Document(word.to_docx(report, tmp_path / "report.docx"))
    body = "\n".join(paragraph.text for paragraph in document.paragraphs)
    cells = "\n".join(
        cell.text for table in document.tables for row in table.rows for cell in row.cells
    )
    return body + "\n" + cells


def _xlsx_text(report, tmp_path: Path) -> str:
    workbook = load_workbook(xlsx.to_xlsx(report, tmp_path / "report.xlsx"))
    return "\n".join(
        str(cell.value)
        for sheet in workbook.worksheets
        for row in sheet.iter_rows()
        for cell in row
        if isinstance(cell.value, str)
    )


def test_the_pack_is_named_once_in_html_word_and_excel(tmp_path: Path) -> None:
    outcome, built = _built(tmp_path)
    assert not outcome.pack_approved, "الحزمة المنشورة بقت معتمدة — الفرضية اتغيّرت"
    sentence = NOT_APPROVED_AR + PACKS_AR + outcome.pack
    page = html.to_html(built.report)
    assert page.count(sentence) == 1, f"HTML: اللافتة اتكررت أو غابت ({page.count(sentence)})"
    assert outcome.pack in page, "HTML: اللافتة مش بتسمّي الحزمة"
    assert _docx_text(built.report, tmp_path).count(sentence) == 1, "Word: اللافتة مش مرة واحدة"
    assert _xlsx_text(built.report, tmp_path).count(sentence) == 1, "Excel: اللافتة مش مرة واحدة"


def test_a_signed_pack_leaves_no_banner_on_any_of_the_three(tmp_path: Path) -> None:
    outcome, _built_unsigned = _built(tmp_path)
    signed = replace(outcome, pack_approved=True)
    built_signed = tax_report.build_tax_report(
        signed, INPUTS, out=tmp_path / "signed.docx", root=Path(__file__).resolve().parents[1]
    )
    assert built_signed.report.approval_flag == "", "حزمة موقّعة ومعاها لافتة «غير معتمد»"
    assert NOT_APPROVED_AR not in html.to_html(built_signed.report)
    assert NOT_APPROVED_AR not in _docx_text(built_signed.report, tmp_path)
    assert NOT_APPROVED_AR not in _xlsx_text(built_signed.report, tmp_path)
