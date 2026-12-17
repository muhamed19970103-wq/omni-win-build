"""DF-100 مرحلة (١): مسار التقارير بيقرا الـPDF من غير PyMuPDF.

PyMuPDF تحت AGPL-3.0، ومنتج مغلق مايصحّش يشيلها. المرحلة الأولى هي الجزء اللي
بيولّد التقرير ويقراه تاني عشان يبني الفهرس: عدد الصفحات ونص كل صفحة. البديل
`pypdf` (BSD) في `src/omni/reporting/pdf_reader.py`.

الاختبار بيقيس حاجتين: إن الملفين مبقاش فيهم أي استيراد لـPyMuPDF، وإن القارئ
الجديد بيقرا PDF حقيقي (٢ صفحات) ويرجّع النص اللي فيه فعلًا.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.reporting import pdf as pdf_module
from omni.reporting import pdf_arabic
from omni.reporting.pdf_reader import page_count, page_texts

ROOT = Path(__file__).resolve().parents[1]


def _two_page_pdf(path: Path) -> Path:
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415 - reportlab بيدخل عند الحاجة
    from reportlab.pdfgen import canvas  # noqa: PLC0415 - reportlab بيدخل عند الحاجة

    sheet = canvas.Canvas(str(path), pagesize=A4)
    for line in ("first page text", "second page text"):
        sheet.drawString(72, 720, line)
        sheet.showPage()
    sheet.save()
    return path


@pytest.mark.parametrize("module", [pdf_module, pdf_arabic])
def test_the_reporting_modules_do_not_import_pymupdf(module: object) -> None:
    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "pymupdf" not in source, f"{Path(module.__file__).name} لسه بيستخدم PyMuPDF"
    assert "import fitz" not in source


def test_the_reader_counts_and_reads_real_pages(tmp_path: Path) -> None:
    document = _two_page_pdf(tmp_path / "two.pdf")
    assert page_count(document) == 2
    texts = page_texts(document)
    assert len(texts) == 2
    assert "first page text" in texts[0]
    assert "second page text" in texts[1]


def test_a_file_that_is_not_a_pdf_says_so(tmp_path: Path) -> None:
    broken = tmp_path / "not.pdf"
    broken.write_text("مش PDF", encoding="utf-8")
    with pytest.raises(ValueError, match="مش PDF"):
        page_count(broken)
