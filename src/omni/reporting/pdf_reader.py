"""قراءة الـPDF اللي البرنامج بيولّده: عدد الصفحات ونص كل صفحة (DF-100).

البرنامج كان بيقرا ملفاته هو بـPyMuPDF، والـPyMuPDF تحت AGPL-3.0 (أو ترخيص
Artifex مدفوع)، وده مش متوافق مع منتج مغلق. القارئ ده بديل حر: `pypdf` (BSD)
بيقرا الصفحات والنص، و`pypdfium2` (Apache/BSD) بيرسم الصفحة لما نحتاج صورة
(مسار الـOCR).

القارئ بيتعامل مع عمليتين بس، لأن دول اللي التقرير محتاجهم فعلًا:
`page_count` و`page_texts`. أي حاجة تانية تتحوّل لملف تاني بدل ما تتضاف هنا.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from omni.pdf import page_count as pdf_page_count

if TYPE_CHECKING:  # pragma: no cover - الأنواع بس، مفيش استيراد وقت التشغيل
    from pypdf import PdfReader


def _reader(pdf: str | Path) -> Any:
    """افتح الملف بـ`pypdf`، وبابلغ برسالة مفهومة لو الملف مش PDF."""
    from pypdf import PdfReader  # noqa: PLC0415 - قراءة عند الطلب، زي بقية مسارات الـPDF

    try:
        reader: PdfReader = PdfReader(str(pdf))
    except Exception as error:
        raise ValueError(f"الملف مش PDF مقروء: {pdf} ({error})") from error
    return reader


# عدد الصفحات بقى في طبقة `omni.pdf` (DF-100)، وبيتاخد منها بدل ما يتكتب مرتين.
page_count = pdf_page_count


def page_texts(pdf: str | Path) -> list[str]:
    """نص كل صفحة، بترتيب الصفحات."""
    document = _reader(pdf)
    texts: list[str] = []
    for page in document.pages:
        try:
            texts.append(page.extract_text() or "")
        except Exception:
            texts.append("")
    return texts
