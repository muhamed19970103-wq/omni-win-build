"""Document extractors: invoices, receipts, bank statements.

Each extractor is a label vocabulary plus a validator. The label finds the value;
the validator decides whether the value can be trusted, because an invoice whose
line items do not add up to its subtotal is a misread, not a discount. Nothing
here invents a field: a field that was not found is absent, and the review queue
says so.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from contextvars import ContextVar
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import product
from typing import Any, Final

from omni.extract.models import BBox, ExtractedValue, TableGrid, TextLine
from omni.extract.normalize import (
    ARABIC_INDIC,
    EXTENDED_ARABIC_INDIC,
    digits_in,
    fold_digits,
    normalize_text,
    parse_amount,
    parse_date_as_written,
    parse_date_iso,
    reversed_arabic_amount,
    similarity,
    to_arabic_indic,
)

LABEL_TOLERANCE = 0.85
AMOUNT_TOLERANCE = Decimal("0.02")
DATE_FIELDS = {"date"}
AMOUNT_FIELDS = {
    "subtotal",
    "tax",
    "total",
    "opening_balance",
    "closing_balance",
    "amount",
    "balance",
}
REFERENCE_FIELDS = {"invoice_number", "account", "receipt_number"}

FIELD_LABELS: dict[str, tuple[str, ...]] = {
    "invoice_number": (
        "رقم الفاتوره",
        "فاتوره رقم",
        "رقم الفاتورة",
        "invoice no",
        "invoice number",
        "inv no",
        "invoice #",
    ),
    "receipt_number": ("رقم الايصال", "رقم الإيصال", "receipt no", "receipt number", "ticket no"),
    "date": (
        "تاريخ الفاتوره",
        "التاريخ",
        "تاريخ",
        "تاريخ الاصدار",
        "تاريخ التقديم",
        "invoice date",
        "date",
    ),
    "vendor": ("اسم الشركه", "البائع", "المورد", "seller", "vendor", "supplier", "from"),
    "customer": ("اسم العميل", "العميل", "المشتري", "customer", "bill to", "client"),
    "subtotal": (
        "المجموع الفرعي",
        "الاجمالي قبل الضريبه",
        "الاجمالي قبل الضريبة",
        # The Egyptian Tax Authority's invoice template prints its totals under
        # these captions, and none of them carries the word the vocabulary had.
        "اجمالي المبيعات",
        "اجمالي المبيعات قبل الضريبه",
        "subtotal",
        "sub total",
        "net total",
        "total before tax",
    ),
    "tax": ("ضريبه القيمه المضافه", "الضريبه", "ضريبة", "vat", "tax"),
    "total": (
        "المجموع الكلي",
        "الاجمالي المستحق",
        "الاجمالي",
        "الإجمالي",
        # The same template calls the grand total «اجمالي المبلغ».
        "اجمالي المبلغ",
        "grand total",
        "total",
        "amount due",
    ),
    "account": ("رقم الحساب", "الحساب", "account number", "account no", "account", "iban"),
    "opening_balance": (
        "الرصيد الافتتاحي",
        "رصيد اول المده",
        "opening balance",
        "balance brought forward",
        "brought forward",
    ),
    "closing_balance": (
        "الرصيد الختامي",
        "رصيد اخر المده",
        "closing balance",
        "balance carried forward",
        "carried forward",
    ),
    "merchant": ("اسم المتجر", "المتجر", "التاجر", "merchant", "store", "shop"),
}

FORM_ALIASES: dict[str, str] = {
    "invoice_no": "invoice_number",
    "invoice_number": "invoice_number",
    "inv_no": "invoice_number",
    "total": "total",
    "amount": "total",
    "date": "date",
    "invoice_date": "date",
}

DOCUMENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "invoice": ("فاتوره", "فاتورة", "invoice", "ضريبه القيمه المضافه", "vat"),
    "receipt": ("ايصال", "إيصال", "receipt", "cash memo"),
    "bank_statement": ("كشف حساب", "bank statement", "account statement", "رصيد افتتاحي"),
}

#: كلمات بترجّح النوع لما مفيش أي دليل أقوى: «الإجمالي» لوحده مش دليل فاتورة
#: (كل تقرير فيه إجمالي)، لكن مستند ممسوح نصه كله «Total ١٢٠.٠٠» ورقه بيحصّل.
#: فبتتحسب بس لما كل الأنواع تطلع صفر — عشان ما تغلبش كلمة «إيصال» في إيصال.
DOCUMENT_WEAK_KEYWORDS: dict[str, tuple[str, ...]] = {
    "invoice": ("اجمالي", "الإجمالي", "total"),
}

TABLE_COLUMN_HINTS: dict[str, tuple[str, ...]] = {
    "quantity": ("الكميه", "الكمية", "qty", "quantity", "عدد"),
    "unit_price": ("سعر الوحده", "سعر الوحدة", "unit price", "price", "السعر"),
    "amount": ("القيمه", "القيمة", "الاجمالي", "الإجمالي", "amount", "total", "value"),
    "description": ("البيان", "الوصف", "الصنف", "description", "item", "product"),
    "debit": ("مدين", "debit", "withdrawal", "سحب"),
    "credit": ("دائن", "credit", "deposit", "ايداع"),
    "balance": ("الرصيد", "balance"),
}


@dataclass(frozen=True, slots=True)
class FieldHit:
    """A label match: which line, which label, and the value taken from it."""

    field: str
    label: str
    value: str
    line: TextLine
    score: float


def _bare(text: str) -> str:
    """Letters and digits only, so punctuation glued to a caption cannot hide it.

    A template prints the caption and its currency as ``اجمالي المبيعات (ج.م)``,
    and a shaping engine hands that back with the words in visual order and the
    brackets stuck to them - ``(ج.م )المبيعات اجمالي``. Neither the spaced nor
    the space-free comparison finds a two-word caption in that, so the caption is
    compared here with everything but its letters and digits removed.
    """
    return re.sub(r"[^0-9a-z\u0621-\u064a]+", "", normalize_text(text))


def _contains_label(text: str, label: str) -> tuple[bool, float]:
    """Does this line carry the label, as a whole word sequence?

    Whole-word matching matters: "total" appears inside "subtotal", and matching
    it would read a subtotal as a grand total.
    """
    haystack = normalize_text(text)
    needle = normalize_text(label)
    if not needle:
        return False, 0.0
    squashed = haystack.replace(" ", "")
    squashed_needle = needle.replace(" ", "")
    position = squashed.find(squashed_needle) if squashed_needle else -1
    if position >= 0 and not squashed[position - 1 : position].isalpha():
        return True, 0.95
    words = needle.split()
    if len(words) > 1:
        # Only a multi-word caption is compared this way: stripping the spaces
        # from a one-word label would match "total" inside "subtotal", which is
        # the whole reason the label is matched as a word sequence.
        bare_needle = _bare(label)
        if bare_needle and bare_needle in _bare(text):
            return True, 0.95
        haystack_words = haystack.split()
        if len(haystack_words) > 1 and bare_needle in _bare(" ".join(reversed(haystack_words))):
            return True, 0.95
    variants = [haystack, haystack[::-1]]
    if len(haystack.split()) > 1:
        variants.append(" ".join(reversed(haystack.split())))
    for candidate in variants:
        start = 0
        while True:
            position = candidate.find(needle, start)
            if position < 0:
                break
            before = candidate[position - 1] if position else " "
            after_position = position + len(needle)
            after = candidate[after_position] if after_position < len(candidate) else " "
            if not before.isalnum() and not after.isalnum():
                return True, 1.0
            start = position + 1
    return similarity(haystack, needle) >= LABEL_TOLERANCE, similarity(haystack, needle)


AMOUNT_TOKEN = re.compile(r"\d[\d.,\u066b\u066c\s]*\d|\d")

#: A date as these documents print it, with the digits in either script. A run
#: whose digits were laid out in visual order is read by mirroring the run.
_DATE_RUN = re.compile(
    r"[0-9\u0660-\u0669\u06f0-\u06f9]{1,4}[/.\-]"
    r"[0-9\u0660-\u0669\u06f0-\u06f9]{1,2}[/.\-]"
    r"[0-9\u0660-\u0669\u06f0-\u06f9]{1,4}"
)


def _mirror_date_runs(text: str) -> str:
    """Every date-shaped run in the text, with its digits reversed."""
    return _DATE_RUN.sub(lambda match: match.group()[::-1], text)


def _tails(text: str, label: str) -> list[tuple[str, bool, bool]]:
    """Everything after the label, in both reading directions.

    Arabic drawn with a shaping engine comes out of the PDF in visual order, so
    the label may appear reversed in the extracted text. Rather than guess which
    happened, both readings are produced and the caller takes the one that parses.
    """
    normalised = normalize_text(text)
    needle = normalize_text(label)
    arabic_digits = any(char in ARABIC_INDIC or char in EXTENDED_ARABIC_INDIC for char in text)
    tails: list[tuple[str, bool, bool]] = []
    position = normalised.find(needle)
    if position >= 0:
        tails.append(
            (normalised[position + len(needle) :].strip(" :-.=|،\t"), False, arabic_digits)
        )
    reversed_text = normalised[::-1]
    position = reversed_text.find(needle)
    if position >= 0:
        tails.append(
            (reversed_text[position + len(needle) :][::-1].strip(" :-.=|،\t"), True, arabic_digits)
        )
    # OCR of RTL text often reverses the *word* order while keeping each word
    # readable ("20260042 الفاتورة: رقم"). Reversing the token order restores a
    # line the matcher can read.
    # OCR frequently glues the caption to its value ("التاريخ2026/01/02"), so a
    # space-insensitive pass is tried as well.
    squashed = normalised.replace(" ", "")
    squashed_needle = needle.replace(" ", "")
    position = squashed.find(squashed_needle) if squashed_needle else -1
    if position >= 0 and not squashed[position - 1 : position].isalpha():
        tails.append(
            (squashed[position + len(squashed_needle) :].strip(" :-.=|،\t"), False, arabic_digits)
        )
    tokens = normalised.split()
    if len(tokens) > 1:
        word_reversed = " ".join(reversed(tokens))
        position = word_reversed.find(needle)
        if position >= 0:
            tails.append(
                (word_reversed[position + len(needle) :].strip(" :-.=|،\t"), False, arabic_digits)
            )
    return tails


def _remainder(text: str, label: str) -> str:
    """Text after the label on the same line, in either reading direction."""
    tails = _tails(text, label)
    return tails[0][0] if tails else ""


def _fraction_length(token: str) -> int:
    """How many digits follow the decimal separator in a numeric token.

    A separator that appears more than once is a thousands mark, not a decimal
    one: ``105,744,160`` has no fraction digits, and counting the last group as
    three of them made the order of an Egyptian invoice look undecidable - every
    amount read as a three-place number in both directions, so the amounts gave
    no evidence at all and four zero rows decided the whole file.
    """
    cleaned = token.strip()
    for separator in (".", ",", "\u066b"):
        if separator in cleaned:
            if cleaned.count(separator) > 1:
                return 0
            digits_after = len(cleaned) - cleaned.rfind(separator) - 1
            if separator == "," and digits_after == _IMPOSSIBLE_PLACES:
                # A comma in front of exactly three digits groups thousands -
                # ``1,000`` is a thousand, not one and no tenths. Reading it as a
                # three-place fraction made one quantity row the only "logical"
                # evidence on an Egyptian invoice and stopped its file being
                # decided, so its subtotal and total were never read.
                return 0
            return digits_after
    return 0


@dataclass(frozen=True, slots=True)
class DocumentOrientation:
    """Which way round one document's digits were written, and on what evidence."""

    verdict: str
    visual_evidence: int
    logical_evidence: int
    amounts: int
    note_ar: str = ""

    def to_dict(self) -> dict[str, object]:
        """Serialise for the report."""
        return {
            "verdict": self.verdict,
            "visual_evidence": self.visual_evidence,
            "logical_evidence": self.logical_evidence,
            "amounts": self.amounts,
            "note_ar": self.note_ar,
        }


