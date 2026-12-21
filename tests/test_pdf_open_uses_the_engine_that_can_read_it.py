"""ملف PDF بيترفض من محرّك ويُقرا من التاني: الفتح يمشي، والرسالة تقول الحقيقة.

السبب: كشف حساب بنكي حقيقي (١١ صفحة) كان بيتقرا في مسار PDF→إكسل (pdfium)
ويترفض في مسار الفتح العادي (pypdf)، واللي وصل للمستخدم:
«[OMNI-IO-010] تعذّر قراءة ملف PDF. قد يكون محميًا بكلمة مرور أو تالفًا.»
— الملف مش محمي ولا تالف، والرسالة كانت بتخمّن.

الاتنين محرّكات لنفس النوع، فالسؤال الصح «هل في محرّك قرا الملف؟» مش «هل
المحرّك الافتراضي قراه؟». والرسالة النهائية بتتقال بعد فشل الاتنين، بالسبب
الفعلي وبخطوة يعملها المستخدم.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.extract.pdf import PdfError, open_document
from omni.format.reasons import arabic_reason
from omni.pdf.document import PdfDocument
from omni.pdf.reading import PdfReadError


def _pdf(path: Path, *, pages: int = 2) -> Path:
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415 - عند الحاجة بس
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    sheet = canvas.Canvas(str(path), pagesize=A4)
    for index in range(pages):
        sheet.drawString(72, 720, f"page {index + 1} balance 1250.00")
        sheet.showPage()
    sheet.save()
    return path


def _refuse(monkeypatch: pytest.MonkeyPatch, name: str, message: str) -> None:
    def refuse(*_: object, **__: object) -> object:
        raise PdfReadError(message)

    monkeypatch.setattr(PdfDocument, name, refuse)


def test_a_pdf_that_pypdf_refuses_still_opens_through_pdfium(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """رفض pypdf: العدد بيتاخد من المحرّك التاني، مش استثناء."""
    document = _pdf(tmp_path / "two.pdf")
    _refuse(monkeypatch, "_pypdf_reader", "pypdf said no")

    class _TwoPages:
        def __len__(self) -> int:
            return 2

    monkeypatch.setattr(PdfDocument, "_pdfium_document", lambda *_args: _TwoPages())
    with PdfDocument(document) as opened:
        assert opened.page_count == 2


def test_the_real_second_engine_reads_the_file_pypdf_refused(tmp_path: Path) -> None:
    """بالمكتبة الحقيقية: pypdf بيتشال، والملف بيتقرا بـpdfium فعلًا."""
    pytest.importorskip("pypdfium2")
    document = _pdf(tmp_path / "two.pdf")
    with PdfDocument(document) as opened:
        assert opened.page_count == 2


def test_when_both_engines_fail_the_reason_is_not_a_guess(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الاتنين فشلوا: كود جديد، ورسالة فيها خطوة، ومفيش «ممكن يكون تالف»."""
    document = _pdf(tmp_path / "two.pdf")
    _refuse(monkeypatch, "_pypdf_reader", "pypdf said no")
    _refuse(monkeypatch, "_pdfium_document", "pdfium said no")
    with pytest.raises(PdfError) as raised:
        open_document(document)
    error = raised.value
    assert error.code == "OMNI-EXT-017"
    sentence = arabic_reason(error, fallback_ar="تعذّر قراءة الملف")
    assert "ممكن يكون تالف" not in sentence
    assert "قارئ PDF" in sentence
