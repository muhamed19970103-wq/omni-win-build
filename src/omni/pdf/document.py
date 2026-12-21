"""كائن مستند/صفحة على الطبقة الحرّة — نفس الشكل اللي PyMuPDF كانت بتديه (DF-100).

مسار الاستخراج بيتعامل مع مستند وصفحات: `document[0]`، `page.rect`،
`page.get_text("words")`، `page.get_pixmap(dpi=...)`. الملف ده بيدّي نفس الشكل
من غير PyMuPDF، فالتحويل بيحصل في الطبقة ومش في كل نداء في المسار.

حاجتين متقاسين هنا ومش تفاصيل:

* **الفتح مرة واحدة.** ملف من ألف صفحة بيتفتح مرة، والقراءة بتتقدّم على
  الصفحات بالترتيب من نفس الملف المفتوح. اللي كان بيحصل قبل كده إن كل نداء
  بيفتح الملف من أوله، وده بيخلي قراية ألف صفحة تقرا الملف مليون مرة تقريبًا.
* **القراية عند الطلب.** أول صفحة بتتقرا لوحدها؛ المستند مش بيمشي على كل
  الصفحات عشان يرد على الأولى.
"""

from __future__ import annotations

import functools
import io
import itertools
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

from omni.pdf.reading import (
    _MINIMUM_POINTS,
    PdfReadError,
    _layout_text_blocks,
    _layout_words,
    _walk,
)


def _guarded[T](job: Callable[..., T]) -> Callable[..., T]:
    """أي فشل من مكتبة PDF يطلع `PdfReadError` بدل استثناء خام."""

    @functools.wraps(job)
    def wrapper(self: PdfDocument, *args: Any, **kwargs: Any) -> T:
        try:
            return job(self, *args, **kwargs)
        except PdfReadError:
            raise
        except Exception as error:
            raise PdfReadError(f"الملف مش مقروء: {self.path} ({error})") from error

    return wrapper


class Point:
    """نقطة بالنقاط، بشكل `pymupdf.Point`."""

    __slots__ = ("x", "y")

    def __init__(self, x: float, y: float) -> None:
        """نقطة من إحداثيين."""
        self.x = float(x)
        self.y = float(y)

    def __iter__(self) -> Any:
        """تفكيك `(x, y)` زي ما PyMuPDF بتسمح."""
        yield self.x
        yield self.y

    def __repr__(self) -> str:
        """شكل مقروء."""
        return f"Point({self.x:g}, {self.y:g})"


class Rect:
    """مستطيل بالنقاط، بشكل `pymupdf.Rect` (اللي الكود بيستخدمه: العرض والطول)."""

    __slots__ = ("x0", "x1", "y0", "y1")

    def __init__(self, x0: float, y0: float, x1: float, y1: float) -> None:
        """مستطيل من أربع قيم."""
        self.x0 = float(x0)
        self.y0 = float(y0)
        self.x1 = float(x1)
        self.y1 = float(y1)

    @property
    def width(self) -> float:
        """العرض."""
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        """الطول."""
        return self.y1 - self.y0

    def __iter__(self) -> Any:
        """تفكيك `(x0, y0, x1, y1)`."""
        yield self.x0
        yield self.y0
        yield self.x1
        yield self.y1

    def __repr__(self) -> str:
        """شكل مقروء."""
        return f"Rect({self.x0:g}, {self.y0:g}, {self.x1:g}, {self.y1:g})"


class Pixmap:
    """صورة صفحة مرسومة: بايتات رمادية خام، أو PNG."""

    __slots__ = ("height", "samples", "width")

    def __init__(self, samples: bytes, width: int, height: int) -> None:
        """صورة من بايتاتها ومقاسها بالبكسل."""
        self.samples = samples
        self.width = int(width)
        self.height = int(height)

    def tobytes(self, output: str = "png") -> bytes:
        """الصورة كـPNG (الصيغة الوحيدة اللي المسار بيطلبها)."""
        if output != "png":
            raise ValueError(f"صيغة غير مدعومة: {output}")
        from PIL import Image  # noqa: PLC0415 - عند الرسم بس

        image = Image.frombytes("L", (self.width, self.height), self.samples)
        stream = io.BytesIO()
        image.save(stream, format="PNG")
        return stream.getvalue()


