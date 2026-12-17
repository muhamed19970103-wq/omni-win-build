"""العريض العربي لازم يتعلّم بـ`w:bCs` كمان، مش `w:b` لوحده.

رن `50041734073`: الـPDF المصدَّر على ويندوز طلّع «ققسم» بدل «قسم» و«ملحقق المصادر»
بدل «ملحق المصادر» — الحروف مضاعفة. الـdocx كان فيه `<w:b/>` بس من غير `<w:bCs/>`،
و`w:bCs` هي علامة العريض للنص العربي (complex script) في OOXML. من غيرها LibreOffice
على ويندوز بيرسم العريض مرتين (bold صناعي) وكل نسخة بتاخد نفس الـToUnicode.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from docx import Document

from omni.reporting import engine
from omni.reporting import word as word_module
from omni.reporting.provenance import ProvenanceRef, file_sha256

SOURCE = Path("docs/sources/nist-sp811-2008.pdf")


def _report() -> object:
    ref = ProvenanceRef(
        source_id="nist-sp811",
        path=str(SOURCE),
        sha256=file_sha256(SOURCE),
        page=62,
        quote="1 gallon (US liquid) = 3.785 412 E-03 m3",
    )
    figure = engine.number(
        "الجالون الأمريكي", "US gallon", lambda: Decimal("0.003785412"), unit="m3", ref=ref
    )
    table = engine.table(
        "تحويلات",
        "conversions",
        ["البند", "القيمة"],
        ["Item", "Value"],
        [["الجالون الأمريكي", figure]],
    )
    return engine.build(
        "تقرير المليون",
        "million report",
        profession="accountant",
        sections=[engine.section("قسم", "section", [table])],
        sources={"nist-sp811": {"path": str(SOURCE), "sha256": ref.sha256, "page": 62}},
        root=".",
    )


def test_a_bold_arabic_heading_carries_the_complex_script_bold(tmp_path: Path) -> None:
    path = word_module.to_docx(_report(), tmp_path / "report.docx", lang="ar")
    document = Document(str(path))
    heading = next(p for p in document.paragraphs if p.text.strip() == "تقرير المليون")
    run = heading.runs[0]
    xml = run._element.xml
    assert "<w:b/>" in xml, xml
    assert "w:bCs" in xml, xml


def test_a_plain_arabic_line_is_not_marked_bold(tmp_path: Path) -> None:
    path = word_module.to_docx(_report(), tmp_path / "report.docx", lang="ar")
    document = Document(str(path))
    plain = [p for p in document.paragraphs if p.text.strip() and p.runs and not p.runs[0].bold]
    assert plain, "no non-bold paragraph to check"
    for paragraph in plain:
        assert "w:bCs" not in paragraph.runs[0]._element.xml, paragraph.text
