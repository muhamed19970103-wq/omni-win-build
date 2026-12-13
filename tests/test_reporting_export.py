"""The exporters: live formulas, right-to-left layout, and a real PDF."""

from __future__ import annotations

import shutil
import unicodedata
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pymupdf
import pytest
from docx import Document
from openpyxl import load_workbook
from tests.xlsx_read import every_table_sheet, table_sheet_of

from omni.extract import ExtractOptions, extract_document
from omni.fiscal.taxcase import compute_case
from omni.reporting import engine, pdf, tax_report, word, xlsx
from omni.reporting.model import ReportError
from omni.reporting.provenance import ProvenanceRef, file_sha256

SOURCE = Path("docs/sources/nist-sp811-2008.pdf")


@pytest.fixture(scope="module")
def ref() -> ProvenanceRef:
    """A source that really exists, with its real hash."""
    return ProvenanceRef(
        source_id="nist-sp811",
        path=str(SOURCE),
        sha256=file_sha256(SOURCE),
        page=62,
        quote="1 gallon (US liquid) = 3.785 412 E-03 m3",
    )


@pytest.fixture(scope="module")
def report(ref: ProvenanceRef):
    """A two-figure report with one derived total."""
    first = engine.number(
        "الجالون الأمريكي", "US gallon", lambda: Decimal("0.003785412"), unit="m3", ref=ref
    )
    second = engine.number(
        "جالونان", "two gallons", lambda: Decimal("0.007570824"), unit="m3", ref=ref
    )
    total = engine.formula(
        "المجموع",
        "total",
        "{الجالون الأمريكي} + {جالونان}",
        dependencies=("الجالون الأمريكي", "جالونان"),
        unit="m3",
        ref=ref,
    )
    table = engine.table(
        "تحويلات",
        "conversions",
        ["البند", "القيمة"],
        ["Item", "Value"],
        [["الجالون الأمريكي", first], ["جالونان", second], ["المجموع", total]],
    )
    section = engine.section("الوحدات", "Units", [table])
    return engine.build(
        "تقرير اختبار",
        "test report",
        profession="engineer",
        sections=[section],
        sources={"nist-sp811": {"path": str(SOURCE), "sha256": ref.sha256, "page": 62}},
        root=".",
    )


def test_xlsx_writes_numbers_as_numbers(report, tmp_path: Path) -> None:
    path = xlsx.to_xlsx(report, tmp_path / "r.xlsx")
    sheet = table_sheet_of(path)
    values = [cell.value for row in sheet.iter_rows() for cell in row]
    assert 0.003785412 in values
    assert isinstance(values[values.index(0.003785412)], float)


def test_xlsx_keeps_the_formula_live(report, tmp_path: Path) -> None:
    path = xlsx.to_xlsx(report, tmp_path / "r.xlsx")
    sheet = table_sheet_of(path)
    formulas = [
        c.value
        for row in sheet.iter_rows()
        for c in row
        if isinstance(c.value, str) and c.value.startswith("=")
    ]
    assert len(formulas) == 1
    expression = formulas[0]
    assert "B" in expression
    assert "+" in expression
    assert "الجالون" not in expression


def test_xlsx_keeps_the_exact_decimal_text(report, tmp_path: Path) -> None:
    path = xlsx.to_xlsx(report, tmp_path / "r.xlsx")
    sheet = table_sheet_of(path)
    exact = [c.value for row in sheet.iter_rows(min_col=4, max_col=4) for c in row if c.value]
    assert "0.003785412" in exact


def test_xlsx_source_cell_links_to_the_page(report, tmp_path: Path) -> None:
    path = xlsx.to_xlsx(report, tmp_path / "r.xlsx")
    sheet = table_sheet_of(path)
    links = [
        c.hyperlink.target
        for row in sheet.iter_rows(min_col=5, max_col=5)
        for c in row
        if c.hyperlink
    ]
    assert links
    assert all(link.endswith("#page=62") for link in links)


def test_xlsx_refuses_a_formula_over_a_missing_dependency(ref, tmp_path: Path) -> None:
    total = engine.formula(
        "المجموع",
        "total",
        "{غير موجود}",
        dependencies=("غير موجود",),
        unit="m3",
        ref=ref,
    )
    table = engine.table("t", "t", ["البند", "القيمة"], ["Item", "Value"], [["المجموع", total]])
    section = engine.section("s", "s", [table])
    broken = engine.build(
        "t",
        "t",
        profession="engineer",
        sections=[section],
        sources={"nist-sp811": {"path": str(SOURCE), "sha256": ref.sha256, "page": 62}},
        root=".",
    )
    with pytest.raises(ReportError, match="not in the rows above"):
        xlsx.to_xlsx(broken, tmp_path / "bad.xlsx")


