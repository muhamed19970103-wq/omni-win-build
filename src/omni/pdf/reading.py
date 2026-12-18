"""قراءة بنية الـPDF: الصفحات، الحقول، الميتاداتا، الصور، الكلمات (DF-100).

`pypdf` بيدّي البنية (عدد الصفحات، الدوران، `/AcroForm`، الميتاداتا، الصور)،
و`pdfminer.six` بيدّي الكلمات بصناديقها — وهي الحاجة اللي مسار الاستخراج
بيستخدمها بدل `page.get_text("words")`.
"""

from __future__ import annotations

import contextlib
import functools
import itertools
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class PdfReadError(ValueError):
    """الملف مش مقروء — النوع الوحيد اللي الطبقة دي بترميه لفوق.

    المكتبات التلاتة بترمي أنواع مختلفة (pypdf وpdfium وpdfminer لكل واحدة
    استثناءاتها)، واللي بيستخدم الطبقة مش المفروض يعرف أي مكتبة وقعت. أي فشل
    قراءة بيتحوّل هنا لنوع واحد، فالمسارات اللي فوق بتتعامل مع حالة واحدة.
    """


def _reading[T](job: Callable[..., T]) -> Callable[..., T]:
    """حوّل أي فشل من مكتبة PDF لـ`PdfReadError`."""

    @functools.wraps(job)
    def wrapper(*args: Any, **kwargs: Any) -> T:
        try:
            return job(*args, **kwargs)
        except PdfReadError:
            raise
        except Exception as error:
            path = args[0] if args else kwargs.get("path", "?")
            raise PdfReadError(f"الملف مش PDF مقروء: {path} ({error})") from error

    return wrapper


_POINTS_PER_USER_UNIT = 72.0
#: المسافة القصوى بين حرفين قبل ما نعتبرهم كلمتين (بالنقاط).
_CHARACTER_GAP = 0.6
#: أقل عدد نقط لشكل متجه عشان يتحسب خط (نقطتين = خط واحد).
_MINIMUM_POINTS = 2


@dataclass(frozen=True, slots=True)
class Word:
    """كلمة واحدة بصندوقها بالنقاط (زي ما PyMuPDF كانت بترجّع)."""

    text: str
    x0: float
    y0: float
    x1: float
    y1: float


def _reader(path: str | Path) -> Any:
    from pypdf import PdfReader  # noqa: PLC0415 - قراءة عند الطلب

    try:
        return PdfReader(str(path))
    except Exception as error:
        raise ValueError(f"الملف مش PDF مقروء: {path} ({error})") from error


@_reading
def page_count(path: str | Path) -> int:
    """عدد الصفحات."""
    return len(_reader(path).pages)


@_reading
def page_size(path: str | Path, index: int) -> tuple[float, float]:
    """عرض وطول الصفحة بالنقاط (1/72 بوصة)، بعد تطبيق الدوران.

    الوحدة نقطة: 72 نقطة = بوصة، وده اللي كل مقاسات الصفحة في الكود بتتكلم به.
    """
    from pypdfium2 import PdfDocument  # noqa: PLC0415 - PDFium عند الطلب

    document = PdfDocument(str(path))
    try:
        page = document[index]
        width, height = page.get_size()
        if page.get_rotation() % 180:
            width, height = height, width
        return float(width), float(height)
    finally:
        document.close()


@_reading
def page_rotation(path: str | Path, index: int) -> int:
    """دوران الصفحة بالدرجات (0 · 90 · 180 · 270)."""
    page = _reader(path).pages[index]
    try:
        return int(page.get("/Rotate", 0) or 0) % 360
    except Exception:
        return 0


@_reading
def is_form_pdf(path: str | Path) -> bool:
    """هل الملف فيه نموذج تفاعلي (`/AcroForm`) ولا لأ."""
    reader = _reader(path)
    try:
        root = reader.trailer["/Root"]
    except Exception:  # ملف بلا trailer سليم مش نموذج
        return False
    return "/AcroForm" in root


#: صندوق الحقل: (x0, y0, x1, y1) بالنقاط، من فوق لتحت.
Box = tuple[float, float, float, float]