#: The decision for the document being read, set once by ``extract_fields``.
_ORIENTATION: ContextVar[DocumentOrientation | None] = ContextVar(
    "document_orientation", default=None
)
#: Amounts whose own shape contradicts the document's decision, both readings kept.
_CONTRADICTIONS: ContextVar[list[tuple[str, str, str]] | None] = ContextVar(
    "contradicting_amounts", default=None
)
#: Amounts the evidence did not settle, with both readings, for the reviewer.
_UNSETTLED: ContextVar[list[tuple[str, str, str]] | None] = ContextVar(
    "unsettled_amounts", default=None
)
#: Dates read from a year that cannot be written that way round: (field, written, read).
_REVERSED_DATES: ContextVar[list[tuple[str, str, str]] | None] = ContextVar(
    "reversed_dates", default=None
)
#: What a field says when the digits it was read from mix the two scripts.
MIXED_SCRIPT_NOTE = "الرقم مختلط: أرقام عربية ولاتينية في نفس الرقم، فمش رقم واحد"
#: An Arabic-Indic digit printed against a Latin one. A scan of Arabic digits
#: sometimes comes back as "١1": one number in two scripts, which no amount is.
_MIXED_DIGITS = re.compile(r"[٠-٩۰-۹][0-9]|[0-9][٠-٩۰-۹]")