class _DrawingView:
    """شكل `get_drawings()`: قاموس فيه `rect` و`items` (الكود بيقرا بالاسم)."""

    __slots__ = ("_data",)

    def __init__(self, rect: Rect, items: tuple[tuple[Any, ...], ...], line_width: float) -> None:
        """رسم واحد بخطوطه."""
        self._data = {"rect": rect, "items": items, "width": float(line_width)}

    def get(self, name: str, default: Any = None) -> Any:
        """قراءة بالاسم زي القاموس اللي PyMuPDF بترجّعه."""
        return self._data.get(name, default)

    def __getitem__(self, name: str) -> Any:
        """قراءة بالاسم، وبترمي لو الاسم مش موجود زي القاموس."""
        return self._data[name]


class Page:
    """صفحة واحدة من مستند مفتوح: الكلمات والبلوكات والخطوط والرسم."""

    __slots__ = ("_document", "_index")

    def __init__(self, document: PdfDocument, index: int) -> None:
        """صفحة من مستندها ورقمها (يبدأ من صفر زي PyMuPDF)."""
        self._document = document
        self._index = int(index)

    @property
    def number(self) -> int:
        """رقم الصفحة من صفر."""
        return self._index

    @property
    def path(self) -> Path:
        """مسار الملف اللي الصفحة جواه."""
        return self._document.path

    @property
    def index(self) -> int:
        """رقم الصفحة من صفر (نفس `number`، للقراية الأوضح)."""
        return self._index

    @property
    def rect(self) -> Rect:
        """مستطيل الصفحة بعد الدوران."""
        width, height = self._document.page_size(self._index)
        return Rect(0.0, 0.0, width, height)

    @property
    def rotation(self) -> int:
        """دوران الصفحة بالدرجات."""
        return self._document.page_rotation(self._index)

    def get_text(self, option: str = "text") -> Any:
        """نص الصفحة: `text` (الافتراضي)، أو `words`، أو `dict`.

        الافتراضي كان بيقع: `get_text()` بلا وسيط — وهو أول ما حد بيكتبه —
        كان بيرمي «خيار غير مدعوم: text»، والاتنين اللي بعده كانوا شغالين بس.
        """
        if option == "text":
            return self._document.page_text(self._index)
        if option == "words":
            return self._document.page_word_tuples(self._index)
        if option == "dict":
            return self._document.page_text_dict(self._index)
        raise ValueError(f"خيار غير مدعوم: {option}")

    def get_images(self, full: bool = False) -> list[tuple[Any, ...]]:
        """صور الصفحة — الكود بيستخدم العدد بس، فبندّي عنصر لكل صورة."""
        del full  # المعامل موجود عشان التوقيع يطابق اللي الكود بينادي بيه
        return [(index,) for index in range(self._document.page_image_count(self._index))]

    def get_drawings(self) -> list[_DrawingView]:
        """الخطوط والأشكال المتجهة بإحداثيات من فوق لتحت."""
        return self._document.page_drawings(self._index)

    def get_pixmap(self, dpi: int = 300, colorspace: Any = None) -> Pixmap:
        """رسم الصفحة لصورة رمادية بدقة `dpi` (اللون الرمادي هو الوحيد المطلوب)."""
        del colorspace  # الرسم رمادي دايمًا: المسار كله بيطلب رمادي
        return self._document.page_pixmap(self._index, dpi)


#: حالات قفل ملف PDF، بالفرق اللي بيفرق للمستخدم.
PDF_LOCK_OPEN: Final = "open"
PDF_LOCK_PERMISSIONS: Final = "permissions"
PDF_LOCK_PASSWORD: Final = "password"  # noqa: S105 - اسم حالة، مش سر


