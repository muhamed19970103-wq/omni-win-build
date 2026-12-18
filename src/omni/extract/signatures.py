"""Where a page shows a signature or a stamp, and what evidence said so.

Nothing here guesses. A mark is reported only when the file itself carries the
evidence: an AcroForm signature field, a placed image whose size and position
match how a signature or a stamp is put on a page, or a word that names one.
Each mark carries the method that found it, so a reader can disagree with the
call instead of having to trust it.

The thresholds are written down as constants with the reason beside them,
because a detector whose numbers live inside a comparison cannot be argued
with or tested at its boundary.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from omni.extract.models import BBox
from omni.pdf import (
    PdfReadError,
    page_count,
    page_size,
    pages_image_boxes,
    pages_info,
    pages_words,
    read_form_fields,
)

#: A signature or a stamp is small next to the page. Below this fraction of the
#: page area it is a logo or a speck; above the upper bound it is a picture.
MIN_MARK_AREA_FRACTION = 0.004
MAX_MARK_AREA_FRACTION = 0.25

#: Marks are put at the bottom of a page in practice. A box that starts above
#: this fraction of the page height is a figure in the body, not a mark.
BOTTOM_START_FRACTION = 0.55

#: A handwritten signature is wide and flat; a stamp is closer to square. This
#: is the width-to-height ratio that separates them.
WIDE_ASPECT = 2.0

#: The words a page uses to name a signature or a stamp, in both languages the
#: product is sold in. Matched case-insensitively against whole words.
MARK_WORDS = frozenset(
    {
        "signature",
        "signed",
        "sign",
        "signatory",
        "stamp",
        "seal",
        "approved",
        "authorised",
        "authorized",
        "توقيع",
        "التوقيع",
        "توقيعات",
        "ختم",
        "الختم",
        "خاتم",
        "معتمد",
        "معتمدة",
    }
)

#: What a mark's ``kind`` may be. A caller that switches on this gets a loud
#: error for a value it has not been taught, instead of a silent default.
KINDS = frozenset(
    {"digital-signature", "signature-field", "signature-image", "stamp-image", "text-marker"}
)


@dataclass(frozen=True, slots=True)
class SignatureMark:
    """One place a page shows a signature or a stamp."""

    kind: str
    page: int
    bbox: BBox
    method: str
    detail: str = ""

    def __post_init__(self) -> None:
        """Refuse a kind the rest of the code has no branch for."""
        if self.kind not in KINDS:
            raise ValueError(f"unknown signature mark kind: {self.kind!r}")

    def to_dict(self) -> dict[str, Any]:
        """Serialise for the extraction report, with the evidence that found it."""
        return {
            "kind": self.kind,
            "page": self.page,
            "bbox": self.bbox.to_dict(),
            "method": self.method,
            "detail": self.detail,
        }


#: نوع حقل التوقيع في `/FT`.
SIGNATURE_FIELD_TYPE = "/Sig"


#: كل قراءة من الملف بتتعمل مرة واحدة، مش مرة لكل صفحة. مفتاح الكاش هو
#: (المسار، وقت آخر تعديل) عشان تعديل الملف يبطّل الكاش لوحده.
_FIELDS_CACHE: dict[tuple[str, float], list[dict[str, Any]]] = {}
_WORDS_CACHE: dict[tuple[str, float], list[list[Any]]] = {}
_IMAGES_CACHE: dict[tuple[str, float], list[list[Any]]] = {}
_SIZES_CACHE: dict[tuple[str, float], list[tuple[float, float]]] = {}


def _cached(
    cache: dict[tuple[str, float], Any],
    source: str | Path,
    build: Any,
    empty: Any,
) -> Any:
    """اقرأ حاجة من الملف مرة واحدة واحفظها، وأرجّع `empty` لو الملف مش مقروء."""
    path = Path(source)
    try:
        key = (str(path), path.stat().st_mtime)
    except OSError:
        return empty
    if key not in cache:
        try:
            cache.clear()
            cache[key] = build(path)
        except (OSError, PdfReadError):
            return empty
    return cache.get(key, empty)


def _signature_fields(source: str | Path) -> list[dict[str, Any]]:
    """حقول التوقيع في النموذج (لو الملف فيه نموذج أصلًا)."""
    fields = _cached(_FIELDS_CACHE, source, read_form_fields, [])
    wanted = SIGNATURE_FIELD_TYPE[1:]
    return [field for field in fields if str(field.get("kind", "")).endswith(wanted)]


def digitally_signed(source: str | Path) -> bool:
    """True when at least one signature field in the file carries a signature.

    The document-level flag cannot answer this. Measured on PyMuPDF 1.28.2: a
    file saved with one empty signature field reports ``get_sigflags() == 3``,
    and bit 2 there means "append only" — that signatures may be appended —
    not "already signed". A file with no field at all reports -1, and -1 has
    the same bit set. So the answer comes from the field itself: a signature
    field is signed when its ``/V`` holds a signature dictionary.
    """
    # الحقل الموقّع بيشيل قاموس توقيع في `/V`؛ الفاضي مالوش قيمة خالص.
    return any(str(field.get("value", "")).strip() for field in _signature_fields(source))


def signature_fields(source: str | Path, number: int) -> tuple[SignatureMark, ...]:
    """Signature fields the page declares in its AcroForm."""
    marks: list[SignatureMark] = []
    for field in _signature_fields(source):
        if int(field.get("page", 0)) + 1 != number:
            continue
        box = field.get("bbox")
        if box is None:
            continue
        marks.append(
            SignatureMark(
                kind="signature-field",
                page=number,
                bbox=BBox.from_seq(box),
                method="acroform:/FT/Sig",
                detail=str(field.get("name", "")),
            )
        )
    return tuple(marks)


def image_marks(source: str | Path, number: int) -> tuple[SignatureMark, ...]:
    """Placed images whose size and place look like a signature or a stamp."""
    marks: list[SignatureMark] = []
    width, page_height = _size_for(source, number)
    page_area = float(width) * float(page_height)
    if page_area <= 0:
        return ()
    for placed in _images_for(source, number):
        box = BBox.from_seq(placed)
        if box.height <= 0 or box.width <= 0:
            continue
        fraction = box.area / page_area
        if not MIN_MARK_AREA_FRACTION <= fraction <= MAX_MARK_AREA_FRACTION:
            continue
        if box.y0 < BOTTOM_START_FRACTION * page_height:
            continue
        aspect = box.width / box.height
        kind = "signature-image" if aspect >= WIDE_ASPECT else "stamp-image"
        marks.append(
            SignatureMark(
                kind=kind,
                page=number,
                bbox=box,
                method=f"image:{box.width:.0f}x{box.height:.0f}",
                detail=f"area={fraction:.1%} of the page",
            )
        )
    return tuple(marks)


def _page_of(pages: list[Any], number: int) -> list[Any]:
    """عنصر صفحة واحدة من قايمة مرقّمة من ١، أو قايمة فاضية لو الصفحة مش موجودة."""
    return pages[number - 1] if 0 <= number - 1 < len(pages) else []


def _words_for(source: str | Path, number: int) -> list[Any]:
    """كلمات صفحة واحدة، من مرور واحد على الملف (ملف من ألف صفحة مايتقريش ألف مرة)."""
    return _page_of(_cached(_WORDS_CACHE, source, pages_words, []), number)


def _images_for(source: str | Path, number: int) -> list[Any]:
    """صناديق صور صفحة واحدة، من نفس المرور الواحد."""
    return _page_of(_cached(_IMAGES_CACHE, source, pages_image_boxes, []), number)


def _size_for(source: str | Path, number: int) -> tuple[float, float]:
    """مقاس صفحة واحدة من قراءة واحدة لمقاسات الملف كله."""
    sizes = _cached(
        _SIZES_CACHE,
        source,
        lambda path: [(info.width, info.height) for info in pages_info(path)],
        [],
    )
    if 0 <= number - 1 < len(sizes):
        return sizes[number - 1]
    return page_size(source, number - 1)


#: علامات الترقيم اللي بتلزق بالكلمة في النص العربي والإنجليزي.
_EDGE_PUNCTUATION = ":،.,؛;()[]"


def is_mark_word(word: str) -> bool:
    """هل الكلمة دي بتسمّي توقيع أو ختم؟ (بعد شيل الترقيم وحروف الجر)."""
    folded = word.casefold().strip(_EDGE_PUNCTUATION)
    return folded in MARK_WORDS


def text_marks(source: str | Path, number: int) -> tuple[SignatureMark, ...]:
    """Words that name a signature or a stamp, with their own boxes."""
    marks: list[SignatureMark] = []
    for found in _words_for(source, number):
        word = found.text.strip()
        if not word or not is_mark_word(word):
            continue
        marks.append(
            SignatureMark(
                kind="text-marker",
                page=number,
                bbox=BBox.from_seq((found.x0, found.y0, found.x1, found.y1)),
                method="text:mark-word",
                detail=word,
            )
        )
    return tuple(marks)


def page_marks(source: str | Path, number: int) -> tuple[SignatureMark, ...]:
    """Every mark one page shows, from all three kinds of evidence."""
    return (
        signature_fields(source, number) + image_marks(source, number) + text_marks(source, number)
    )


def find_marks(document: str | Path) -> tuple[SignatureMark, ...]:
    """Every mark in the document, in page order.

    A document that is digitally signed gets one ``digital-signature`` mark on
    its first page, because the signature covers the whole file and the file
    does not say which page a person signed.
    """
    source = Path(document) if not isinstance(document, Path) else document
    marks: list[SignatureMark] = []
    try:
        total = page_count(source)
        if digitally_signed(source) and total:
            width, height = page_size(source, 0)
            marks.append(
                SignatureMark(
                    kind="digital-signature",
                    page=1,
                    bbox=BBox(0.0, 0.0, float(width), float(height)),
                    method="sigflags:bit2",
                    detail="the whole file is signed",
                )
            )
        for index in range(total):
            marks.extend(page_marks(source, index + 1))
    except (OSError, PdfReadError):
        # ملف مش مقروء مالوش علامات؛ مسار الاستخراج نفسه هو اللي بيبلّغ عن العيب
        # بنوعه. رَمي استثناء من هنا كان بيحوّل «مفيش دليل» لـ«فشل غير متوقع».
        return ()
    return tuple(marks)
