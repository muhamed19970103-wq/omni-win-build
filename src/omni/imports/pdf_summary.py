"""Read the printed opening and closing balances of a statement, or say why not.

A statement's summary panel is not a movement table: it sits above the ruled
grid, its columns are not the movement columns, and its two money values are
labelled. Treating those values as movements doubles the statement; deriving
them from the first and last row is a guess wearing a number's clothes. So they
are read here from their own labels and their own columns, and when that cannot
be done the panel is reported as unproven instead of filled in.

The same module lists money lines that sit outside every detected grid. Those
are the lines that could be an omitted movement, and they are surfaced, never
dropped and never turned into rows.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from omni.extract.normalize import normalize_text
from omni.extract.pdf import open_document
from omni.extract.tables import detect_page_tables
from omni.extract.text_order import ARABIC_LETTER, word_in_logical_order
from omni.pdf.document import Page

#: الصيغ اللي بيظهر بيها العنوان في كشوف البنوك (عربي وإنجليزي).
_OPENING_LABELS: tuple[str, ...] = (
    "الرصيد الافتتاحي",
    "الرصيد الافتتاحى",
    "رصيد افتتاحي",
    "الرصيد السابق",
    "opening balance",
    "balance brought forward",
)
_CLOSING_LABELS: tuple[str, ...] = (
    "الرصيد الختامي",
    "الرصيد الختامى",
    "رصيد ختامي",
    "الرصيد النهائي",
    "closing balance",
    "balance carried forward",
)

#: رقم مبلغ: فاصلة آلاف وكسر عشري، وبأقواس أو سالب في الآخر.
_AMOUNT = re.compile(r"^\(?\s*-?\d[\d,]*(?:\.\d{1,2})?\s*\)?-?$")
#: حروف عربية: بتحكم اتجاه قراءة السطر.
_ARABIC = ARABIC_LETTER
#: شكل تاريخ في طبقة النص: سنة-شهر-يوم أو يوم/شهر/سنة.
_DATEISH = re.compile(r"\d{4}-\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}")
#: الكلمة الواحدة تعتبر على نفس سطر العنوان لو فرق الأساس أقل من ده (نقاط).
_SAME_LINE = 2.5
#: أقصى مسافة رأسية بين العنوان والقيمة اللي تحته (نسبة من ارتفاع سطر العنوان).
_VALUE_BELOW_SHARE = 3.5
#: أقل طول لكلمة تاريخ كاملة (سنة-شهر-يوم) قبل ما تتحسب تاريخ.
_DATE_MIN_CHARS = 8
#: تلات مبالغ على سطر واحد = صف حركة حتى لو مفيش تاريخ مقروء.
_THREE_AMOUNTS = 3
#: أقل مسافة أفقية بين سطرين مختلفين عشان مايتخلطوش.
_ROW_GAP_MIN = 4.0


@dataclass(frozen=True)
class PdfBoundary:
    """رصيد مطبوع، مقروء من عنوانه وعموده."""

    kind: str
    value: Decimal
    label: str
    page: int
    column: tuple[float, float]


@dataclass(frozen=True)
class PdfBoundaries:
    """الرصيدان المطبوعان، أو أسباب عدم إثباتهما."""

    opening: PdfBoundary | None
    closing: PdfBoundary | None
    problems: tuple[str, ...]
    outside: tuple[str, ...] = ()

    @property
    def complete(self) -> bool:
        """الرصيدان الاتنين مقروءين من عنوانيهما."""
        return self.opening is not None and self.closing is not None


@dataclass(frozen=True)
class PdfCoverage:
    """تغطية الصفحات: كل صفحة عدّت، والسلسلة بينهم متصلة، ولا صفحة ساقطة."""

    per_page: tuple[tuple[int, int], ...]
    total: int
    chain_links: int
    problems: tuple[str, ...]

    @property
    def complete(self) -> bool:
        """كل الصفحات فيها حركات، والمجموع مطابق، والسلسلة متصلة."""
        return not self.problems


@dataclass(frozen=True)
class BoundaryCheck:
    """مقارنة الرصيدين المطبوعين بأول وآخر حركة بالترتيب الزمني."""

    opening_expected: Decimal | None
    closing_expected: Decimal | None
    opening_matches: bool
    closing_matches: bool

    @property
    def matches(self) -> bool:
        """الاتنين مطابقين — الشرط الوحيد اللي يسمح بالمطابقة."""
        return self.opening_matches and self.closing_matches


#: لام-ألف في الشكل التقديمي بتتفتح حرفين، فالعنوان المقلوب بيطلع «االفتتاحي».
_DOUBLE_ALEF = re.compile("ا{2,}")


def _canonical(text: str) -> tuple[str, str]:
    """شكلان للمقارنة: الكلمة زي ما هي، والكلمة في ترتيبها المنطقي.

    الكشوف بترسم العربي بصريًا، ولام-ألف بتوصل شكلًا واحدًا؛ العكس الخام قبل
    التطبيع هو اللي بيرجّع «الافتتاحي» صح بدل «الفتتاحي».
    """
    plain = _DOUBLE_ALEF.sub("ا", normalize_text(text))
    logical = normalize_text(word_in_logical_order(text, right_to_left=True, drawn_backwards=True))
    return plain, _DOUBLE_ALEF.sub("ا", logical)


@dataclass(frozen=True)
class _Word:
    text: str
    x0: float
    x1: float
    y: float
    height: float


def _words(page: Page) -> list[_Word]:
    """كلمات الصفحة بصناديقها، من غير كلمات فاضية."""
    found: list[_Word] = []
    for entry in page.get_text("words"):
        text = str(entry[4]).strip()
        if not text:
            continue
        found.append(
            _Word(
                text=text,
                x0=float(entry[0]),
                x1=float(entry[2]),
                y=float(entry[1]),
                height=max(float(entry[3]) - float(entry[1]), 0.1),
            )
        )
    return found


def _lines(words: list[_Word]) -> list[list[_Word]]:
    """الكلمات مجمّعة سطورًا بأساسها، وكل سطر مرتّب من اليمين للشمال."""
    rows: list[list[_Word]] = []
    for word in sorted(words, key=lambda item: (item.y, item.x0)):
        if rows and abs(word.y - rows[-1][0].y) <= _SAME_LINE:
            rows[-1].append(word)
        else:
            rows.append([word])
    return rows


def _label_at(row: list[_Word], labels: tuple[str, ...]) -> tuple[str, float, float] | None:
    """عنوان في سطر، بالاتجاه اللي السطر مكتوب بيه.

    العربي بيتقرا من اليمين، والإنجليزي من الشمال؛ خلط الاتجاهين على نفس السطر
    بيلزق «الرصيد» بتاع عمود في «الافتتاحي» بتاع عمود تاني ويطلع عنوان وهمي.
    """
    arabic = any(ARABIC_LETTER.search(word.text) for word in row)
    ordered = list(reversed(row)) if arabic else row
    return _label_in_order(ordered, labels)


def _label_in_order(row: list[_Word], labels: tuple[str, ...]) -> tuple[str, float, float] | None:
    """عنوان في سطر: نصه، وحدوده الأفقية — العنوان ممكن يكون أكتر من كلمة."""
    plain = [_canonical(word.text) for word in row]
    for start in range(len(row)):
        joined = ""
        for end in range(start, len(row)):
            joined = f"{joined} {plain[end][0]}".strip()
            flipped = " ".join(item[1] for item in plain[start : end + 1])
            if joined in labels or flipped in labels:
                span = row[start : end + 1]
                return (
                    " ".join(word.text for word in span),
                    min(word.x0 for word in span),
                    max(word.x1 for word in span),
                )
            if not any(label.startswith(joined) or label.startswith(flipped) for label in labels):
                break
    return None


def _value_below(
    row: list[_Word], span: tuple[float, float], rows: list[list[_Word]]
) -> str | None:
    """قيمة العنوان: الكلمة اللي تحته في نفس عموده، مش أي رقم في السطر اللي بعده."""
    index = rows.index(row)
    low, high = span
    height = max(word.height for word in row)
    for below in rows[index + 1 :]:
        gap = below[0].y - row[0].y
        if gap <= 0:
            continue
        if gap > height * _VALUE_BELOW_SHARE:
            return None
        inside = [word for word in below if low - 2.0 <= (word.x0 + word.x1) / 2 <= high + 2.0]
        if len(inside) == 1 and _AMOUNT.match(normalize_text(inside[0].text).replace(",", "")):
            return inside[0].text
        if inside:
            return None
        if gap > _ROW_GAP_MIN:
            return None
    return None


def _amount(text: str) -> Decimal | None:
    """مبلغ من نص مطبوع، أو None لو مش مبلغ."""
    cleaned = normalize_text(text).replace(",", "").strip()
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    cleaned = cleaned.strip("()")
    if cleaned.endswith("-"):
        negative, cleaned = True, cleaned[:-1]
    try:
        value = Decimal(cleaned)
    except (InvalidOperation, ValueError):
        return None
    if not value.is_finite():
        return None
    return -value if negative else value


def _money_like(text: str) -> bool:
    """مبلغ مطبوع بفاصلة أو كسر عشري — «07» و«2024» في سطر تاريخ مش مبالغ."""
    cleaned = normalize_text(text).replace(",", "")
    return ("." in text or "," in text) and bool(_AMOUNT.match(cleaned))


def _grid_top(page: Page, number: int) -> float | None:
    """أعلى شبكة حركات في الصفحة، عشان الكارت لازم يبقى فوقها."""
    tables = detect_page_tables(page, number)
    if not tables:
        return None
    return min(table.bbox.y0 for table in tables)


def _panel_boundaries(
    words: list[_Word], grid_top: float | None, number: int
) -> tuple[list[PdfBoundary], list[str]]:
    """الرصيدان اللي فوق الشبكة بعنوانيهما، وأسباب الرفض."""
    rows = _lines(words)
    found: list[PdfBoundary] = []
    problems: list[str] = []
    for row in rows:
        if grid_top is not None and row[0].y >= grid_top:
            continue
        for kind, labels in (("opening", _OPENING_LABELS), ("closing", _CLOSING_LABELS)):
            hit = _label_at(
                row, tuple(_DOUBLE_ALEF.sub("ا", normalize_text(label)) for label in labels)
            )
            if hit is None:
                continue
            label, low, high = hit
            printed = _value_below(row, (low, high), rows)
            if printed is None:
                problems.append(f"the {kind} label has no printed value under it")
                continue
            value = _amount(printed)
            if value is None:
                problems.append(f"the {kind} value under its label is not a number")
                continue
            found.append(PdfBoundary(kind, value, label, number, (low, high)))
    openings = [item for item in found if item.kind == "opening"]
    closings = [item for item in found if item.kind == "closing"]
    for opening in openings:
        for closing in closings:
            if opening.column[0] < closing.column[1] and closing.column[0] < opening.column[1]:
                problems.append(
                    "the opening and closing labels share one column; the panel is ambiguous"
                )
                return [], problems
    return found, problems


def _outside_lines(
    words: list[_Word], page: Page, number: int, panel: list[PdfBoundary]
) -> list[str]:
    """سطور فيها أكتر من مبلغ وبره كل الشبكات: مرشحة لحركة ضايعة، بتتعرض مش بتتخمّن."""
    tables = detect_page_tables(page, number)
    boxes = [(table.bbox.x0, table.bbox.y0, table.bbox.x1, table.bbox.y1) for table in tables]
    panel_values = {boundary.value for boundary in panel}
    found: list[str] = []
    for row in _lines(words):
        centre = row[0].y
        if any(low <= centre <= high for _x0, low, _x1, high in boxes):
            continue
        texts = [word.text for word in row]
        amounts = [
            value
            for text, value in ((text, _amount(text)) for text in texts)
            if value is not None and _money_like(text)
        ]
        if len(amounts) < 2:  # noqa: PLR2004 - مبلغين على سطر = شكل حركة
            continue
        if panel_values & set(amounts):
            continue
        if (
            any(_DATEISH.search(normalize_text(text)) for text in texts)
            or len(amounts) >= _THREE_AMOUNTS
        ):
            found.append(" ".join(texts))
    return found


def beside_row_dates(source: str | Path) -> dict[int, list[str]]:
    """تواريخ مرسومة بجوار صفوفها بره الخلية المخططة، صفحة صفحة وبترتيب الصفوف.

    القاعدة نفسها اللي في DF-276: الحكم هندسة الخانة — سطر واحد، وتاريخ واحد،
    وجنب الشبكة. مش بناخد تاريخ من عمود تاني ولا بنخمّنه من الرصيد. اللي
    بيتقرا هنا بيتحط في صفه وبيفضل متعلَّم للمراجعة، ومابيدخلش المطابقة.
    """
    path = Path(source)
    document = open_document(path)
    found: dict[int, list[str]] = {}
    try:
        for number in range(document.page_count):
            page = document[number]
            tables = detect_page_tables(page, number)
            if not tables:
                continue
            boxes = [
                (table.bbox.x0, table.bbox.y0, table.bbox.x1, table.bbox.y1) for table in tables
            ]
            heights = sorted(box[3] - box[1] for box in boxes)
            margin = (heights[0] if heights else 20.0) * 0.5
            dates: list[str] = []
            for row in _lines(_words(page)):
                centre = row[0].y
                band = next(
                    ((low, high) for _x0, low, _x1, high in boxes if low <= centre <= high),
                    None,
                )
                if band is None:
                    continue
                text = next(
                    (
                        word.text
                        for word in row
                        if _DATEISH.search(normalize_text(word.text))
                        and len(word.text) >= _DATE_MIN_CHARS
                    ),
                    None,
                )
                if text is None:
                    continue
                left = min(box[0] for box in boxes)
                right = max(box[2] for box in boxes)
                inside = any(
                    box[0] - 2.0 <= (word.x0 + word.x1) / 2 <= box[2] + 2.0
                    for word in row
                    if _DATEISH.search(normalize_text(word.text))
                    for box in boxes
                )
                if inside:
                    continue
                beside = any(word.x1 <= left + margin or word.x0 >= right - margin for word in row)
                if beside:
                    dates.append(text)
            if dates:
                found[number] = dates
    finally:
        document.close()
    return found


def read_statement_boundaries(source: str | Path) -> PdfBoundaries:
    """اقرا الرصيدين المطبوعين من كارت الملخص، وسمّي أسباب عدم الإثبات.

    مفيش استنتاج من الصفوف: القيمة لازم تكون تحت عنوانها في عمودها وفوق شبكة
    الحركات. أكتر من عنوان لنفس الرصيد = غموض، ومفيش رقم.
    """
    path = Path(source)
    document = open_document(path)
    problems: list[str] = []
    outside: list[str] = []
    openings: list[PdfBoundary] = []
    closings: list[PdfBoundary] = []
    try:
        for number in range(document.page_count):
            page = document[number]
            words = _words(page)
            if not words:
                continue
            found, page_problems = _panel_boundaries(words, _grid_top(page, number), number)
            problems.extend(page_problems)
            openings.extend(item for item in found if item.kind == "opening")
            closings.extend(item for item in found if item.kind == "closing")
            outside.extend(_outside_lines(words, page, number, found))
            if openings and closings:
                break
    finally:
        document.close()
    if len(openings) > 1:
        problems.append(f"{len(openings)} opening-balance labels found; the panel is ambiguous")
    if len(closings) > 1:
        problems.append(f"{len(closings)} closing-balance labels found; the panel is ambiguous")
    if not openings:
        problems.append("no labelled opening balance above the movement grid")
    if not closings:
        problems.append("no labelled closing balance above the movement grid")
    return PdfBoundaries(_only(openings), _only(closings), tuple(problems), tuple(outside))


def _only(items: list[Any]) -> Any | None:
    """العنصر الوحيد لو فيه واحد بس، وإلا مفيش — غموض مش تخمين."""
    return items[0] if len(items) == 1 else None


def read_page_coverage(
    blocks: Sequence[object], review: object, page_count: int | None = None
) -> PdfCoverage:
    """عدّ الحركات صفحة صفحة، ووصّل آخر صف في كل صفحة بأول صف في اللي بعدها.

    التغطية مش «الكشف اتقرا»: التغطية إن كل صفحة فيها حركات، ومجموع اللي فيها
    بيساوي اللي اتقرا، والسلسلة بين آخر صف في الصفحة وأول صف في اللي بعدها
    متصلة. صفحة فاضية أو سلسلة مكسورة = الكشف مش متغطي، والمطابقة ما تتفتحش.
    """
    problems: list[str] = []
    per_page: list[tuple[int, int]] = []
    counted = 0
    for block in blocks:
        pages = tuple(getattr(block, "pages", ()) or ())
        rows = list(getattr(block, "rows", []) or [])
        page = pages[0] if pages else -1
        movement_rows = sum(1 for row in rows if any(str(cell).strip() for cell in row))
        if not movement_rows:
            problems.append(f"page {page + 1} has no movement rows")
        per_page.append((page, movement_rows))
        counted += movement_rows
    entries = list(getattr(review, "entries", ()) or ())
    read_rows = sum(1 for entry in entries if entry is not None)
    if counted != len(entries):
        problems.append(f"the pages hold {counted} rows but the review read {len(entries)}")
    if read_rows != len(entries):
        problems.append(f"{len(entries) - read_rows} row(s) could not be read")
    breaks = getattr(review, "balance_breaks", 0)
    if breaks:
        problems.append(f"{breaks} balance break(s) across the pages")
    if page_count is not None:
        seen = {page for page, _ in per_page}
        for page in range(page_count):
            if page not in seen:
                problems.append(f"page {page + 1} has no movement table at all")
    pages_seen = [page for page, _ in per_page]
    if pages_seen != sorted(pages_seen):
        problems.append("the pages arrived out of order")
    chain_links = max(len(per_page) - 1, 0) if not breaks else 0
    return PdfCoverage(tuple(per_page), counted, chain_links, tuple(problems))


def statement_rows_from_pdf(boundaries: PdfBoundaries, review: object) -> list[tuple[object, ...]]:
    """صفوف الكشف للشاشة والمطابقة: الافتتاحي والختامي من الكارت، والحركات بينهم.

    الرصيدان المطبوعان بيدخلوا كصفَّي «رصيد افتتاحي» و«رصيد ختامي» — نفس الشكل
    اللي `fiscal.bank` بيفهمه من كشف إكسل. الحركات بتترتّب تصاعديًا بالتاريخ،
    والافتتاحي بيتحط قبل أول حركة والختامي بعد آخرها.
    """
    from omni.imports.statement import (  # noqa: PLC0415 - تفادي حلقة الاستيراد
        CLOSING_DESCRIPTION,
        OPENING_DESCRIPTION,
        _row,
    )

    movements = list(getattr(review, "rows", ()) or ())
    if not movements:
        return []
    ordered = list(reversed(movements)) if getattr(review, "descending", False) else list(movements)
    rows: list[tuple[object, ...]] = []
    if boundaries.opening is not None:
        rows.append(
            _row(
                day=ordered[0].day.isoformat(),
                reference=None,
                debit=None,
                credit=None,
                description=OPENING_DESCRIPTION,
                counterparty=None,
                balance=boundaries.opening.value,
                currency=None,
            )
        )
    for movement in ordered:
        rows.append(
            _row(
                day=movement.day.isoformat(),
                reference=None,
                debit=movement.debit if movement.debit else None,
                credit=movement.credit if movement.credit else None,
                description=movement.description,
                counterparty=None,
                balance=movement.balance,
                currency=None,
            )
        )
    if boundaries.closing is not None:
        rows.append(
            _row(
                day=ordered[-1].day.isoformat(),
                reference=None,
                debit=None,
                credit=None,
                description=CLOSING_DESCRIPTION,
                counterparty=None,
                balance=boundaries.closing.value,
                currency=None,
            )
        )
    return rows


def check_boundaries(boundaries: PdfBoundaries, review: object) -> BoundaryCheck | None:
    """قارن الرصيدين المطبوعين بأول وآخر حركة في ترتيب الكشف نفسه.

    الترتيب بييجي من الكشف (`descending`) مش من فرز التواريخ: الكشف فيه أكتر من
    حركة في نفس اليوم، وفرز اليوم لوحده بيخلط آخر حركة بأولها. الرصيد
    الافتتاحي = رصيد أول حركة ناقص حركتها، والختامي = رصيد آخر حركة.
    """
    rows = list(getattr(review, "rows", ()) or ())
    movements = [row for row in rows if getattr(row, "balance", None) is not None]
    if not movements or not boundaries.complete:
        return None
    if getattr(review, "descending", False):
        first, last = movements[-1], movements[0]
    else:
        first, last = movements[0], movements[-1]
    opening_expected = first.balance - first.movement
    closing_expected = last.balance
    if boundaries.opening is None or boundaries.closing is None:  # pragma: no cover - guard
        return None
    return BoundaryCheck(
        opening_expected,
        closing_expected,
        boundaries.opening.value == opening_expected,
        boundaries.closing.value == closing_expected,
    )