def _mixes_digit_scripts(text: str) -> bool:
    """Whether one numeric token carries an Arabic-Indic and a Latin digit together."""
    return bool(_MIXED_DIGITS.search(text or ""))


#: Three fraction digits or more cannot be an amount.
_IMPOSSIBLE_PLACES: Final[int] = 3
#: The fraction width of money in these documents.
_MONEY_PLACES: Final[int] = 2
#: A year outside this range cannot date a document. It is the signature of a
#: four-digit run laid out in visual order, where 2026 arrives as 6202.
_YEAR_MIN: Final[int] = 1900
_YEAR_MAX: Final[int] = 2100


def document_orientation(texts: Iterable[str]) -> DocumentOrientation:
    """Decide once per document whether its digits are laid out in visual order.

    The evidence is the amounts themselves: an amount written with three fraction
    digits or more cannot be money, so if its mirror is a two-place amount the
    file's digits are visual. An amount written as a money shape whose mirror is
    impossible is evidence for reading directly. Evidence in both directions at
    once is a contradiction: the file is ``unknown``, nothing is reversed, and
    every amount is handed over with both readings. With evidence in one
    direction only, that direction decides; a file with no evidence either way is
    ``unknown``, and nothing is reversed on a guess.
    """
    visual = 0
    logical = 0
    amounts = 0
    for text in texts:
        for token in AMOUNT_TOKEN.findall(text or ""):
            # Only Arabic-Indic amounts can have been laid out by an Arabic shaping
            # pass; a Latin amount in a table cell is not evidence either way.
            if not any(char in ARABIC_INDIC or char in EXTENDED_ARABIC_INDIC for char in token):
                continue
            folded = fold_digits(token)
            digits = "".join(char for char in folded if char.isdigit())
            # A zero reads the same either way, so it is not evidence about the
            # order of anything - yet four 0,000 rows outvoted every real amount
            # on an Egyptian invoice and flipped its verdict.
            if not digits or set(digits) == {"0"}:
                continue
            written = parse_amount(folded)
            if written is None:
                continue
            amounts += 1
            mirrored = parse_amount(folded[::-1])
            places = _fraction_length(folded)
            if mirrored is None:
                continue
            mirror_places = _fraction_length(folded[::-1])
            if places >= _IMPOSSIBLE_PLACES and mirror_places == _MONEY_PLACES:
                visual += 1
            elif places <= _MONEY_PLACES and mirror_places >= _IMPOSSIBLE_PLACES:
                logical += 1
            elif len(digits) == 4:
                # A year is a number with a reading of its own: 2026 is a year
                # and 6202 is not, whichever way the digits were laid out.
                forward_year = _YEAR_MIN <= int(digits) <= _YEAR_MAX
                backward_year = _YEAR_MIN <= int(digits[::-1]) <= _YEAR_MAX
                if backward_year and not forward_year:
                    visual += 1
                elif forward_year and not backward_year:
                    logical += 1
    if visual and logical:
        # A whole block saying the opposite is enough. An amount that cannot be
        # money as written, in either direction, is real evidence; when the file
        # holds both, no single order can be trusted, so nothing is reversed and
        # every amount is handed over with both readings.
        return DocumentOrientation(
            "unknown",
            visual,
            logical,
            amounts,
            "الملف فيه دليل في الاتجاهين: مبالغ مستحيلة زي ما هي في اتجاه، ومبالغ "
            "مستحيلة معكوسة في اتجاه تاني — فمفيش عكس أوتوماتيك، وكل مبلغ ليه "
            "قراءتين محتاجة تأكيد",
        )
    if visual > logical:
        return DocumentOrientation(
            "visual",
            visual,
            logical,
            amounts,
            "أرقام الملف مكتوبة بترتيب بصري معكوس: المبالغ اللي مش ممكن تكون مبالغ "
            "زي ما هي بتصير مبالغ سليمة لما تتعكس",
        )
    if logical > visual:
        return DocumentOrientation(
            "logical",
            visual,
            logical,
            amounts,
            "أرقام الملف بترتيب القراءة: المبالغ زي ما هي مبالغ سليمة، وعكسها مش مبلغ",
        )
    return DocumentOrientation(
        "unknown",
        visual,
        logical,
        amounts,
        "ترتيب أرقام الملف مش محسوم: مفيش دليل كافي، والمبالغ الغامضة محتاجة تأكيد",
    )


def _document_verdict() -> str | None:
    found = _ORIENTATION.get()
    return None if found is None else found.verdict


