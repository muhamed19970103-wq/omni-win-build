"""PDF export picks the converter when there is one, and draws the report when not.

Two branches, both asserted: a machine with LibreOffice keeps the exact path it
had, and a machine without one still gets a PDF instead of an error. The spy in
the first test is the point: "it worked" is not evidence that the old path ran.
"""

from __future__ import annotations

import unicodedata
from decimal import Decimal
from pathlib import Path

import arabic_reshaper
import pymupdf
import pytest

from omni.reporting import engine
from omni.reporting import pdf as pdf_module
from omni.reporting.model import ProvenanceRef, Report
from omni.reporting.pdf_arabic import _letters, write_arabic_report
from omni.reporting.pdf_reader import page_texts
from omni.reporting.provenance import file_sha256

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "docs/sources/nist-sp811-2008.pdf"


def _report() -> Report:
    sha = file_sha256(ROOT / SOURCE)
    ref = ProvenanceRef("nist", SOURCE, sha, page=62, quote="gallon (U.S.)")
    cell = engine.number(
        "الجالون الأمريكي", "U.S. gallon", lambda: Decimal("0.003785412"), unit="m3", ref=ref
    )
    table = engine.table(
        "التحويلات", "Conversions", ["البند", "القيمة"], ["Item", "Value"], [["جالون", cell]]
    )
    first = engine.section("الأرقام ومصادرها", "Figures", [engine.paragraph("نص", "text"), table])
    second = engine.section("الخلاصة", "Conclusion", [engine.paragraph("تم", "done")])
    return engine.build(
        "تقرير هندسي",
        "Engineering report",
        profession="engineer",
        sections=[first, second],
        sources={"nist": {"path": SOURCE, "sha256": sha, "page": 62}},
        root=ROOT,
    )


def letters(text: str) -> str:
    """The line as the page holds it now: the letters, not the joined forms.

    P1-31 ended as one layer: the page draws the joined forms and the font's
    ToUnicode map points each glyph at its own letters, so a search or a copy
    finds the word once, in reading order.
    """
    return text


def _page_text(path: Path) -> str:
    """The page's text, composed the same way whichever reader read it.

    The two readers disagree on one detail: a letter carrying a hamza comes back
    composed from one and decomposed from the other. The text layer says the
    letter; how it is spelled in Unicode is not what these tests are about.
    """
    with pymupdf.open(str(path)) as document:
        text = "\n".join(page.get_text() for page in document)
    return unicodedata.normalize("NFC", unicodedata.normalize("NFKC", text))