def test_docx_declares_right_to_left(report, tmp_path: Path) -> None:
    path = word.to_docx(report, tmp_path / "r.docx")
    document = Document(path)
    xml = document.element.xml
    assert "<w:bidi" in xml
    assert "w:rtl" in xml
    assert "bidiVisual" in xml


def test_docx_carries_the_numbers_and_their_sources(report, tmp_path: Path) -> None:
    path = word.to_docx(report, tmp_path / "r.docx")
    document = Document(path)
    text = "\n".join(p.text for p in document.paragraphs)
    cells = [
        cell.text.translate(str.maketrans("", "", "\u2066\u2069"))
        for table in document.tables
        for row in table.rows
        for cell in row.cells
    ]
    # الرقم في العرض بيتقصّر لست خانات عشرية مع حذف الأصفار الزايدة (قرار محمد)،
    # ووحدته معاه: «0.003785» لوحدها رقم بلا معنى، و«m3» هو اللي بيقول معناه.
    assert any(cell.startswith("0.003785") and "m3" in cell for cell in cells)
    # المعادلة مش بتتطبع كصيغة في ورقة العميل: القيمة مكانها، والقاعدة حاشية
    # تحت الجدول بنفس الأعمدة والصفوف.
    assert not [cell for cell in cells if cell.startswith("=")]
    assert any("B2 + B3" in paragraph for paragraph in text.splitlines())
    # القسم كله بيشاور على مصدر واحد، فعمود المصدر اتشال من الجدول (قرار
    # محمد): المصدر بيتكتب في ملحق المصادر وسطر القسم، مش متكرر في كل صف.
    assert not any("nist-sp811" in cell for cell in cells)
    assert "nist-sp811" in text
    # العنوان في الهيدر، مرة واحدة.
    assert "تقرير اختبار" in document.sections[0].header.paragraphs[0].text
    links = [r.target_ref for r in document.part.rels.values() if "hyperlink" in r.reltype]
    assert links
    assert all(link.endswith("#page=62") for link in links)


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed")
def test_pdf_is_a_real_pdf_with_arabic_text(report, tmp_path: Path) -> None:
    path = pdf.to_pdf(report, tmp_path / "r.pdf")
    assert path.read_bytes().startswith(b"%PDF")
    document = pymupdf.open(path)
    assert document.page_count >= 1
    text = "".join(page.get_text() for page in document)
    assert "nist-sp811" in text
    assert "0.003785" in text
    assert any("\u0600" <= char <= "\u06ff" for char in text)


def test_pdf_without_a_converter_is_drawn_here(report, tmp_path: Path, monkeypatch) -> None:
    """بلا LibreOffice: الـPDF بيتّرسم جوه البرنامج، مش بيرفض.

    القرار القديم كان «الزرار يظهر بس لما يكون فيه محوّل». p12-03 جاب كاتب عربي
    خالص (reportlab + تشكيل + bidi)، فالسطر اللي كان بيرفض بقى يرسم صفحة.
    """
    monkeypatch.setattr(pdf.shutil, "which", lambda _name: None)
    path = pdf.to_pdf(report, tmp_path / "r.pdf")

    assert path.read_bytes().startswith(b"%PDF")
    assert path.stat().st_size > 0


@pytest.mark.skipif(shutil.which("soffice") is None, reason="LibreOffice is not installed")
def test_the_exported_pdf_reads_back_with_its_arabic(report, tmp_path: Path) -> None:
    """The round trip the user actually makes: export, then open what was exported.

    A PDF that draws Arabic correctly but carries no usable text map is a
    document nobody can search, copy or read back - and the report is the one
    artefact that leaves the product. So the export is put back through the
    product's own extractor and the Arabic has to come out of it.
    """
    path = pdf.to_pdf(report, tmp_path / "round-trip.pdf")
    result = extract_document(path, ExtractOptions(ocr=False))
    cells = [cell for table in result.report.tables for row in table.cells for cell in row]
    values = [value.value for value in result.report.fields if value.value is not None]
    text = "\n".join(cells + [str(value) for value in values])
    assert any("\u0600" <= character <= "\u06ff" for character in text), (
        f"the exported PDF gave back no Arabic at all: {text[:400]!r}"
    )
    # The converter writes shaped Arabic in visual order, so what comes back is
    # the presentation forms of the word reversed - the letters are all there and
    # the order is the page's, not the sentence's. Measured here rather than
    # assumed: the same round trip gives 'يكيرملأ ا نولاجلا' for 'الجالون الأمريكي'.
    # A copy-paste out of the exported PDF is therefore reversed Arabic, which is
    # what every converter of this kind does; the text is present and searchable
    # by its letters, not by its word order.
    plain = unicodedata.normalize("NFKC", text)
    assert "الجالون" in plain or "نولاجلا" in plain, (
        f"the exported PDF lost the Arabic line items: {cells[:20]!r}"
    )