def _annotations(reader: Any) -> tuple[dict[str, int], dict[str, Box]]:
    """الصفحة والصندوق لكل حقل، مقروءين من تعليقات الـwidget.

    `pypdf.get_fields()` بيرجّع الحقول مدموجة ويسيب `/Rect` برّه، فالمكان الحقيقي
    للصندوق هو تعليق `/Annots` على الصفحة.
    """
    page_of: dict[str, int] = {}
    rect_of: dict[str, Box] = {}
    for index, page in enumerate(reader.pages):
        try:
            annotations = page.get("/Annots") or []
        except Exception:  # noqa: S112 - صفحة بلا تعليقات: بنكمّل لللي بعدها
            continue
        for annotation in annotations:
            target = annotation.get_object()
            name = target.get("/T")
            if name is None:
                continue
            page_of.setdefault(str(name), index)
            rect = target.get("/Rect")
            if rect is not None:
                with contextlib.suppress(TypeError, ValueError):
                    x0, y0, x1, y1 = (float(item) for item in rect)
                    rect_of.setdefault(str(name), (x0, y0, x1, y1))
    return page_of, rect_of


@_reading
def read_form_fields(path: str | Path) -> list[dict[str, Any]]:
    """حقول النموذج: الاسم والنوع والقيمة والصفحة والصندوق."""
    reader = _reader(path)
    try:
        raw = reader.get_fields() or {}
    except Exception:
        return []
    page_of, rect_of = _annotations(reader)
    # الإحداثيات في الطبقة دي **من فوق لتحت** زي PyMuPDF، مش زي نظام PDF
    # (من تحت لفوق). الحقل جاي بنظام PDF، فبيتحوّل هنا مرة واحدة، وكل اللي
    # بعد الطبقة بيتكلم بنفس النظام.
    heights: dict[int, float] = {}
    fields: list[dict[str, Any]] = []
    for name, field in raw.items():
        value = field.get("/V", "")
        if isinstance(value, (list, tuple)):
            rendered = ", ".join(str(item) for item in value)
        else:
            rendered = "" if value is None else str(value)
        box = rect_of.get(str(name))
        if box is None:
            rect = field.get("/Rect")
            if rect is not None:
                with contextlib.suppress(TypeError, ValueError):
                    x0, y0, x1, y1 = (float(item) for item in rect)
                    box = (x0, y0, x1, y1)
        page_index = page_of.get(str(name), 0)
        if box is not None:
            if page_index not in heights:
                heights[page_index] = page_size(path, page_index)[1]
            height = heights[page_index]
            x0, y0, x1, y1 = box
            box = (x0, height - y1, x1, height - y0)
        fields.append(
            {
                "name": str(name),
                "kind": str(field.get("/FT", "unknown")),
                "value": rendered.strip(),
                "page": page_index,
                "bbox": box,
                "options": tuple(str(item) for item in (field.get("/Opt") or ())),
            }
        )
    return fields


@_reading
def metadata(path: str | Path) -> dict[str, str]:
    """ميتاداتا الملف كقاموس نصي."""
    info = _reader(path).metadata or {}
    return {str(key): str(value) for key, value in info.items() if value is not None}


@_reading
def image_count(path: str | Path, index: int) -> int:
    """عدد الصور المرسومة في الصفحة."""
    page = _reader(path).pages[index]
    try:
        return len(list(page.images))
    except Exception:
        return 0


@_reading
def words(path: str | Path, index: int) -> list[Word]:
    """كلمات الصفحة بصناديقها، بالنقاط، من أعلى الصفحة لتحت.

    `pdfminer.six` بيرجّع إحداثيات من أسفل لتحت (نظام PDF)؛ بتتحوّل هنا لنظام
    من فوق لتحت عشان تتطابق مع اللي مسار الاستخراج متوقعه.
    """
    from pdfminer.high_level import extract_pages  # noqa: PLC0415 - pdfminer عند الطلب
    from pdfminer.layout import LTChar, LTTextContainer, LTTextLine  # noqa: PLC0415

    page_height = page_size(path, index)[1]
    found: list[Word] = []
    for number, layout in enumerate(extract_pages(str(path))):
        if number != index:
            continue
        for element in layout:
            if not isinstance(element, LTTextContainer):
                continue
            for line in element:
                if not isinstance(line, LTTextLine):
                    continue
                for character in line:
                    if not isinstance(character, LTChar):
                        continue
                    if not character.get_text().strip():
                        continue
                    x0, y0, x1, y1 = character.bbox
                    found.append(
                        Word(
                            text=character.get_text(),
                            x0=x0,
                            y0=page_height - y1,
                            x1=x1,
                            y1=page_height - y0,
                        )
                    )
        break
    return _join_characters(found)


