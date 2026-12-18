"""طبقة الـPDF الحرّة: العمليات اللي البرنامج بيحتاجها من غير PyMuPDF (DF-100).

البرنامج كان بيستخدم PyMuPDF، وهي تحت AGPL-3.0 (أو ترخيص Artifex مدفوع) — مش
متوافقة مع منتج مغلق. الطبقة دي بتوفّر نفس العمليات على مكتبات حرة:

* **`pypdf`** (BSD) — عدد الصفحات، الدوران، حقول النماذج، الميتاداتا، الصور، التوقيعات.
* **`pypdfium2`** (Apache-2.0/BSD، ملفوف على PDFium) — رسم الصفحة لصورة بدقة محددة.
* **`pdfminer.six`** (MIT) — الكلمات وصناديقها.

كل الدوال بتاخد **مسار ملف** مش كائن صفحة، لأن كائنات PyMuPDF هي اللي كانت
بتربط باقي الكود بالمكتبة. الطبقة دي هي الحد الوحيد اللي يعرف مكتبة PDF.
"""

from __future__ import annotations

from omni.pdf.reading import (
    Drawing,
    PageInfo,
    PdfReadError,
    TextBlock,
    TextLine,
    TextSpan,
    drawings,
    image_boxes,
    image_count,
    is_form_pdf,
    metadata,
    page_count,
    page_rotation,
    page_size,
    pages_image_boxes,
    pages_info,
    pages_words,
    read_form_fields,
    text_dict,
    words,
)
from omni.pdf.render import render_gray

__all__ = [
    "Drawing",
    "PageInfo",
    "PdfReadError",
    "TextBlock",
    "TextLine",
    "TextSpan",
    "drawings",
    "image_boxes",
    "image_count",
    "is_form_pdf",
    "metadata",
    "page_count",
    "page_rotation",
    "page_size",
    "pages_image_boxes",
    "pages_info",
    "pages_words",
    "read_form_fields",
    "render_gray",
    "text_dict",
    "words",
]