def pdf_lock(path: str | Path, password: str | None = None) -> str:
    """نوع قفل الملف: مفتوح، أو مشفّر بصلاحيات، أو محمي بكلمة سر.

    `is_encrypted` بترجّع True للحالتين، والمسار كان بيقول للمستخدم «شيل
    الحماية» على كشف بنك مشفّر بصلاحيات — وهو بيفتح عادي من غير كلمة سر.
    السؤال الصح: `decrypt("")` بيرجّع رقم غير صفر (نجح) ولا صفر (كلمة سر
    مطلوبة)؟ والجواب هو اللي بيحدد الرسالة، وبيخلي الملف يتفتح بدل ما يترفض.
    """
    try:
        from pypdf import PdfReader  # noqa: PLC0415 - عند الطلب
    except Exception:  # مفيش pypdf: مش هنقول حاجة مش متأكدين منها
        return PDF_LOCK_OPEN
    try:
        reader = PdfReader(str(path))
    except Exception:
        return PDF_LOCK_OPEN
    if not getattr(reader, "is_encrypted", False):
        return PDF_LOCK_OPEN
    try:
        unlocked = reader.decrypt(password or session_password(path) or "")
    except Exception:
        return PDF_LOCK_PASSWORD
    return PDF_LOCK_PERMISSIONS if unlocked else PDF_LOCK_PASSWORD


def is_password_protected(path: str | Path) -> bool:
    """الملف بيطلب كلمة سر فعلًا؟ (المشفّر بصلاحيات بس مش محمي)."""
    return pdf_lock(path) == PDF_LOCK_PASSWORD


#: كلمة السر اللي نجحت لملف، في الذاكرة بس ولنفس الملف.
#: المفتاح هو الملف نفسه (المسار + الحجم + وقت التعديل): الملف اللي بيتغيّر
#: مابياخدش كلمة سر قديمة. مفيش كتابة على القرص ومفيش لوج — السر ده بتاع
#: المستخدم، وبيعيش في عمر البرنامج بس.
_PASSWORDS: dict[tuple[str, int, int], str] = {}


def _identity(path: str | Path) -> tuple[str, int, int] | None:
    """هوية الملف اللي كلمة السر بتتربط بيها."""
    try:
        target = Path(path)
        stat = target.stat()
        return (str(target.resolve()), int(stat.st_size), int(stat.st_mtime_ns))
    except OSError:
        return None


def remember_password(path: str | Path, password: str | None) -> None:
    """احفظ كلمة سر نجحت، عشان باقي مسارات القراءة في نفس الجلسة تفتح الملف."""
    key = _identity(path)
    if key is None or not password:
        return
    _PASSWORDS[key] = password


def session_password(path: str | Path) -> str | None:
    """كلمة السر اللي المستخدم كتبها للملف ده في الجلسة دي، لو فيه."""
    key = _identity(path)
    return None if key is None else _PASSWORDS.get(key)