def _join_characters(characters: list[Word]) -> list[Word]:
    """حوّل الحروف لكلمات: الحروف المتلاصقة أفقيًا كلمة واحدة."""
    words: list[Word] = []
    current: list[Word] = []
    for character in characters:
        if current and abs(character.x0 - current[-1].x1) > _CHARACTER_GAP:
            words.append(_merge(current))
            current = []
        current.append(character)
    if current:
        words.append(_merge(current))
    return words


def _merge(parts: list[Word]) -> Word:
    return Word(
        text="".join(part.text for part in parts),
        x0=min(part.x0 for part in parts),
        y0=min(part.y0 for part in parts),
        x1=max(part.x1 for part in parts),
        y1=max(part.y1 for part in parts),
    )


@dataclass(frozen=True, slots=True)
class Drawing:
    """رسم متجه على الصفحة: صندوقه وخطوطه (بصيغة PyMuPDF نفسها)."""

    rect: Box
    items: tuple[tuple[Any, ...], ...]
    line_width: float = 1.0


def _layout(path: str | Path, index: int) -> Any:
    """تخطيط صفحة واحدة من `pdfminer.six`."""
    from pdfminer.high_level import extract_pages  # noqa: PLC0415 - pdfminer عند الطلب

    for number, layout in enumerate(extract_pages(str(path))):
        if number == index:
            return layout
    raise ValueError(f"الصفحة {index} مش موجودة في {path}")


def _walk(element: Any) -> Any:
    """كل عناصر التخطيط، جوّه الحاويات كمان (`LTFigure`)."""
    yield element
    for child in getattr(element, "__iter__", lambda: [])():
        yield from _walk(child)


@_reading
def drawings(path: str | Path, index: int) -> list[Drawing]:
    """خطوط وأشكال الصفحة المتجهة، بإحداثيات من فوق لتحت.

    جداول كثيرة في الفواتير مرسومة بخطوط، مش بحدود خلايا: كشفها بيقوم على
    وجود خط أفقي وخط رأسي. `pdfminer` بيرجّع كل شكل كـ`LTCurve` بنقطه، وده
    اللي بيتحوّل هنا لنفس شكل `get_drawings()` اللي الكود كان بيستناه.
    """
    from pdfminer.layout import LTCurve  # noqa: PLC0415 - pdfminer عند الطلب

    height = page_size(path, index)[1]
    found: list[Drawing] = []
    for element in _walk(_layout(path, index)):
        if not isinstance(element, LTCurve):
            continue
        points = [(float(x), height - float(y)) for x, y in element.pts]
        if len(points) < _MINIMUM_POINTS:
            continue
        xs = [point[0] for point in points]
        ys = [point[1] for point in points]
        items: list[tuple[Any, ...]] = []
        for start, end in itertools.pairwise(points):
            items.append(("l", start, end))
        found.append(
            Drawing(
                rect=(min(xs), min(ys), max(xs), max(ys)),
                items=tuple(items),
                line_width=float(getattr(element, "linewidth", 1.0) or 1.0),
            )
        )
    return found


@_reading
def image_boxes(path: str | Path, index: int) -> list[Box]:
    """صناديق الصور المرسومة على الصفحة، بإحداثيات من فوق لتحت."""
    from pdfminer.layout import LTImage  # noqa: PLC0415 - pdfminer عند الطلب

    height = page_size(path, index)[1]
    boxes: list[Box] = []
    for element in _walk(_layout(path, index)):
        if not isinstance(element, LTImage):
            continue
        x0, y0, x1, y1 = (float(value) for value in element.bbox)
        boxes.append((x0, height - y1, x1, height - y0))
    return boxes