def test_a_tax_figure_carries_its_unit_into_word_and_excel(tmp_path: Path) -> None:
    """«3» بلا ٪ و«300.00» بلا EGP مش أرقام: اللي بياخد الورق مش عارف ٣ دي إيه.

    الشاشة وHTML بيطبعوا الوحدة من الأول؛ الورق والإكسل كانوا بيشيلوها، فتقارير
    بتتسلّم لعميل كان فيها رقم فلوس بلا عملة ونسبة بلا علامة.
    """
    outcome = compute_case("wht_services", {"amount": "10000", "day": "2026-06-01"})
    built = tax_report.build_tax_report(
        outcome,
        {"amount": "10000", "day": "2026-06-01"},
        out=tmp_path / "tax.docx",
        root=Path(__file__).resolve().parents[1],
    )
    document = Document(word.to_docx(built.report, tmp_path / "tax.docx"))
    cells = [
        cell.text.replace("\u2066", "").replace("\u2069", "")
        for table in document.tables
        for row in table.rows
        for cell in row.cells
    ]
    assert "300.00 EGP" in cells
    # النسبة بتتطبع بمُنسّق النسبة نفسه: «14.0%» مش «14 %».
    assert any(cell.endswith("%") for cell in cells), cells
    sheets = every_table_sheet(load_workbook(xlsx.to_xlsx(built.report, tmp_path / "tax.xlsx")))
    assert sheets, "the workbook has no table sheet"
    formats = [
        cell.number_format
        for sheet in sheets
        for row in sheet.iter_rows()
        for cell in row
        if cell.value is not None
    ]
    assert any('"EGP"' in number_format for number_format in formats)
    # النسبة بقت نسبة إكسل حقيقية (`0.00%`)، فعلامة % في الصيغة نفسها مش بين
    # علامتي تنصيص زي وحدة العملة.
    assert any("%" in number_format for number_format in formats)


def test_the_workbook_carries_who_it_is_for_and_the_day_it_speaks_about(
    report, tmp_path: Path
) -> None:
    """الإكسل كان بيطلع بلا اسم عميل وبلا تاريخ، والورد فيهم الاتنين.

    الملف بيتسلّم لعميل؛ ملف بلا هوية ولا تاريخ مش تقرير، ده جدول. والتاريخ هو
    يوم التقرير نفسه مش يوم التصدير، فالنسخة اللي تتعاد تفضل تقول نفس الكلام.
    """
    named = replace(report, client_ar="شركة النور", stamp="2026-12-13")
    sheet = load_workbook(xlsx.to_xlsx(named, tmp_path / "w.xlsx")).active
    identity = str(sheet.cell(row=2, column=1).value)
    assert "شركة النور" in identity
    assert "2026-12-13" in identity


def test_the_exact_and_source_columns_are_as_wide_as_their_headers(report, tmp_path: Path) -> None:
    """عمود عنوانه أطول من عرضه بيتقرا متداخل، والقيمة اللي جنبه بتتقص.

    «القيمة النصية الدقيقة» كان عرضه 11 والقيمة 21 حرف، و«المصدر» مالوش عرض
    خالص — لأن عرض العمود كان بيتحسب من الخلايا بس، مش من العنوان.
    """
    from openpyxl.utils import get_column_letter  # noqa: PLC0415 - للقراءة بس

    sheet = table_sheet_of(xlsx.to_xlsx(report, tmp_path / "w.xlsx"))
    headers = {
        str(cell.value): get_column_letter(cell.column)
        for row in sheet.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value in {"القيمة النصية الدقيقة", "المصدر"}
    }
    assert headers, "the workbook carries neither the exact-value nor the source header"
    for title, letter in headers.items():
        assert sheet.column_dimensions[letter].width >= len(title), (title, letter)


def test_a_paragraph_that_starts_with_equals_is_text_not_a_formula(report, tmp_path: Path) -> None:
    """فقرة من التقرير بتبدأ بـ`=` لازم تتكتب نص، مش صيغة حيّة في إكسل.

    خلايا الجداول كانت محمية (`data_type="s"`) والفقرات لأ، فأي نص جاي من
    التقرير — وممكن من ملف عميل — كان ممكن يتفتح كصيغة.
    """
    from omni.reporting import model  # noqa: PLC0415 - building the block here

    paragraph = model.Paragraph("=cmd|'/c calc'!A1", "=cmd|'/c calc'!A1")
    hostile = replace(report, sections=(model.Section("قسم", "Section", (paragraph,)),))
    sheet = load_workbook(xlsx.to_xlsx(hostile, tmp_path / "h.xlsx")).active
    written = [
        cell
        for row in sheet.iter_rows()
        for cell in row
        if isinstance(cell.value, str) and cell.value.startswith("=cmd")
    ]
    assert written, "the paragraph is not in the workbook"
    assert all(cell.data_type == "s" for cell in written)


