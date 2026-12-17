"""رسم صفحة الـPDF لصورة رمادية — مسار الـOCR (DF-100).

`pypdfium2` بيرسم بـPDFium نفسه، فالنتيجة قريبة من اللي PyMuPDF كانت بتديها
بدقة الـdpi المطلوبة.
"""

from __future__ import annotations

import io
from pathlib import Path


def render_gray(path: str | Path, index: int, dpi: int = 300) -> bytes:
    """صفحة واحدة كـPNG رمادي بدقة `dpi`."""
    import pypdfium2 as pdfium  # noqa: PLC0415 - PDFium عند الطلب

    document = pdfium.PdfDocument(str(path))
    try:
        page = document[index]
        bitmap = page.render(scale=dpi / 72, grayscale=True)
        image = bitmap.to_pil()
        buffer = _png(image)
        return buffer
    finally:
        document.close()


def _png(image: object) -> bytes:
    """PNG في الذاكرة، من غير ما نلمس القرص."""
    stream = io.BytesIO()
    image.save(stream, format="PNG")  # type: ignore[attr-defined]
    return stream.getvalue()
