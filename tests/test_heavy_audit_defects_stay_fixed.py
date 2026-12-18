"""عيوب الفحص التقيل (١٨ ديسمبر ٢٠٢٦) — ضابط لكل واحد إنه مايرجعش.

كل تست هنا بيشغّل **المدخل اللي كشف العيب** بالظبط، ويتأكد إن السلوك بقى الصح.
لو الإصلاح اترجع، التست بيسقط: الحالة القديمة مكتوبة في تعليق كل تست.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from omni.extract.documents import DOCUMENT_MAX_WORDS, classify_document
from omni.fiscal.taxcase import TaxCaseError, compute_case
from omni.ingest.encoding import decode_text
from omni.ingest.sniff import SniffError, sniff
from omni.reporting import engine as report_engine
from omni.reporting.html import to_html
from omni.reporting.model import Report, Section, Table
from omni.reporting.provenance import ProvenanceRef

LEGAL_TEXT = (
    "قانون الضريبة على القيمة المضافة\n"
    + ("المادة والأحكام والالتزامات على الممول والمصلحة في هذا القانون. " * 900)
    + "\nإيصال\n"
)


def test_a_long_legal_document_is_not_a_receipt() -> None:
    """كان: PDF قانوني ٣٤ صفحة → `kind: receipt` وحقول مخترعة. صار: unknown."""
    assert len(LEGAL_TEXT.split()) > DOCUMENT_MAX_WORDS["receipt"]
    assert classify_document(LEGAL_TEXT) == "unknown"


def test_a_short_receipt_is_still_a_receipt() -> None:
    """الضابط الموجب: مستند قصير فيه «إيصال» لازم يفضل إيصال."""
    assert classify_document("إيصال بيع\nبقالة الأمانة\nإجمالي 245.50") == "receipt"


def test_an_unknown_document_asks_for_no_fields() -> None:
    """كان: المستند المجهول بيطلب (date, total). صار: مفيش حقول خالص."""
    from omni.extract import engine

    assert engine.DOCUMENT_FIELDS["unknown"] == ()


def test_ingest_messages_are_arabic() -> None:
    """كان: `file is binary but is not a workbook container`. صار: عربي."""
    with pytest.raises(SniffError) as binary:
        sniff(b"\x00\x01\x02" * 100)
    assert not any("a" <= character.lower() <= "z" for character in binary.value.message)

    with pytest.raises(SniffError) as empty_text:
        sniff(b"\xff\xfe\x00\x01" * 10)
    assert not any("a" <= character.lower() <= "z" for character in empty_text.value.message)


def test_a_csv_is_not_called_a_legacy_xls(tmp_path: Path) -> None:
    """كان: أي ملف مش xlsx بيطلع عليه «الصيغة القديمة (.xls)»."""
    from omni.ingest.reports import hidden_content_known

    csv = tmp_path / "plain.csv"
    csv.write_text("a,b\n1,2\n", encoding="utf-8")
    assert hidden_content_known(csv) is False


def test_the_source_name_is_a_footnote_not_cell_text() -> None:
    """كان: `1,000 [unbal]` في كل خلية. صار: علامة ↗ والاسم في حاشية."""
    from omni.reporting.html import _number_cell, _sources

    ref = ProvenanceRef(source_id="unbal", path="in.xlsx", sha256="0" * 64, title="unbal")
    cell = report_engine.number(
        "النقدية", "cash", lambda: Decimal("1000"), unit="", ref=ref, places=2
    )
    rendered = _number_cell(cell, "ar")
    assert "[unbal]" not in rendered, "اسم المصدر لسه بيتطبع نص جوه الخلية"
    assert "↗" in rendered
    assert 'title="unbal"' in rendered

    table = Table(
        caption_ar="ميزان",
        caption_en="trial",
        headers_ar=("الحساب", "مدين"),
        headers_en=("account", "debit"),
        rows=((("النقدية",), (cell,)),),
    )
    report = Report(
        title_ar="ميزان",
        title_en="trial balance",
        profession="accounting",
        sections=(Section(heading_ar="ميزان", heading_en="trial", blocks=(table,)),),
    )
    assert _sources(report) == [("unbal", ref.href())]


def test_a_negative_amount_is_refused_not_computed() -> None:
    """كان: -500 × 14% = -70.00 و«محسوب». صار: رفض برسالة."""
    with pytest.raises(TaxCaseError) as refused:
        compute_case("vat_invoice", {"amount": "-500", "day": "2026-01-01"})
    assert "بالسالب" in str(refused.value)


def test_a_cp1256_file_with_a_utf8_bom_is_read() -> None:
    """كان: `OMNI-ING-023` رفض. صار: بيتقرا cp1256 بعد شيل الـBOM."""
    data = b"\xef\xbb\xbf" + "الاسم,المبلغ\nأحمد,100\n".encode("cp1256")
    text, guess = decode_text(data)
    assert "أحمد" in text
    assert guess.encoding == "cp1256"


def test_a_pdf_is_not_a_table() -> None:
    """كان: ملف ٢٦ بايت `%PDF-1.4` → «١ صفًا، ١ عمودًا». صار: رفض بكود ٠٢٥."""
    with pytest.raises(SniffError) as refused:
        sniff(b"%PDF-1.4\nnot really a pdf\n", filename="fake.pdf")
    assert refused.value.code == "OMNI-ING-025"


def test_the_threshold_note_is_only_where_the_threshold_decides() -> None:
    """كان: الملاحظة على ٣٠٠ و١٠٠٠ مع بعض. صار: عند الحد أو تحته بس."""
    from omni.fiscal import packs, withholding

    pack = packs.load_pack(packs.default_pack_path())
    rule = next(
        candidate
        for candidate in pack.withholding.values()
        if candidate.threshold is not None
    )
    at_threshold = withholding.compare(Decimal(str(rule.threshold)), Decimal("0.00"), rule)
    far_above = withholding.compare(Decimal(str(rule.threshold)) * 10, Decimal("0.00"), rule)
    assert at_threshold["threshold_note_ar"] != ""
    assert far_above["threshold_note_ar"] == ""
