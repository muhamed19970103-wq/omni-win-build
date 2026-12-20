"""فيكسترا الفريق الحقيقية: الملفات اللي كشفت العيوب، ومربوطة بنصها الأصلي.

الملفات دي جاية من مراجعة الفريق (ReportLab وLibreOffice)، وبتتقارن بالنص اللي
مكتوب فيها بالحرف — مش بأي حاجة راجعة من القارئ. أي تغيير في القارئ بيكسر
واحد منهم = فشل.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.export.pdf_workbook import read_tables

FIXTURES = Path(__file__).resolve().parent / "corpus" / "pdf-fixtures"

SPACES = [
    ["Account Name", "Debit Amount", "Credit Amount"],
    ["Rent Expense", "5,000.00", "0.00"],
    ["Power Bill", "1,200.00", "0.00"],
    ["Cash Account", "0.00", "6,200.00"],
]
EN_DOC = SPACES
AR_DOC = [
    ["اسم الحساب", "مدين", "دائن"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["ض.ق.م المستحقة", "0.00", "10,032.40"],
    ["رأس المال", "0.00", "400,000.00"],
]
AR5 = [
    ["اسم الحساب", "مدين", "دائن"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["ض.ق.م المستحقة على الموردين", "0.00", "10,032.40"],
    ["", "0.00", "0.00"],
    ["رأس المال المدفوع", "0.00", "400,000.00"],
    ["المخزون", "210,500.00", "0.00"],
]
AR6 = [
    ["اسم الحساب", "مدين", "دائن"],
    ["ض.ق.م المستحقة على الموردين", "0.00", "10,032.40"],
    ["إجمالي 125,000.00", "125,000.00", "0.00"],
    ["النقدية بالصندوق الرئيسي للشركة", "250,000.00", "0.00"],
    ["رأس المال", "0.00", "400,000.00"],
]


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("spaces.pdf", SPACES),
        ("en_doc.pdf", EN_DOC),
        ("ar_doc.pdf", AR_DOC),
        ("ar5.pdf", AR5),
        ("ar6.pdf", AR6),
    ],
)
def test_the_teams_own_fixture_reads_its_own_text(name: str, expected: list[list[str]]) -> None:
    """الملف الحقيقي بيرجع نصه بالحرف، وعدد أعمدة الملف."""
    blocks = read_tables(FIXTURES / name)
    assert blocks, f"{name}: مفيش جداول"
    block = blocks[0]
    assert block.columns == len(expected[0]), f"{name}: {block.columns} عمود"
    got = [list(block.header), *[list(row) for row in block.rows]]
    assert got == expected, f"{name}: متوقع {expected} · فعلي {got}"
