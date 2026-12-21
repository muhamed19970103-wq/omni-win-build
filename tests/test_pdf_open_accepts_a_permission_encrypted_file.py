"""كشف بنك مشفّر بصلاحيات بيتفتح؛ واللي بيطلب كلمة سر فعلًا بيتقال له كده.

السبب: محمد فتح كشف حسابه فطلع «[OMNI-IO-010] قد يكون محميًا بكلمة مرور أو
تالفًا». الملف مش تالف ولا محمي بكلمة سر: مشفّر بصلاحيات (owner password،
وكلمة سر المستخدم فاضية) — ودي حالة كشوف البنوك العادية.

`is_encrypted` بترجّع True للحالتين، فالمسار كان بيرفض الملف ويقول «شيل
الحماية». الصح: `decrypt("")` الأول — نجح يعني الملف بيفتح، وفشل يعني
كلمة السر مطلوبة فعلًا.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.extract.pdf import PdfError, open_document
from omni.format.reasons import arabic_reason
from omni.pdf.document import PDF_LOCK_OPEN, PDF_LOCK_PASSWORD, PDF_LOCK_PERMISSIONS, pdf_lock


def _one_page_pdf(path: Path) -> Path:
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415 - عند الحاجة بس
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    sheet = canvas.Canvas(str(path), pagesize=A4)
    sheet.drawString(72, 720, "balance 1250.00")
    sheet.showPage()
    sheet.save()
    return path


def _encrypted(source: Path, target: Path, *, user: str) -> Path:
    """نسخة مشفّرة: `user` فاضي = مشفّر بصلاحيات، وغير فاضي = كلمة سر مطلوبة."""
    from pypdf import PdfReader, PdfWriter  # noqa: PLC0415

    writer = PdfWriter()
    for page in PdfReader(str(source)).pages:
        writer.add_page(page)
    writer.encrypt(
        user_password=user,
        owner_password="owner-secret",  # noqa: S106 - ملف اختبار، مش سر
        permissions_flag=0,
    )
    with target.open("wb") as handle:
        writer.write(handle)
    return target


def test_a_plain_pdf_is_open(tmp_path: Path) -> None:
    """الكونترول: ملف عادي مش مقفول."""
    assert pdf_lock(_one_page_pdf(tmp_path / "plain.pdf")) == PDF_LOCK_OPEN


def test_a_permission_encrypted_pdf_is_told_apart_and_opens(tmp_path: Path) -> None:
    """مشفّر بصلاحيات: بيتعرف، وبيتفتح — مش رسالة «شيل الحماية»."""
    plain = _one_page_pdf(tmp_path / "plain.pdf")
    locked = _encrypted(plain, tmp_path / "permissions.pdf", user="")
    assert pdf_lock(locked) == PDF_LOCK_PERMISSIONS
    with open_document(locked) as document:
        assert document.page_count == 1


def test_a_real_password_is_reported_as_a_password(tmp_path: Path) -> None:
    """كلمة سر فعلية: الرسالة تقول كلمة سر، ومتقولش «شيل الحماية»."""
    plain = _one_page_pdf(tmp_path / "plain.pdf")
    locked = _encrypted(plain, tmp_path / "password.pdf", user="1234")
    assert pdf_lock(locked) == PDF_LOCK_PASSWORD
    with pytest.raises(PdfError) as raised:
        open_document(locked)
    assert raised.value.code == "OMNI-EXT-013"
    sentence = arabic_reason(raised.value, fallback_ar="تعذّر قراءة الملف")
    assert "كلمة السر" in sentence
    assert "شيل الحماية" not in sentence
