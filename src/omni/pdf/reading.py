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

from omni.core.exceptions import OmniValueError


class PdfReadError(OmniValueError):
    """الملف مش مقروء — النوع الوحيد اللي الطبقة دي بترميه لفوق.

    المكتبات التلاتة بترمي أنواع مختلفة (pypdf وpdfium وpdfminer لكل واحدة
    استثناءاتها)، واللي بيستخدم الطبقة مش المفروض يعرف أي مكتبة وقعت. أي فشل
    قراءة بيتحوّل هنا لنوع واحد، فالمسارات اللي فوق بتتعامل مع حالة واحدة.

    النوع ده `OmniValueError`: مسار الاستخراج بيمسك `OmniError` ويسلّم رسالة
    عربية بكود، وملف متحلّل غلط كان بيطلع منه استثناء مكتبة خام بدل الكود.
    """

    def __init__(
        self,
        message: str,
        *,
        code: str = "OMNI-EXT-015",
        context: dict[str, Any] | None = None,
    ) -> None:
        """رسالة عربية + كود التصنيف، زي أي خطأ تاني في البرنامج."""
        super().__init__(message, code=code, context=context)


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
#: أصغر فرق في حجم الخط يعتبر خط تاني (بالنقاط).
_SIZE_EPSILON = 0.01
#: أقل تقاطع رأسي بين حرفين يعتبرهم على نفس السطر (نسبة من أقصر حرف).
_LINE_OVERLAP_SHARE = 0.5
#: المسافة الرأسية بين سطرين تعتبرهم بلوكين مختلفين (نسبة من طول السطر).
_BLOCK_GAP_SHARE = 1.6
#: أقصى فرق بين مركزي كلمتين يعتبرهم على نفس السطر (نسبة من ارتفاع الكلمة).
_LINE_CENTRE_SHARE = 0.5
#: أوسع مسافة بين حرفين في سطر من غير سطور pdfminer تفضل جوه نفس الكلمة (بالنقاط).
_ORPHAN_GAP = 2.5
#: عدد مكوّنات لون RGB.
_RGB_COMPONENTS = 3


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

    # الاستيراد هنا: `document.py` بيستورد من الملف ده، فالاستيراد من فوق بيعمل حلقة.
    from omni.pdf.document import session_password  # noqa: PLC0415

    document = PdfDocument(str(path), password=session_password(path))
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

    الحروف بتيجي من `pdfminer.six` (بيرجّع العربي في ترتيبه المنطقي، وبيعالج
    اللام-ألف صح)، وإحداثياته من أسفل لتحت فبتتحوّل هنا لنظام من فوق لتحت.
    """
    from pdfminer.high_level import extract_pages  # noqa: PLC0415 - pdfminer عند الطلب

    page_height = page_size(path, index)[1]
    for number, layout in enumerate(extract_pages(str(path))):
        if number != index:
            continue
        return _layout_words(layout, page_height)
    return []


def _layout_words(layout: Any, page_height: float) -> list[Word]:
    """كلمات صفحة واحدة من تخطيط pdfminer، بإحداثيات من فوق لتحت.

    الحروف بتيجي من مسارين:

    * **سطور pdfminer** (`LTTextLine`) — الحالة العادية.
    * **حروف بره أي سطر** — بتحصل لما الطبقة تكون جوه Form XObject متداخل
      بتحويل مقلوب (زي اللي PyMuPDF بيكتبه في `insert_htmlbox`): pdfminer
      بيقرا الحروف لكن مابيبنيش منها سطور. الحروف دي كانت بتضيع كلها — وهي
      اللي فيها اسم المتجر والتاريخ والإجمالي في الإيصال — فبتتجمّع هنا
      سطر بسطر من صناديقها، بترتيب المحتوى اللي جاي بيه النص نفسه.
    """
    from pdfminer.layout import LTChar, LTTextContainer, LTTextLine  # noqa: PLC0415

    found: list[Word] = []
    inside: set[int] = set()
    for element in _walk(layout):
        if not isinstance(element, LTTextContainer):
            continue
        for line in element:
            if not isinstance(line, LTTextLine):
                continue
            for character in line:
                if not isinstance(character, LTChar):
                    continue
                inside.add(id(character))
                if not character.get_text().strip():
                    continue
                found.append(_character_word(character, page_height))
    orphans = [
        character
        for character in _walk(layout)
        if isinstance(character, LTChar)
        and id(character) not in inside
        and character.get_text().strip()
    ]
    words = _join_characters(found)
    words.extend(_orphan_words(orphans, page_height))
    return words


def _character_word(character: Any, page_height: float) -> Word:
    """حرف pdfminer كلمة من حرف واحد بإحداثيات من فوق لتحت."""
    x0, y0, x1, y1 = character.bbox
    return Word(text=character.get_text(), x0=x0, y0=page_height - y1, x1=x1, y1=page_height - y0)


def _horizontal_gap(previous: Word, word: Word) -> float:
    """المسافة الأفقية بين كلمتين مهما كان اتجاه السطر.

    العربي بيتكتب من اليمين لليسار، فحرف بعده بيبقى على شماله: الفرق
    `word.x0 - previous.x1` بيطلع سالب كبير مع إن الحرفين ملزوقين. الفجوة هي
    أكبر الفرقين، وبتطلع صفر للحروف المتلاصقة في الاتجاهين.
    """
    return max(previous.x0 - word.x1, word.x0 - previous.x1)


def _orphan_words(characters: list[Any], page_height: float) -> list[Word]:
    """كلمات من حروف مش جوه أي سطر: سطر بسطر من صناديقها.

    السطر = حروف على نفس خط الأساس (أو قريبة منه). الترتيب جوه السطر هو ترتيب
    المحتوى، لأن pdfminer بيسلّم العربي منطقيًا؛ الترتيب الهندسي كان بيقلبه.
    """
    rows: list[list[Word]] = []
    for character in characters:
        word = _character_word(character, page_height)
        centre = (word.y0 + word.y1) / 2
        height = max(word.y1 - word.y0, 0.1)
        if rows and abs(centre - _row_centre(rows[-1])) <= _LINE_CENTRE_SHARE * height:
            rows[-1].append(word)
        else:
            rows.append([word])
    words: list[Word] = []
    for row in rows:
        current: list[Word] = []
        for word in row:
            if current and _horizontal_gap(current[-1], word) > _ORPHAN_GAP:
                words.append(_merge(current))
                current = []
            current.append(word)
        if current:
            words.append(_merge(current))
    return words


def _row_centre(row: list[Word]) -> float:
    """متوسط مركز السطر رأسيًا."""
    return sum((word.y0 + word.y1) / 2 for word in row) / len(row)


def _join_characters(characters: list[Word]) -> list[Word]:
    """حوّل الحروف لكلمات: الحروف المتلاصقة أفقيًا كلمة واحدة."""
    words: list[Word] = []
    current: list[Word] = []
    for character in characters:
        if current and not _characters_share_word(current[-1], character):
            words.append(_merge(current))
            current = []
        current.append(character)
    if current:
        words.append(_merge(current))
    return words


def _characters_share_word(left: Word, right: Word) -> bool:
    """A close x-coordinate cannot join glyphs painted on different baselines."""
    overlap = min(left.y1, right.y1) - max(left.y0, right.y0)
    height = min(left.y1 - left.y0, right.y1 - right.y0)
    return (
        height > 0
        and overlap >= height * _LINE_OVERLAP_SHARE
        and abs(right.x0 - left.x1) <= _CHARACTER_GAP
    )


def _merge(parts: list[Word]) -> Word:
    return Word(
        text="".join(part.text for part in parts),
        x0=min(part.x0 for part in parts),
        y0=min(part.y0 for part in parts),
        x1=max(part.x1 for part in parts),
        y1=max(part.y1 for part in parts),
    )


@_reading
def pages_image_boxes(path: str | Path) -> list[list[Box]]:
    """صناديق الصور لكل صفحة في مرور واحد على الملف.

    زي `pages_words`: `image_boxes` بتفتح الملف وتمشي من أول صفحة كل مرة، فنداءها
    لكل صفحة في ملف من تسعين صفحة بيفكّ ضغط الخطوط آلاف المرات (وده اللي وقّع
    السويت على ويندوز).
    """
    from pdfminer.high_level import extract_pages  # noqa: PLC0415 - pdfminer عند الطلب
    from pdfminer.layout import LTImage  # noqa: PLC0415

    heights = [info.height for info in pages_info(path)]
    out: list[list[Box]] = []
    for number, layout in enumerate(extract_pages(str(path))):
        height = heights[number] if number < len(heights) else 0.0
        boxes: list[Box] = []
        for element in _walk(layout):
            if not isinstance(element, LTImage):
                continue
            x0, y0, x1, y1 = (float(value) for value in element.bbox)
            boxes.append((x0, height - y1, x1, height - y0))
        out.append(boxes)
    return out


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


@dataclass(frozen=True, slots=True)
class TextSpan:
    """قطعة نص بنفس الخط والحجم، زي `span` في PyMuPDF."""

    text: str
    font: str
    size: float
    bbox: Box
    color: int = 0


@dataclass(frozen=True, slots=True)
class TextLine:
    """سطر نص: صندوقه واتجاهه وقطعه."""

    bbox: Box
    spans: tuple[TextSpan, ...]
    direction: tuple[float, float] = (1.0, 0.0)


@dataclass(frozen=True, slots=True)
class TextBlock:
    """بلوك نص أو صورة، زي `block` في PyMuPDF."""

    kind: str  # "text" أو "image"
    bbox: Box
    lines: tuple[TextLine, ...] = ()


@_reading
def text_dict(path: str | Path, index: int) -> list[TextBlock]:
    """الصفحة كبلوكات وسطور وقطع نص — نفس الشكل اللي `get_text("dict")` بترجّعه.

    مسار الاستخراج بيقرا من هنا: بلوك فيه صورة، أو بلوك فيه سطور كل سطر فيه قطع
    بنفس الخط والحجم. `pdfminer` بيرجّع الحروف واحدة واحدة مع خطها وحجمها،
    فالتجميع بيحصل هنا: حرف ورا حرف بنفس الخط = قطعة، والقطع المتلاصقة رأسيًا =
    سطر.
    """
    from pdfminer.layout import LTImage, LTTextBox  # noqa: PLC0415

    height = page_size(path, index)[1]
    blocks: list[TextBlock] = []
    for element in _walk(_layout(path, index)):
        if isinstance(element, LTImage):
            x0, y0, x1, y1 = (float(value) for value in element.bbox)
            blocks.append(TextBlock(kind="image", bbox=(x0, height - y1, x1, height - y0)))
        elif isinstance(element, LTTextBox):
            blocks.extend(_text_blocks(element, height))
    return blocks


def _text_blocks(box: Any, height: float) -> list[TextBlock]:
    """بلوك نص واحد من صندوق نص في pdfminer."""
    from pdfminer.layout import LTTextLine  # noqa: PLC0415

    lines: list[TextLine] = []
    for child in box:
        if not isinstance(child, LTTextLine):
            continue
        spans = _line_spans(child, height)
        if not spans:
            continue
        x0 = min(span.bbox[0] for span in spans)
        y0 = min(span.bbox[1] for span in spans)
        x1 = max(span.bbox[2] for span in spans)
        y1 = max(span.bbox[3] for span in spans)
        lines.append(TextLine(bbox=(x0, y0, x1, y1), spans=tuple(spans)))
    if not lines:
        return []
    return [
        TextBlock(
            kind="text",
            bbox=(
                min(line.bbox[0] for line in lines),
                min(line.bbox[1] for line in lines),
                max(line.bbox[2] for line in lines),
                max(line.bbox[3] for line in lines),
            ),
            lines=tuple(lines),
        )
    ]


def _line_spans(line: Any, height: float) -> list[TextSpan]:
    """اقطع السطر عند كل تغيّر في الخط أو الحجم."""
    from pdfminer.layout import LTAnno, LTChar  # noqa: PLC0415

    spans: list[TextSpan] = []
    text = ""
    font = ""
    size = 0.0
    box: list[float] | None = None
    color = 0
    for character in line:
        if isinstance(character, LTAnno):
            text += character.get_text()
            continue
        if not isinstance(character, LTChar):
            continue
        x0, y0, x1, y1 = (float(value) for value in character.bbox)
        top = (x0, height - y1, x1, height - y0)
        if box is None or character.fontname != font or abs(character.size - size) > _SIZE_EPSILON:
            if box is not None and text:
                x0, y0, x1, y1 = box
                spans.append(
                    TextSpan(text=text, font=font, size=size, bbox=(x0, y0, x1, y1), color=color)
                )
            text = character.get_text()
            font = character.fontname
            size = float(character.size)
            box = list(top)
            color = _colour(character)
        else:
            text += character.get_text()
            box = [
                min(box[0], top[0]),
                min(box[1], top[1]),
                max(box[2], top[2]),
                max(box[3], top[3]),
            ]
    if box is not None and text:
        x0, y0, x1, y1 = box
        spans.append(TextSpan(text=text, font=font, size=size, bbox=(x0, y0, x1, y1), color=color))
    return spans


def _colour(character: Any) -> int:
    """لون الحرف كرقم 0xRRGGBB (زي PyMuPDF)، وأسود لما مايتعرفش."""
    try:
        state = character.graphicstate
        colour = state.ncolor if state is not None else None
        if isinstance(colour, (list, tuple)) and len(colour) == _RGB_COMPONENTS:
            red, green, blue = (max(0.0, min(1.0, float(value))) for value in colour)
            return (round(red * 255) << 16) | (round(green * 255) << 8) | round(blue * 255)
        if isinstance(colour, (int, float)):
            grey = max(0.0, min(1.0, float(colour)))
            value = round(grey * 255)
            return (value << 16) | (value << 8) | value
    except Exception:
        return 0
    return 0


@dataclass(frozen=True, slots=True)
class PageInfo:
    """مقاس الصفحة ودورانها وعدد صورها — كل اللي بيلزم عن صفحة قبل ما تتقرا."""

    width: float
    height: float
    rotation: int
    image_count: int


@_reading
def pages_info(path: str | Path) -> list[PageInfo]:
    """معلومات كل الصفحات مرة واحدة، بفتح الملف مرتين بدل مرة لكل صفحة.

    ملف من ألف صفحة كان هيفتح ألف مرة لو كل صفحة نادت `page_size` لوحدها.
    """
    import pypdfium2 as pdfium  # noqa: PLC0415 - PDFium عند الطلب

    sizes: list[tuple[float, float, int]] = []
    from omni.pdf.document import session_password  # noqa: PLC0415 - حلقة استيراد

    document = pdfium.PdfDocument(str(path), password=session_password(path))
    try:
        for index in range(len(document)):
            page = document[index]
            width, height = page.get_size()
            rotation = int(page.get_rotation()) % 360
            if rotation % 180:
                width, height = height, width
            sizes.append((float(width), float(height), rotation))
    finally:
        document.close()

    reader = _reader(path)
    infos: list[PageInfo] = []
    for index, (width, height, rotation) in enumerate(sizes):
        try:
            images = len(list(reader.pages[index].images))
        except Exception:
            images = 0
        infos.append(PageInfo(width=width, height=height, rotation=rotation, image_count=images))
    return infos


@_reading
def pages_words(path: str | Path) -> list[list[Word]]:
    """كلمات كل صفحة في مرور واحد على الملف.

    `words()` بتفتح الملف وتمشي على الصفحات لحد الصفحة المطلوبة، فنداءها لكل
    صفحة في ملف من ألف صفحة بيقرا الملف مليون مرة تقريبًا (وده اللي وقّع السويت
    على ويندوز: pdfminer قعد يفكّ ضغط لحد ما الـtimeout ضرب). الدالة دي بتمشي
    مرة واحدة وترجّع الكل.
    """
    from pdfminer.high_level import extract_pages  # noqa: PLC0415 - pdfminer عند الطلب

    heights = [info.height for info in pages_info(path)]
    out: list[list[Word]] = []
    for number, layout in enumerate(extract_pages(str(path))):
        height = heights[number] if number < len(heights) else 0.0
        out.append(_layout_words(layout, height))
    return out


def _layout_text_blocks(layout: Any, page_height: float) -> list[TextBlock]:
    """بلوكات صفحة من pdfminer، ومعاها الحروف اللي بره السطور.

    البلوكات العادية بتيجي من `LTTextBox` زي ما هي. الحروف اللي pdfminer
    مابيبنيش منها سطور (طبقة جوه Form XObject مقلوب) بتتحوّل سطور هنا، عشان
    النص مايضيعش من مسار الحقول كمان مش من مسار الكلمات بس.
    """
    from pdfminer.layout import LTChar, LTImage, LTTextBox, LTTextLine  # noqa: PLC0415

    blocks: list[TextBlock] = []
    inside: set[int] = set()
    for element in _walk(layout):
        if isinstance(element, LTImage):
            x0, y0, x1, y1 = (float(value) for value in element.bbox)
            blocks.append(
                TextBlock(kind="image", bbox=(x0, page_height - y1, x1, page_height - y0))
            )
        elif isinstance(element, LTTextBox):
            blocks.extend(_text_blocks(element, page_height))
            for line in element:
                if isinstance(line, LTTextLine):
                    for character in line:
                        if isinstance(character, LTChar):
                            inside.add(id(character))
    orphans = [
        character
        for character in _walk(layout)
        if isinstance(character, LTChar)
        and id(character) not in inside
        and character.get_text().strip()
    ]
    blocks.extend(_orphan_blocks(orphans, page_height))
    return blocks


def _orphan_blocks(characters: list[Any], page_height: float) -> list[TextBlock]:
    """بلوكات من حروف مش جوه أي سطر، سطر بسطر."""
    rows: list[list[Word]] = []
    for character in characters:
        word = _character_word(character, page_height)
        centre = (word.y0 + word.y1) / 2
        height = max(word.y1 - word.y0, 0.1)
        if rows and abs(centre - _row_centre(rows[-1])) <= _LINE_CENTRE_SHARE * height:
            rows[-1].append(word)
        else:
            rows.append([word])
    lines: list[TextLine] = []
    for row in rows:
        current: list[Word] = []
        words: list[Word] = []
        for word in row:
            if current and _horizontal_gap(current[-1], word) > _ORPHAN_GAP:
                words.append(_merge(current))
                current = []
            current.append(word)
        if current:
            words.append(_merge(current))
        if not words:
            continue
        top = min(word.y0 for word in words)
        bottom = max(word.y1 for word in words)
        size = round(max(bottom - top, 0.1), 2)
        lines.append(
            TextLine(
                bbox=(min(word.x0 for word in words), top, max(word.x1 for word in words), bottom),
                spans=tuple(
                    TextSpan(
                        text=word.text,
                        font="",
                        size=size,
                        bbox=(word.x0, word.y0, word.x1, word.y1),
                    )
                    for word in words
                ),
            )
        )
    if not lines:
        return []
    return [_text_block(lines)]


def _text_block(lines: list[TextLine]) -> TextBlock:
    """بلوك نص من سطوره."""
    return TextBlock(
        kind="text",
        bbox=(
            min(line.bbox[0] for line in lines),
            min(line.bbox[1] for line in lines),
            max(line.bbox[2] for line in lines),
            max(line.bbox[3] for line in lines),
        ),
        lines=tuple(lines),
    )
