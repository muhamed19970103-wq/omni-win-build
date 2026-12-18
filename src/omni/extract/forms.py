"""Interactive form fields as stored in the PDF.

A filled form is the cheapest kind of extraction there is: the value is stored as
data, not as pixels, so it is read at full confidence and never OCR'd.

DF-100: الحقول بتتقرا من طبقة `omni.pdf` (pypdf) بدل PyMuPDF — الطبقة بتاخد
مسار الملف، فالموديول ده مبقاش مربوط بأي مكتبة PDF.
"""

from __future__ import annotations

from pathlib import Path

from omni.extract.models import BBox, FormField
from omni.pdf import PdfReadError, is_form_pdf, read_form_fields


def form_fields(document: str | Path) -> list[FormField]:
    """Every widget in the document, with its stored value and box."""
    source = Path(document) if not isinstance(document, Path) else document
    try:
        if not is_form_pdf(source):
            return []
        raw_fields = read_form_fields(source)
    except (OSError, PdfReadError):
        # ملف تالف: مسار الاستخراج نفسه هو اللي بيبلّغ عن العيب بنوعه، مش هنا.
        return []
    fields: list[FormField] = []
    for raw in raw_fields:
        name = str(raw.get("name", "")).strip()
        if not name:
            continue
        box = None
        if raw.get("bbox") is not None:
            x0, y0, x1, y1 = raw["bbox"]
            box = BBox.from_seq((x0, y0, x1, y1))
        fields.append(
            FormField(
                name=name,
                kind=str(raw.get("kind", "unknown")),
                value=str(raw.get("value", "")).strip(),
                page=int(raw.get("page", 0)),
                bbox=box,
                options=tuple(raw.get("options", ())),
            )
        )
    return fields


def fields_as_values(fields: list[FormField]) -> dict[str, str]:
    """A plain mapping, for extractors that look up a field by name."""
    return {field.name: field.value for field in fields if field.value}