class PdfDocument:
    """مستند مفتوح: عدد الصفحات وميتاداتا وصفحات بتتقرا عند الطلب."""

    def __init__(self, path: str | Path, password: str | None = None) -> None:
        """افتح الملف مرة واحدة، وخلي كل قراية بعد كده على نفس المقبض.

        `password` هي كلمة السر اللي المستخدم كتبها في الشاشة لما الملف طلبها.
        من غيرها الملف اللي بيتطلب كلمة سر بيرمي `PdfReadError` زي الأول.
        """
        self.path = Path(path)
        # الكلمة اللي المستخدم كتبها مرة واحدة بتخدم كل قراية بعد كده لنفس
        # الملف: الجداول والصور والـOCR بيفتحوا الملف بأنفسهم، وكل واحد فيهم
        # كان هيسأل تاني لو الكلمة مقصورة على أول نداء.
        self.password = password if password is not None else session_password(self.path)
        if password:
            remember_password(self.path, password)
        self._pdfium: Any = None
        self._reader: Any = None
        self._walker: Any = None
        self._walker_index = 0
        self._layouts: dict[int, Any] = {}
        self._closed = False

    # -- المقابض ---------------------------------------------------------

    def _pdfium_document(self) -> Any:
        """مقبض PDFium واحد للمقاسات والرسم."""
        if self._pdfium is None:
            import pypdfium2 as pdfium  # noqa: PLC0415 - PDFium عند الطلب

            try:
                self._pdfium = pdfium.PdfDocument(str(self.path), password=self.password)
            except Exception as error:
                raise PdfReadError(f"الملف مش PDF مقروء: {self.path} ({error})") from error
        return self._pdfium

    def _pypdf_reader(self) -> Any:
        """مقبض pypdf واحد للبنية والميتاداتا والصور.

        ملف مشفّر بصلاحيات بيرمي من `pages` لحد ما يتفكّ، و`decrypt("")`
        بتفكّه من غير كلمة سر. اللي بيطلب كلمة سر فعلًا بيرجع صفر، وساعتها
        بس بنقول للمستخدم إن الملف محمي.
        """
        if self._reader is None:
            from pypdf import PdfReader  # noqa: PLC0415 - عند الطلب

            try:
                reader = PdfReader(str(self.path))
            except Exception as error:
                raise PdfReadError(f"الملف مش PDF مقروء: {self.path} ({error})") from error
            if getattr(reader, "is_encrypted", False):
                unlocked: Any = 0
                try:
                    unlocked = reader.decrypt(self.password or "")
                except Exception:
                    unlocked = 0
                if not unlocked:
                    raise PdfReadError(f"الملف محمي بكلمة سر: {self.path}")
            self._reader = reader
        return self._reader

    # -- المستند ---------------------------------------------------------

    @property
    @_guarded
    def page_count(self) -> int:
        """عدد الصفحات — وبيسأل pdfium لو pypdf رفض الملف.

        ملف كشف حساب حقيقي كان بيتقرا في مسار PDF→إكسل (pdfium) ويترفض في
        مسار الفتح (pypdf)، والرسالة اللي وصلت للمستخدم كانت «ممكن يكون
        تالف». الاتنين محرّكات لنفس النوع: pypdf للبنية وpdfium للرسم
        والجداول — فلو واحد منهم قرا الملف، الملف مقروء، والفشل بيتقال
        بالسببين لما الاتنين يفشلوا.
        """
        try:
            return len(self._pypdf_reader().pages)
        except Exception as pypdf_error:
            try:
                return len(self._pdfium_document())
            except Exception as pdfium_error:
                raise PdfReadError(
                    f"الملف مش مقروء بأي محرّك: {self.path} "
                    f"(pypdf: {pypdf_error}; pdfium: {pdfium_error})"
                ) from pdfium_error

    @property
    def needs_pass(self) -> bool:
        """هل الملف مشفّر بكلمة سر."""
        try:
            return bool(self._pypdf_reader().is_encrypted)
        except Exception:
            return False

    @property
    def metadata(self) -> dict[str, str]:
        """الميتاداتا كنص، والقيم الفاضية بتتشال."""
        try:
            raw = self._pypdf_reader().metadata or {}
        except Exception:
            return {}
        out: dict[str, str] = {}
        for key, value in raw.items():
            if value in (None, ""):
                continue
            out[str(key).lstrip("/")] = str(value)
        return out

    @property
    def is_form_pdf(self) -> bool:
        """هل فيه نموذج تفاعلي (`/AcroForm`)."""
        try:
            root = self._pypdf_reader().trailer["/Root"]
        except Exception:
            return False
        return "/AcroForm" in root

    def __len__(self) -> int:
        """عدد الصفحات."""
        return self.page_count

    def __getitem__(self, index: int) -> Page:
        """صفحة برقمها من صفر."""
        if index < 0:
            index += self.page_count
        if not 0 <= index < self.page_count:
            raise IndexError(f"الصفحة {index} مش موجودة في {self.path}")
        return Page(self, index)

    def close(self) -> None:
        """اقفل المقابض اللي اتفتحت."""
        if self._closed:
            return
        self._closed = True
        if self._pdfium is not None:
            try:
                self._pdfium.close()
            finally:
                self._pdfium = None
        self._layouts.clear()
        self._walker = None

    def __enter__(self) -> PdfDocument:
        """استخدام مع `with`."""
        return self

    def __exit__(self, *_: object) -> None:
        """اقفل عند الخروج."""
        self.close()

    # -- الصفحة ----------------------------------------------------------

    @_guarded
    def page_size(self, index: int) -> tuple[float, float]:
        """عرض وطول الصفحة بالنقاط بعد الدوران."""
        page = self._pdfium_document()[index]
        width, height = page.get_size()
        if int(page.get_rotation()) % 180:
            width, height = height, width
        return float(width), float(height)

    @_guarded
    def page_rotation(self, index: int) -> int:
        """دوران الصفحة بالدرجات."""
        try:
            return int(self._pdfium_document()[index].get_rotation()) % 360
        except Exception:
            return 0

    def page_image_count(self, index: int) -> int:
        """عدد صور الصفحة."""
        try:
            return len(list(self._pypdf_reader().pages[index].images))
        except Exception:
            return 0

    @_guarded
    def _layout(self, index: int) -> Any:
        """تخطيط صفحة من pdfminer، من ماشية واحدة بتتقدّم بالترتيب.

        الماشية بتتفضّل عشان القراية المتتابعة تبقى مرة واحدة على الملف: طلب
        الصفحة اللي بعدها بيكمّل، وطلب صفحة فاتت بيبدأ الماشية من الأول.
        """
        cached = self._layouts.get(index)
        if cached is not None:
            return cached
        from pdfminer.high_level import extract_pages  # noqa: PLC0415 - pdfminer عند الطلب

        if self._walker is None or index < self._walker_index:
            # كلمة السر بتوصل لpdfminer كمان: الملف اللي بيتطلب كلمة سر بيرمي
            # `PDFPasswordIncorrect` (نص فاضي) من غيرها، والرسالة كانت بتقول
            # «الملف مش مقروء ()» على ملف سليم المستخدم لسه كاتب كلمته.
            self._walker = extract_pages(str(self.path), password=self.password or "")
            self._walker_index = 0
        for number, layout in enumerate(self._walker, start=self._walker_index):
            self._layouts[number] = layout
            self._walker_index = number + 1
            if number == index:
                return layout
        raise PdfReadError(f"الصفحة {index} مش موجودة في {self.path}")

    @_guarded
    def page_text(self, index: int) -> str:
        """نص الصفحة كله كسطر واحد، زي `get_text()` في pdfplumber."""
        blocks = _layout_text_blocks(self._layout(index), self.page_size(index)[1])
        return "\n".join(
            "".join(span.text for span in line.spans) for block in blocks for line in block.lines
        )

    @_guarded
    def page_word_tuples(self, index: int) -> list[tuple[float, float, float, float, str]]:
        """كلمات الصفحة كصفوف `(x0, y0, x1, y1, نص)` زي `get_text("words")`."""
        height = self.page_size(index)[1]
        return [
            (word.x0, word.y0, word.x1, word.y1, word.text)
            for word in _layout_words(self._layout(index), height)
        ]

    @_guarded
    def page_text_dict(self, index: int) -> dict[str, Any]:
        """الصفحة كبلوكات وسطور وقطع، بشكل `get_text("dict")`."""
        height = self.page_size(index)[1]
        blocks: list[dict[str, Any]] = []
        for block in _layout_text_blocks(self._layout(index), height):
            blocks.append(
                {
                    "type": 1 if block.kind == "image" else 0,
                    "bbox": tuple(block.bbox),
                    "lines": [
                        {
                            "bbox": tuple(line.bbox),
                            "dir": tuple(line.direction),
                            "spans": [
                                {
                                    "text": span.text,
                                    "font": span.font,
                                    "size": span.size,
                                    "bbox": tuple(span.bbox),
                                    "color": span.color,
                                }
                                for span in line.spans
                            ],
                        }
                        for line in block.lines
                    ],
                }
            )
        return {"blocks": blocks}

    @_guarded
    def page_drawings(self, index: int) -> list[_DrawingView]:
        """الخطوط المتجهة كخطوط بين نقط متتالية، بشكل `get_drawings()`."""
        from pdfminer.layout import LTCurve  # noqa: PLC0415

        height = self.page_size(index)[1]
        found: list[_DrawingView] = []
        for element in _walk(self._layout(index)):
            if not isinstance(element, LTCurve):
                continue
            points = [Point(x, height - float(y)) for x, y in element.pts]
            if len(points) < _MINIMUM_POINTS:
                continue
            xs = [point.x for point in points]
            ys = [point.y for point in points]
            items = tuple(("l", start, end) for start, end in itertools.pairwise(points))
            found.append(
                _DrawingView(
                    Rect(min(xs), min(ys), max(xs), max(ys)),
                    items,
                    float(getattr(element, "linewidth", 1.0) or 1.0),
                )
            )
        return found

    @_guarded
    def page_pixmap(self, index: int, dpi: int = 300) -> Pixmap:
        """رسم الصفحة لصورة رمادية بالدقة المطلوبة."""
        import numpy as np  # noqa: PLC0415 - مصفوفة الصورة

        page = self._pdfium_document()[index]
        bitmap = page.render(scale=dpi / 72, grayscale=True)
        array = bitmap.to_numpy()
        height, width = array.shape[:2]
        return Pixmap(np.ascontiguousarray(array).tobytes(), int(width), int(height))