def _coerce(
    field: str, raw: str, *, reversed_order: bool = False, arabic_digits: bool = False
) -> str | None:
    """Read a raw string as the type the field is supposed to be."""
    if not raw:
        return None
    if field in DATE_FIELDS:
        read_date = parse_date_iso(raw)
        as_written = parse_date_as_written(raw)
        if read_date is None:
            # A date the shaping engine laid out in visual order reads as
            # 31/21/6202, which is no date at all; its mirror is the date on the
            # page. Amounts have had this second reading all along, and the
            # invoice's issue date was the field it cost.
            mirrored = _mirror_date_runs(raw)
            if mirrored != raw:
                read_date = parse_date_iso(mirrored)
                if read_date is not None:
                    bucket = _REVERSED_DATES.get()
                    if bucket is not None:
                        bucket.append((field, "", read_date))
        if read_date is not None and read_date != as_written:
            # The written year was impossible, so the date was read from the
            # mirror. The value is kept and the reader is told, because a date in
            # 6202 is worse than a date someone checks.
            bucket = _REVERSED_DATES.get()
            if bucket is not None:
                bucket.append((field, as_written or "", read_date))
        return read_date
    if field in AMOUNT_FIELDS:
        if _mixes_digit_scripts(raw):
            # "١1" is not eleven: it is one number printed in two scripts, and a
            # scan that produces it has lost the shape of one digit. Measured on
            # a 200 dpi scan of a real invoice, it was the source of a total of
            # 11.00 read off a garbage line.
            return None
        tokens = AMOUNT_TOKEN.findall(fold_digits(raw))
        if not tokens:
            return None
        written = parse_amount(tokens[-1])
        # الأرقام بتتطبّع للاتيني قبل ما توصل هنا، و«القراية المعكوسة» سؤال
        # عن أرقام عربية-هندية مكتوبة بالعكس. فلو السطر الأصلي كان بأرقام
        # عربية، بترجع للصيغة دي قبل الحساب — وإلا الحساب بيرجع None وملف
        # فيه الاتجاهين مايتعرضش على المراجع.
        arabic_source = to_arabic_indic(raw) if arabic_digits else raw
        first_mirror = reversed_arabic_amount(arabic_source)
        second_mirror = None
        if first_mirror is None:
            # العنوان والمبلغ ممكن يبقوا في سطر واحد (طبقة نص واحدة)، وعكس
            # السطر كله مايديش رقم لأن فيه حروف. العكس بيتحسب على المبلغ
            # لوحده، وده نفس اللي كان بيحصل لما المبلغ كان سطر لوحده.
            token = to_arabic_indic(tokens[-1]) if arabic_digits else tokens[-1]
            second_mirror = reversed_arabic_amount(token)
        mirrored = first_mirror if first_mirror is not None else second_mirror
        verdict = _document_verdict()
        if written is None:
            return None if mirrored is None else f"{mirrored:.2f}"
        if verdict == "visual" and mirrored is not None:
            written_places = _fraction_length(tokens[-1])
            mirror_places = _fraction_length(fold_digits(raw)[::-1].split()[-1])
            if written_places <= _MONEY_PLACES and mirror_places >= _IMPOSSIBLE_PLACES:
                # This amount says the opposite of the document: it is money as
                # written and its mirror is not. It is kept, and it is flagged.
                bucket = _CONTRADICTIONS.get()
                if bucket is not None:
                    bucket.append((field, f"{written:.2f}", f"{mirrored:.2f}"))
                return f"{written:.2f}"
            return f"{mirrored:.2f}"
        if verdict == "logical":
            return f"{written:.2f}"
        if verdict == "unknown" and mirrored is not None and written != mirrored:
            # Nothing decides between the two readings, so the amount is handed to
            # the reviewer with both, never silently reversed and never guessed.
            bucket = _UNSETTLED.get()
            if bucket is not None:
                bucket.append((field, f"{written:.2f}", f"{mirrored:.2f}"))
            return None
        if mirrored is not None and reversed_order:
            # No document decision: fall back to the label's own order.
            return f"{mirrored:.2f}"
        if mirrored is not None and _fraction_length(tokens[-1]) != 2:
            return f"{mirrored:.2f}"
        return f"{written:.2f}"
    if field in REFERENCE_FIELDS:
        # An identifier printed with letters and digits is the identifier. Taking
        # only its digits turned the e-invoice number W2SYNTHTB5YYR000000DYJ6M10
        # into "25000000610" - a number that looks like a reference and is not
        # one. Only a reference that carries no letters is reduced to its digits.
        cleaned = " ".join(raw.split())
        if any(character.isalpha() and character.isascii() for character in cleaned):
            return cleaned.replace(" ", "") or None
        digits = digits_in(raw)
        return digits or None
    cleaned = " ".join(raw.split())
    return cleaned or None


def build_rows(lines: list[TextLine], *, tolerance: float = 0.6) -> list[list[TextLine]]:
    """Group lines that share a baseline into rows.

    A totals block lays a caption and its amount on the same row, sometimes as
    two separate lines; matching by vertical distance alone pairs a caption with
    the row above or below it. Rows are the unit that actually holds a label and
    its value together.
    """
    ordered = sorted(lines, key=lambda line: line.bbox.center[1])
    rows: list[list[TextLine]] = []
    for line in ordered:
        if not rows:
            rows.append([line])
            continue
        reference = rows[-1][0]
        limit = max(min(reference.bbox.height, line.bbox.height) * tolerance, 4.0)
        if abs(line.bbox.center[1] - reference.bbox.center[1]) <= limit:
            rows[-1].append(line)
        else:
            rows.append([line])
    return rows


def _row_value(row: list[TextLine], field: str, label: str, exclude: TextLine) -> FieldHit | None:
    """A value from another line on the same row."""
    # The value of a caption sits on the caption's own baseline; a neighbour one
    # line up or down belongs to another caption. Same-baseline candidates are
    # tried first, then the rest of the row.
    candidates = sorted(
        (line for line in row if line is not exclude),
        key=lambda line: abs(line.bbox.center[1] - exclude.bbox.center[1]),
    )
    for line in candidates:
        for tail, flipped, arabic_digits in _tails(line.text, label):
            value = _coerce(field, tail, reversed_order=flipped, arabic_digits=arabic_digits)
            if value is not None:
                return FieldHit(field=field, label=label, value=value, line=line, score=0.95)
        value = _coerce(field, line.text, reversed_order=True)
        if value is not None:
            return FieldHit(field=field, label=label, value=value, line=line, score=0.85)
    return None