def test_a_client_name_that_looks_like_a_formula_is_text_in_the_workbook(
    report, tmp_path: Path
) -> None:
    """اسم العميل في A2 كان بيتحوّل صيغة حيّة: `=cmd|' /C calc'!A0`.

    الخلايا اللي جوه الجداول كانت محمية، واسم العميل والغلاف لأ.
    """
    hostile = replace(
        report,
        client_ar="=cmd|' /C calc'!A0",
        client_en="=cmd|' /C calc'!A0",
        stamp="2026-12-13",
        title_ar="=1+1",
    )
    for lang in ("ar", "en"):
        sheet = load_workbook(xlsx.to_xlsx(hostile, tmp_path / f"{lang}.xlsx", lang=lang)).active
        for row in sheet.iter_rows(min_row=1, max_row=4):
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    assert cell.data_type == "s", (lang, cell.coordinate, cell.value)
        assert sheet["A2"].data_type == "s"


def test_a_percentage_cell_is_a_real_percentage_so_a_formula_recomputes(
    report, tmp_path: Path
) -> None:
    """خانة النسبة كانت 2.5 بعلامة % نصية، فـ`=B9*B10` طلعت 2,500,000.

    النسبة في الإكسل لازم تكون 0.025 بخانة `0.00%`: الرقم اللي بيتعرض زي ما هو،
    وأي معادلة بتضرب فيه تطلع صح.
    """
    from omni.reporting import engine, model  # noqa: PLC0415 - building the table here

    ref = next(iter(report.sources()))
    rate = engine.number("النسبة", "Rate", lambda: Decimal("2.5"), unit="%", ref=ref, places=4)
    base = engine.number("الأساس", "Base", lambda: Decimal("1000000"), unit="EGP", ref=ref)
    table_block = engine.table(
        "الحساب",
        "Computation",
        ["البند", "القيمة"],
        ["Item", "Value"],
        [("الأساس", base), ("النسبة", rate)],
    )
    hostile = replace(report, sections=(model.Section("الحساب", "Computation", (table_block,)),))
    sheet = table_sheet_of(xlsx.to_xlsx(hostile, tmp_path / "p.xlsx"))
    # القيمة اللي اتكتبت في خانة «النسبة» في عمود القيمة
    rate_cell = None
    for row in sheet.iter_rows():
        if row and isinstance(row[0].value, str) and row[0].value == "النسبة":
            rate_cell = row[1]
    assert rate_cell is not None
    assert abs(float(rate_cell.value) - 0.025) < 1e-9, rate_cell.value
    assert "%" in rate_cell.number_format


def test_the_workbook_carries_a_sources_sheet(report, tmp_path: Path) -> None:
    """الإكسل كان بيطلع بلا أي ملحق مصادر، والورد بيحطه في آخر التقرير."""
    workbook = load_workbook(xlsx.to_xlsx(report, tmp_path / "s.xlsx"))
    assert "المصادر" in workbook.sheetnames
    sheet = workbook["المصادر"]
    rows = [tuple(cell.value for cell in row) for row in sheet.iter_rows(min_row=2)]
    assert rows, "the sources sheet is empty"
    cited = {ref.source_id for ref in report.sources()}
    listed = {str(row[1]) for row in rows}
    assert cited == listed
    for row in rows:
        assert len(str(row[3])) == 64, row


def test_the_exact_column_of_a_rate_holds_the_stored_value(report, tmp_path: Path) -> None:
    """الخانة 0.025 والنص الدقيق كان 2.5 — رقمين لنفس النسبة في نفس الصف."""
    from omni.reporting import engine, model  # noqa: PLC0415 - building the table here

    ref = next(iter(report.sources()))
    rate = engine.number("النسبة", "Rate", lambda: Decimal("2.5"), unit="%", ref=ref, places=1)
    table_block = engine.table("الحساب", "Computation", ["النسبة"], ["Rate"], [(rate,)])
    built = replace(report, sections=(model.Section("الحساب", "Computation", (table_block,)),))
    sheet = table_sheet_of(xlsx.to_xlsx(built, tmp_path / "e.xlsx"))
    row = next(row for row in sheet.iter_rows() if row and row[0].value == 0.025)
    value = float(row[0].value)
    exact = str(row[2].value)
    assert abs(value - 0.025) < 1e-9, value
    assert exact == "0.025", exact