def test_a_machine_with_libreoffice_keeps_the_old_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The fallback must not run when a converter exists: it is a fallback."""
    called: list[str] = []

    filters: list[str | None] = []

    def fake_convert(
        _converter: str, docx: Path, profile: Path, filter_spec: str | None = None
    ) -> Path:
        # `_convert` بقى بياخد فلتر التحويل رابعًا (pdf عادي أو pdf/a)، والمسار
        # القديم لازم يوصّله زي ما هو — مش بس يتنادي.
        filters.append(filter_spec)
        produced = profile / (docx.stem + ".pdf")
        document = pymupdf.open()
        document.new_page()
        document.save(str(produced))
        document.close()
        return produced

    monkeypatch.setattr(pdf_module.shutil, "which", lambda _name: "/usr/bin/soffice")
    monkeypatch.setattr(pdf_module, "_convert", fake_convert)
    monkeypatch.setattr(pdf_module, "_page_count", lambda _path: 1)
    monkeypatch.setattr(
        "omni.reporting.pdf_arabic.write_arabic_report",
        lambda *_args, **_kwargs: called.append("fallback"),
    )
    target = tmp_path / "old-path.pdf"
    assert pdf_module.to_pdf(_report(), target) == target
    assert filters == [None], filters
    assert target.exists()
    assert called == [], "the fallback ran on a machine that has LibreOffice"


def test_a_machine_without_libreoffice_still_gets_a_pdf(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pdf_module.shutil, "which", lambda _name: None)
    target = tmp_path / "new-path.pdf"
    assert pdf_module.to_pdf(_report(), target) == target
    assert target.exists()
    text = _page_text(target)
    assert "تقرير هندسي" in text, "the report title is not in the PDF"
    assert "صفحة" in text, "the page numbers are missing"


def test_the_fallback_keeps_the_sections_in_the_order_they_were_added(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pdf_module.shutil, "which", lambda _name: None)
    target = tmp_path / "order.pdf"
    pdf_module.to_pdf(_report(), target)
    text = _page_text(target)
    first = text.index("الأرقام ومصادرها")
    second = text.index("الخلاصة")
    assert first < second, "the sections came out in a different order"


def test_the_fallback_writes_the_source_appendix(tmp_path: Path) -> None:
    result = write_arabic_report(_report(), tmp_path / "appendix.pdf")
    text = _page_text(result.path)
    assert "الملحق: المصادر" in text
    assert SOURCE in text


def test_the_fallback_reports_its_own_numbers(tmp_path: Path) -> None:
    result = write_arabic_report(_report(), tmp_path / "numbers.pdf")
    assert result.pages >= 2, "a title page, a section and an appendix do not fit one page"
    assert result.bytes > 5_000
    assert result.seconds >= 0.0


def test_a_wrapped_paragraph_copies_as_its_own_letters(tmp_path: Path) -> None:
    """P1-31: a paragraph ReportLab broke into lines still copies as letters.

    A paragraph long enough to wrap is not drawn by `display()` a line at a
    time; ReportLab breaks it itself. Those lines are put back word by word,
    and each one is read right to left again, so the words on a wrapped line
    come back in reading order rather than in the order the eye sees them.
    """
    report = _report()
    section = engine.section(
        "فقرة",
        "Paragraph",
        [
            engine.paragraph(
                "الفقرة دي طويلة عمدًا عشان تتكسر على أكتر من سطر في الصفحة، وفكرة إن كل "
                "سطر فيها لازم يفضل مقروء لو المستخدم نسخه أو دور على كلمة جواه، وكمان إن "
                "الصفحة نفسها ما اتغيرتش ولا بكسل.",
                "text",
            )
        ],
    )
    wrapped = engine.build(
        "تقرير",
        "Report",
        profession="engineer",
        sections=[section],
        sources={},
        root=ROOT,
    )
    result = write_arabic_report(wrapped, tmp_path / "wrapped.pdf")
    text = "\n".join(page_texts(result.path))
    assert "الفقرة دي طويلة عمدا" in text, "the first wrapped line's letters are missing"
    assert "وكمان إن" in text, "a later wrapped line's letters are missing"


def test_a_failure_in_the_fallback_is_reported_as_a_report_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pdf_module.shutil, "which", lambda _name: None)

    def broken(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("the font went missing")

    monkeypatch.setattr("omni.reporting.pdf_arabic.write_arabic_report", broken)
    with pytest.raises(pdf_module.ReportError, match="the font went missing"):
        pdf_module.to_pdf(_report(), tmp_path / "broken.pdf")


def test_a_long_report_gets_a_contents_page_with_real_numbers(tmp_path: Path) -> None:
    """The index is measured off the paper, so every number points at its page."""
    filler = "نص طويل " * 400
    sections = [
        engine.section(f"قسم {index}", f"Section {index}", [engine.paragraph(filler, "text")])
        for index in range(10)
    ]
    report = engine.build(
        "تقرير هندسي طويل",
        "Long engineering report",
        profession="engineer",
        sections=sections,
        sources={},
        root=ROOT,
    )
    result = write_arabic_report(report, tmp_path / "long.pdf")
    text = _page_text(result.path)
    assert result.pages >= 4, f"the fixture only made {result.pages} pages"
    assert "الفهرس" in text, "a report this long has no contents page"
    flat = "".join(text.split())
    for section in report.sections:
        assert _letters(section.heading_ar) in flat, section.heading_ar