def find_field(lines: list[TextLine], field: str) -> FieldHit | None:
    """Find the best hit for one field among the page's lines.

    Three shapes are handled, in order of confidence: label and value on one
    line, label and value on one row, and a label whose value is the line under
    it. The best-scoring label wins across the whole field, so a fuzzy match on
    one caption can never outrank an exact match on another.
    """
    best: FieldHit | None = None
    for label in FIELD_LABELS.get(field, ()):
        hit: FieldHit | None = None
        for line in lines:
            matched, score = _contains_label(line.text, label)
            if not matched:
                continue
            candidates = [
                candidate
                for candidate in (
                    _coerce(field, tail, reversed_order=flipped, arabic_digits=arabic_digits)
                    for tail, flipped, arabic_digits in _tails(line.text, label)
                )
                if candidate is not None
            ]
            if not candidates:
                continue
            value = (
                max(candidates, key=len)
                if field not in AMOUNT_FIELDS | DATE_FIELDS
                else candidates[0]
            )
            if hit is None or score > hit.score:
                hit = FieldHit(field=field, label=label, value=value, line=line, score=score)
        if hit is None:
            hit = _row_hit(lines, field, label)
        if hit is None:
            hit = _neighbour_value(lines, field, label)
        if hit is not None and (best is None or hit.score > best.score):
            best = hit
    return best


def _row_hit(lines: list[TextLine], field: str, label: str) -> FieldHit | None:
    """Look for the value on the same row as the label."""
    for row in build_rows(lines):
        for line in row:
            matched, score = _contains_label(line.text, label)
            if not matched or score < LABEL_TOLERANCE:
                continue
            hit = _row_value(row, field, label, line)
            if hit is not None:
                return FieldHit(
                    field=hit.field,
                    label=label,
                    value=hit.value,
                    line=hit.line,
                    score=hit.score * score,
                )
    return None


def _neighbour_value(lines: list[TextLine], field: str, label: str) -> FieldHit | None:
    """A label line whose value sits on the line after it.

    RTL blocks and many generated invoices put the caption and the amount on
    separate lines; without this, a totals block reads as "found nothing".
    """
    for index, line in enumerate(lines):
        matched, score = _contains_label(line.text, label)
        if not matched or score < LABEL_TOLERANCE:
            continue
        if _coerce(field, _remainder(line.text, label)) is not None:
            continue
        neighbours = sorted(
            [*lines[max(0, index - 2) : index], *lines[index + 1 : index + 3]],
            key=lambda item: abs(item.bbox.center[1] - line.bbox.center[1]),
        )
        for candidate in neighbours:
            if abs(candidate.bbox.center[1] - line.bbox.center[1]) > max(
                line.bbox.height * 1.6, 18
            ):
                continue
            value = _coerce(field, candidate.text, reversed_order=True)
            if value is not None:
                return FieldHit(
                    field=field, label=label, value=value, line=candidate, score=score * 0.9
                )
    return None


def _value_confidence(hit: FieldHit, *, ocr: bool, line_confidence: float | None) -> float:
    base = (line_confidence if line_confidence is not None else 0.0) if ocr else 0.99
    confidence = min(base, 0.99) * hit.score
    if len(hit.value) <= 1:
        confidence *= 0.6
    return max(0.05, min(0.99, confidence))


#: What a field says when the numeral reader itself called the number invented.
INVENTED_NUMBER_NOTE = "الرقم مبني على أشكال مخترعة: قارئ الأرقام مش متأكد منه"


def _same_number(left: str, right: str) -> bool:
    """Whether two written numbers are the same number (commas and zeros aside)."""
    try:
        return Decimal(str(left).replace(",", "")) == Decimal(str(right).replace(",", ""))
    except (ArithmeticError, ValueError):
        return left.strip() == right.strip()


def _is_invented(hit: FieldHit, invented: dict[int, set[str]] | None) -> bool:
    """Whether the reader that produced this line called the number a guess.

    The reader answers in two tiers: `read` when every digit cleared its bar, and
    `candidate` when it had to invent one. A candidate is a shape it could not
    identify, and a figure built on it is exactly the plausible-looking wrong
    number a person signs without looking — so the field says it was not read
    instead of showing it. This is the reader's own evidence, not a confidence
    threshold: measured on a real 200 dpi invoice, the invented total carried a
    *higher* field confidence (0.528) than a genuinely weak read (0.285).
    """
    if not invented:
        return False
    return any(_same_number(hit.value, value) for value in invented.get(hit.line.page) or ())


def extract_fields(
    lines: list[TextLine],
    wanted: Iterable[str],
    *,
    ocr: bool,
    confidences: dict[int, float] | None = None,
    invented: dict[int, set[str]] | None = None,
) -> list[ExtractedValue]:
    """Pull the wanted fields out of a page's lines."""
    orientation = document_orientation([line.text for line in lines])
    token = _ORIENTATION.set(orientation)
    unsettled_token = _UNSETTLED.set([])
    _REVERSED_DATES.set([])
    contradictions_token = _CONTRADICTIONS.set([])
    values: list[ExtractedValue] = []
    for field in wanted:
        hit = find_field(lines, field)
        if hit is None:
            values.append(
                ExtractedValue(
                    field=field,
                    value=None,
                    confidence=0.0,
                    method="label",
                    page=None,
                    note="not found",
                )
            )
            continue
        if field in AMOUNT_FIELDS and _mixes_digit_scripts(hit.line.text):
            # The digits this amount was read from are printed in two scripts, so
            # the field says it was not read instead of showing a number built on
            # a lost shape. Measured on a 200 dpi scan of a real invoice: "١1" on
            # a garbage totals line came out as 11.00.
            values.append(
                ExtractedValue(
                    field=field,
                    value=None,
                    confidence=0.0,
                    method="ocr-label" if ocr else "text-label",
                    page=hit.line.page,
                    raw=hit.line.text,
                    note=MIXED_SCRIPT_NOTE,
                )
            )
            continue
        line_confidence = (confidences or {}).get(hit.line.page)
        if ocr and _is_invented(hit, invented):
            values.append(
                ExtractedValue(
                    field=field,
                    value=None,
                    confidence=0.0,
                    method="ocr-label",
                    page=hit.line.page,
                    note=INVENTED_NUMBER_NOTE,
                )
            )
            continue
        values.append(
            ExtractedValue(
                field=field,
                value=hit.value,
                confidence=_value_confidence(hit, ocr=ocr, line_confidence=line_confidence),
                method="ocr-label" if ocr else "text-label",
                page=hit.line.page,
                bbox=hit.line.bbox,
                raw=hit.line.text,
                note=(
                    f"label={hit.label}"
                    + (
                        "; reversed from visual order"
                        if _document_verdict() == "visual" and field in AMOUNT_FIELDS
                        else ""
                    )
                ),
            )
        )
    reversed_dates = dict.fromkeys(_REVERSED_DATES.get() or ())
    if reversed_dates:
        annotated: list[ExtractedValue] = []
        for value in values:
            match = next(
                (
                    item
                    for item in reversed_dates
                    if item[0] == value.field and value.value == item[2]
                ),
                None,
            )
            if match is None:
                annotated.append(value)
                continue
            annotated.append(
                replace(
                    value,
                    confidence=0.0,
                    note=(
                        f"{value.note}; read from visual order: written {match[1]}, read {match[2]}"
                    ).lstrip("; "),
                )
            )
        values = annotated
    # One entry per amount, not one per label attempt that met it: «الإجمالي»
    # و«الفرعي» ممكن يقروا نفس الرقم، والرقم بيتعرض مرة واحدة.
    by_amount: dict[tuple[str, str], str] = {}
    for field, written, mirrored in _UNSETTLED.get() or ():
        by_amount.setdefault((str(written), str(mirrored)), field)
    for (written, mirrored), field in by_amount.items():
        values.append(
            ExtractedValue(
                field=field,
                value=None,
                confidence=0.0,
                method="orientation",
                note=f"needs confirmation: written {written}, mirrored {mirrored}",
            )
        )
    for field, written, mirrored in dict.fromkeys(_CONTRADICTIONS.get() or ()):
        values.append(
            ExtractedValue(
                field=field,
                value=written,
                confidence=0.0,
                method="orientation",
                note=(
                    "contradicts the document's visual order: "
                    f"written {written}, mirrored {mirrored}"
                ),
            )
        )
    values.append(
        ExtractedValue(
            field="orientation",
            value=orientation.verdict,
            confidence=1.0,
            method="document",
            note=(
                f"visual evidence {orientation.visual_evidence}, "
                f"logical evidence {orientation.logical_evidence}, "
                f"amounts {orientation.amounts}"
            ),
        )
    )
    if (
        orientation.verdict == "unknown"
        and orientation.visual_evidence
        and orientation.logical_evidence
    ):
        # ملف نصّه بالاتجاهين: مفيش قراية بتتقال. القيمة اللي اتطابقت من نص
        # عادي في الصفحة دي بترجع None، لأن الصفحة نفسها فيها المكتوب
        # والمعكوس ومفيش دليل أي واحد فيهم هو الأصل. (اتقاست: ملف فيه نسخة
        # معكوسة طلّع «الفرعي 360.00» كقيمة مقبولة، وده مش مسموح.)
        values = [
            ExtractedValue(
                field=item.field,
                value=None,
                confidence=0.0,
                method=item.method,
                note=(
                    f"{item.note}; needs confirmation: the page carries text in both directions"
                    if item.note
                    else "needs confirmation: the page carries text in both directions"
                ),
            )
            if item.value is not None and item.method not in {"orientation", "document"}
            else item
            for item in values
        ]
    _ORIENTATION.reset(token)
    _UNSETTLED.reset(unsettled_token)
    _CONTRADICTIONS.reset(contradictions_token)
    return values


#: أقصى عدد كلمات معقول لكل نوع. مستند أطول من كده مش النوع ده، حتى لو
#: كلمة من كلماته ظهرت فيه: PDF قانوني ٣٤ صفحة فيه كلمة «إيصال» مرة واحدة
#: اتصنّف إيصال وطلّع `receipt_number=32` و`merchant="."` بثقة 0.75.
DOCUMENT_MAX_WORDS: dict[str, int] = {
    "receipt": 800,
    "invoice": 8_000,
    "bank_statement": 200_000,
}

#: أقل عدد كلمات نوع بيفضل مقبول: كلمة واحدة في مستند قصير = إيصال، وكلمة
#: واحدة في مستند طويل = مصادفة.
MIN_KIND_HITS = 2


def classify_document(text: str) -> str:
    """نوع المستند من كلماته — و«unknown» لما مش واثق.

    التصنيف مش تخمين: النوع بيتقبل لو الكلمات الدالة عليه اتكررت (٢ على الأقل)
    أو ظهرت مرة في مستند قصير بطبيعته. أي مستند أطول من الحد الطبيعي لنوعه
    بيرجع `unknown`، واللي بيقرا بعد كده مش بيطلّع حقول منه — «مفيش» أحسن من
    رقم معقول وغلط.
    """
    haystack = normalize_text(text)
    words = len(haystack.split())
    scores: dict[str, int] = {}
    for kind, keywords in DOCUMENT_KEYWORDS.items():
        scores[kind] = sum(1 for keyword in keywords if normalize_text(keyword) in haystack)
    best = max(scores, key=lambda kind: scores[kind])
    hits = scores[best]
    if not hits:
        weak = {
            kind: sum(1 for keyword in keywords if normalize_text(keyword) in haystack)
            for kind, keywords in DOCUMENT_WEAK_KEYWORDS.items()
        }
        weak_best = max(weak, key=lambda kind: weak[kind])
        if not weak[weak_best]:
            return "unknown"
        best, hits = weak_best, weak[weak_best]
    limit = DOCUMENT_MAX_WORDS.get(best, 8_000)
    if words > limit:
        return "unknown"
    if hits < MIN_KIND_HITS and words > limit // 8:
        # كلمة واحدة في مستند مش قصير: مصادفة، مش دليل نوع.
        return "unknown"
    return best


def _column_index(table: TableGrid, hints: tuple[str, ...]) -> int | None:
    for index, cell in enumerate(table.header):
        normalised = normalize_text(cell)
        for hint in hints:
            needle = normalize_text(hint)
            if needle in normalised or needle in normalised[::-1]:
                return index
    return None


def _cell_amount(row: list[str], index: int | None) -> Decimal | None:
    if index is None or index >= len(row):
        return None
    return parse_amount(row[index])


def invoice_items(table: TableGrid) -> list[dict[str, Any]]:
    """Line items read from a table, with per-row arithmetic."""
    quantity_index = _column_index(table, TABLE_COLUMN_HINTS["quantity"])
    price_index = _column_index(table, TABLE_COLUMN_HINTS["unit_price"])
    amount_index = _column_index(table, TABLE_COLUMN_HINTS["amount"])
    description_index = _column_index(table, TABLE_COLUMN_HINTS["description"])
    items: list[dict[str, Any]] = []
    for row in table.cells[1:]:
        if not any(cell.strip() for cell in row):
            continue
        amount = _cell_amount(row, amount_index)
        if amount is None:
            continue
        quantity = _cell_amount(row, quantity_index)
        price = _cell_amount(row, price_index)
        row_check: dict[str, Any] = {"amount": f"{amount:.2f}"}
        if quantity is not None and price is not None:
            expected = quantity * price
            row_check["quantity"] = f"{quantity:.2f}"
            row_check["unit_price"] = f"{price:.2f}"
            row_check["expected"] = f"{expected:.2f}"
            row_check["difference"] = f"{abs(expected - amount):.2f}"
            row_check["passed"] = abs(expected - amount) <= AMOUNT_TOLERANCE
        items.append(
            {
                "description": row[description_index] if description_index is not None else "",
                "amount": f"{amount:.2f}",
                "check": row_check,
            }
        )
    return items


def validate_invoice(
    values: dict[str, ExtractedValue], tables: list[TableGrid]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Check that the invoice's own numbers agree with each other."""
    checks: list[dict[str, Any]] = []
    problems: list[str] = []
    subtotal = parse_amount(values["subtotal"].value) if values.get("subtotal") else None
    tax = parse_amount(values["tax"].value) if values.get("tax") else None
    total = parse_amount(values["total"].value) if values.get("total") else None

    items: list[dict[str, Any]] = []
    for table in tables:
        items.extend(invoice_items(table))
    item_sum = sum((Decimal(item["amount"]) for item in items), Decimal("0.00"))
    if items:
        checks.append(
            {
                "check": "line_items_consistent",
                "rows": len(items),
                "failed_rows": sum(1 for item in items if item["check"].get("passed") is False),
                "passed": all(item["check"].get("passed", True) for item in items),
            }
        )
    if subtotal is not None and items:
        difference = abs(item_sum - subtotal)
        passed = difference <= AMOUNT_TOLERANCE
        checks.append(
            {
                "check": "items_sum_to_subtotal",
                "items_sum": f"{item_sum:.2f}",
                "subtotal": f"{subtotal:.2f}",
                "difference": f"{difference:.2f}",
                "passed": passed,
            }
        )
        if not passed:
            problems.append("items_sum_to_subtotal")
    if subtotal is not None and tax is not None and total is not None:
        difference = abs(subtotal + tax - total)
        passed = difference <= AMOUNT_TOLERANCE
        checks.append(
            {
                "check": "subtotal_plus_tax_equals_total",
                "expected": f"{subtotal + tax:.2f}",
                "total": f"{total:.2f}",
                "difference": f"{difference:.2f}",
                "passed": passed,
            }
        )
        if not passed:
            problems.append("subtotal_plus_tax_equals_total")
            # The arithmetic still tells a reviewer what an unread amount would
            # have to be. That stays a hint for the human queue and never turns
            # into a field value.
            checks.append(
                {
                    "check": "arithmetic_implied_values",
                    "implied_tax": f"{total - subtotal:.2f}",
                    "implied_subtotal": f"{total - tax:.2f}",
                    "note": "hint for human review; not read from the document",
                }
            )
    return checks, problems


def statement_rows(table: TableGrid) -> list[dict[str, Any]]:
    """Transactions from a statement table, with debit/credit/balance read out."""
    debit_index = _column_index(table, TABLE_COLUMN_HINTS["debit"])
    credit_index = _column_index(table, TABLE_COLUMN_HINTS["credit"])
    balance_index = _column_index(table, TABLE_COLUMN_HINTS["balance"])
    rows: list[dict[str, Any]] = []
    for row in table.cells[1:]:
        if not any(cell.strip() for cell in row):
            continue
        debit = _cell_amount(row, debit_index)
        credit = _cell_amount(row, credit_index)
        balance = _cell_amount(row, balance_index)
        if debit is None and credit is None:
            continue
        rows.append(
            {
                "debit": f"{debit:.2f}" if debit is not None else "",
                "credit": f"{credit:.2f}" if credit is not None else "",
                "balance": f"{balance:.2f}" if balance is not None else "",
            }
        )
    return rows


def validate_statement(
    values: dict[str, ExtractedValue], tables: list[TableGrid]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Opening balance plus the transactions must reach the closing balance."""
    checks: list[dict[str, Any]] = []
    problems: list[str] = []
    opening = (
        parse_amount(values["opening_balance"].value) if values.get("opening_balance") else None
    )
    closing = (
        parse_amount(values["closing_balance"].value) if values.get("closing_balance") else None
    )
    rows: list[dict[str, Any]] = []
    for table in tables:
        rows.extend(statement_rows(table))
    if not rows:
        return checks, problems
    credits = sum((Decimal(row["credit"] or "0") for row in rows), Decimal("0.00"))
    debits = sum((Decimal(row["debit"] or "0") for row in rows), Decimal("0.00"))
    running = opening
    balance_ok = True
    for row in rows:
        if running is None or not row["balance"]:
            continue
        running = running - Decimal(row["debit"] or "0") + Decimal(row["credit"] or "0")
        if abs(running - Decimal(row["balance"])) > AMOUNT_TOLERANCE:
            balance_ok = False
            break
    checks.append(
        {
            "check": "running_balance_consistent",
            "rows": len(rows),
            "passed": balance_ok,
        }
    )
    if not balance_ok:
        problems.append("running_balance_consistent")
    if opening is not None and closing is not None:
        expected = opening - debits + credits
        difference = abs(expected - closing)
        passed = difference <= AMOUNT_TOLERANCE
        checks.append(
            {
                "check": "opening_plus_movements_equals_closing",
                "opening": f"{opening:.2f}",
                "debits": f"{debits:.2f}",
                "credits": f"{credits:.2f}",
                "expected": f"{expected:.2f}",
                "closing": f"{closing:.2f}",
                "difference": f"{difference:.2f}",
                "passed": passed,
            }
        )
        if not passed:
            problems.append("opening_plus_movements_equals_closing")
    return checks, problems


def validate_receipt(
    values: dict[str, ExtractedValue], tables: list[TableGrid]
) -> tuple[list[dict[str, Any]], list[str]]:
    """A receipt's items must add up to its total."""
    checks: list[dict[str, Any]] = []
    problems: list[str] = []
    total = parse_amount(values["total"].value) if values.get("total") else None
    item_sum = Decimal("0.00")
    rows = 0
    for table in tables:
        for item in invoice_items(table):
            item_sum += Decimal(item["amount"])
            rows += 1
    if total is not None and rows:
        difference = abs(item_sum - total)
        passed = difference <= AMOUNT_TOLERANCE
        checks.append(
            {
                "check": "items_sum_to_total",
                "items_sum": f"{item_sum:.2f}",
                "total": f"{total:.2f}",
                "difference": f"{difference:.2f}",
                "passed": passed,
            }
        )
        if not passed:
            problems.append("items_sum_to_total")
    return checks, problems


MONEY_FIELDS = ("subtotal", "tax", "total")


def recover_decimals(
    values: list[ExtractedValue],
) -> tuple[list[ExtractedValue], dict[str, Any] | None]:
    """Recover a decimal separator a scan lost, only where the arithmetic proves it.

    A scan of a small Arabic-Indic totals block keeps every digit and loses only
    the separators ("٤١٠٤٠" for 410.40). When subtotal + tax = total closes
    exactly after shifting one unseparated amount by two places, that reading is
    accepted, its confidence is capped, and the value is flagged for review. If
    no shift closes the equation, nothing is changed and nothing is invented.
    """
    present = {
        name: value
        for name, value in ((item.field, item) for item in values)
        if name in MONEY_FIELDS and value.value
    }
    if set(present) != set(MONEY_FIELDS):
        return values, None
    parsed = {name: parse_amount(item.value) for name, item in present.items()}
    if any(amount is None for amount in parsed.values()):
        return values, None

    def closes(candidate: dict[str, Decimal]) -> bool:
        return (
            abs(candidate["subtotal"] + candidate["tax"] - candidate["total"]) <= AMOUNT_TOLERANCE
        )

    if closes(parsed):  # type: ignore[arg-type]
        return values, None
    # Values are stored at two decimals already, so the source's separators are
    # not visible here; every amount is a shift candidate and only an exact
    # arithmetic closure is accepted.
    unseparated = list(present)
    if not unseparated:
        return values, None
    for combination in product((1, 100), repeat=len(unseparated)):
        if all(shift == 1 for shift in combination):
            continue
        candidate = dict(parsed)
        for name, shift in zip(unseparated, combination):
            amount = parsed[name]
            if amount is None:  # pragma: no cover - guarded by the check above
                return values, None
            candidate[name] = (amount / shift).quantize(Decimal("0.01"))
        if not closes(candidate):  # type: ignore[arg-type]
            continue
        recovered: list[str] = []
        updated: list[ExtractedValue] = []
        for item in values:
            amount = candidate.get(item.field)
            if amount is not None and f"{amount:.2f}" != (item.value or ""):
                recovered.append(item.field)
                updated.append(
                    replace(
                        item,
                        value=f"{amount:.2f}",
                        confidence=min(item.confidence, 0.5),
                        note=(
                            item.note + "; decimal separator recovered from the arithmetic check"
                        ).strip("; "),
                    )
                )
            else:
                updated.append(item)
        return updated, {
            "check": "decimal_recovery",
            "fields": recovered,
            "passed": True,
            "values": {name: f"{candidate[name]:.2f}" for name in MONEY_FIELDS},
        }
    return values, None


def apply_validation(values: list[ExtractedValue], problems: list[str]) -> list[ExtractedValue]:
    """Mark the fields the validators implicated, and lower their confidence."""
    if not problems:
        return [replace(value, validated=True) for value in values]
    implicated: set[str] = set()
    for problem in problems:
        if "subtotal" in problem:
            implicated.update({"subtotal", "total", "tax"})
        if "closing" in problem or "balance" in problem:
            implicated.update({"opening_balance", "closing_balance"})
        if "total" in problem:
            implicated.add("total")
    updated: list[ExtractedValue] = []
    for value in values:
        if value.field in implicated:
            updated.append(
                ExtractedValue(
                    field=value.field,
                    value=value.value,
                    confidence=min(value.confidence, 0.55),
                    method=value.method,
                    page=value.page,
                    bbox=value.bbox,
                    raw=value.raw,
                    validated=False,
                    note=(value.note + "; failed arithmetic").strip("; "),
                )
            )
        else:
            updated.append(replace(value, validated=True))
    return updated


def bbox_of(value: ExtractedValue) -> BBox | None:
    """Small helper for callers that need the box of a value."""
    return value.bbox
