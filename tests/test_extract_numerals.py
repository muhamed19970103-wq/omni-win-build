"""The numeral reader: what it reads, where it says the number sits, and when it says it is unsure."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pymupdf
import pytest

from omni.extract.models import BBox, TextLine, Word
from omni.extract.numerals import (
    ARABIC_INDIC,
    EXTENDED_INDIC,
    NumberReading,
    merge_into_words,
    read_numbers,
    to_ascii,
)

FONT = "src/omni/ui/fonts/IBMPlexSansArabic-Regular.ttf"
DPI = 300


def page_image(text: str, *, fontsize: int = 13, width: int = 400, height: int = 80) -> np.ndarray:
    """A page-sized grayscale image with one line of text on it."""
    document = pymupdf.open()
    page = document.new_page(width=width, height=height)
    page.insert_text((20, height - 40), text, fontsize=fontsize, fontfile=FONT, fontname="F0")
    pixmap = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    array = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width)
    document.close()
    return array


def test_every_digit_script_folds_to_one_ascii_form() -> None:
    """Arabic-Indic, Persian and ASCII digits are the same number."""
    assert to_ascii("٠١٢٣٤٥٦٧٨٩") == "0123456789"
    assert to_ascii("۰۱۲۳۴۵۶۷۸۹") == "0123456789"
    assert to_ascii("2026") == "2026"


def test_a_number_below_the_confidence_bar_says_it_is_unsure(monkeypatch) -> None:
    """When the model is not sure of a digit, the number is reported unsure, not guessed."""
    from omni.extract import numerals

    readings = read_numbers(page_image("٤٧"), page=0, dpi=DPI)
    assert any(not reading.uncertain for reading in readings)
    monkeypatch.setattr(numerals, "DIGIT_SURE", 1.01)
    unsure = read_numbers(page_image("٤٧"), page=0, dpi=DPI)
    assert unsure
    assert all(reading.uncertain for reading in unsure)
    assert all(reading.reason == "low_confidence" for reading in unsure)


def test_the_engines_wrong_digits_are_replaced_and_its_letters_kept() -> None:
    """A word of digits the reader covers goes; a word with letters stays."""
    reading = NumberReading(
        value="50",
        text="٥٠",
        bbox=BBox(10, 10, 30, 20),
        page=0,
        confidence=0.99,
        uncertain=False,
        reason="",
    )
    digits_word = Word(text="00", bbox=BBox(11, 11, 29, 19), page=0, confidence=0.91)
    letters_word = Word(text="مادة", bbox=BBox(40, 10, 60, 20), page=0, confidence=0.91)
    merged = merge_into_words([digits_word, letters_word], [reading])
    texts = [word.text for word in merged]
    assert "00" not in texts
    assert "مادة" in texts
    assert "٥٠" in texts


def test_a_reading_is_a_word_the_pipeline_already_understands() -> None:
    """The reader hands back the same Word shape the OCR path produces."""
    reading = NumberReading(
        value="2026",
        text="٢٠٢٦",
        bbox=BBox(1, 2, 30, 12),
        page=3,
        confidence=0.95,
        uncertain=False,
    )
    word = reading.as_word()
    assert word.text == "٢٠٢٦"
    assert word.page == 3
    assert word.confidence == pytest.approx(0.95)
    assert ARABIC_INDIC[2] in word.text


def test_every_reading_is_read_or_a_candidate_and_says_where_it_is() -> None:
    """Two tiers, and neither of them is a number without a place on the page."""
    image = page_image("٢٠٢٦ ٤٧")
    readings = read_numbers(image, dpi=DPI)
    assert readings, "the reader found nothing on a page that has numbers on it"
    for reading in readings:
        assert reading.tier in {"read", "candidate"}
        assert reading.bbox.x1 > reading.bbox.x0
        assert reading.bbox.y1 > reading.bbox.y0
        assert reading.confidence >= 0.60
        assert reading.to_dict()["tier"] == reading.tier


def test_a_candidate_is_never_handed_over_as_read() -> None:
    """A reading with one unsure digit is a candidate, however sure the rest are."""
    candidate = NumberReading(
        value="2026",
        text="٢٠٢٦",
        bbox=BBox(0.0, 0.0, 10.0, 4.0),
        page=0,
        confidence=0.80,
        uncertain=True,
        reason="low_confidence",
    )
    read = NumberReading(
        value="2026",
        text="٢٠٢٦",
        bbox=BBox(0.0, 0.0, 10.0, 4.0),
        page=0,
        confidence=0.99,
        uncertain=False,
    )
    assert candidate.tier == "candidate"
    assert read.tier == "read"


def test_the_read_tier_invents_no_number_on_a_real_page() -> None:
    """Every number the reader calls read sits on a number the page really printed.

    The rule this holds: a wrong number in the read tier is a failure, while a
    candidate is allowed to be wrong as long as its place is right. Measured on
    page 4 of the tax law, the read tier reported no number that is not there.
    """
    source = Path("docs/sources/eg-income-tax-law-151-2026-ar.pdf")
    if not source.exists():  # pragma: no cover - the sources ship with the repo
        pytest.skip("the tax law source is not in this checkout")
    document = pymupdf.open(source)
    page = document[4]
    printed = [
        tuple(float(value) for value in word[:4])
        for word in page.get_text("words")
        if any(char in ARABIC_INDIC + EXTENDED_INDIC for char in word[4])
    ]
    pixmap = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY)
    image = np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width)
    read = [item for item in read_numbers(image, page=4, dpi=DPI) if item.tier == "read"]
    document.close()
    assert read, "the read tier found nothing on a page full of numbers"
    for reading in read:
        assert any(
            min(reading.bbox.x1, x1) - max(reading.bbox.x0, x0) > 0
            and min(reading.bbox.y1, y1) - max(reading.bbox.y0, y0) > 0
            for x0, y0, x1, y1 in printed
        ), f"{reading.text} is called read and is on no printed number"


def _glyph(x0: int, x1: int, y0: int, y1: int, glyph: str = "١") -> dict:
    """One box as the reader keeps it internally, in pixels."""
    return {
        "glyph": glyph,
        "probability": 0.99,
        "x0": x0,
        "y0": y0,
        "x1": x1,
        "y1": y1,
    }


def test_a_zero_printed_as_a_dot_is_read_from_its_neighbours() -> None:
    """A dot in the upper part of the digit band is ٠; the comma below it is not.

    Measured on a real Egyptian e-invoice at 300 dpi: the digits are 13 pixels
    tall, the zero is a 2x3 dot whose centre sits at 0.58 of the band, and the
    comma beside it is 2x5 with its centre at 0.96 of the band.
    """
    from omni.extract import numerals

    kept = [
        _glyph(26, 30, 14, 27, "١"),
        _glyph(35, 43, 14, 27, "٥"),
        _glyph(45, 54, 14, 27, "٢"),
        _glyph(62, 71, 14, 27, "٧"),
    ]
    zero = {"glyph": "?", "probability": 0.0, "x0": 57, "y0": 20, "x1": 59, "y1": 23}
    comma = {"glyph": "?", "probability": 0.0, "x0": 57, "y0": 24, "x1": 59, "y1": 29}
    assert numerals._dot_zeros(kept, [zero]) == [
        {
            "glyph": "٠",
            "probability": numerals.DOT_ZERO_CONFIDENCE,
            "x0": 57,
            "y0": 14,
            "x1": 59,
            "y1": 27,
        }
    ]
    assert numerals._dot_zeros(kept, [comma]) == []


def test_a_glyph_dropped_inside_a_number_makes_it_a_candidate() -> None:
    """A number a glyph was lost inside is reported, never read: its places moved."""
    from omni.extract import numerals

    run = [_glyph(10, 18, 14, 27), _glyph(30, 38, 14, 27)]
    dropped = {"glyph": "?", "probability": 0.0, "x0": 22, "y0": 20, "x1": 24, "y1": 23}
    assert numerals._dropped_inside(run, [dropped]) is True
    outside = {"glyph": "?", "probability": 0.0, "x0": 60, "y0": 20, "x1": 62, "y1": 23}
    assert numerals._dropped_inside(run, [outside]) is False


# --- القارئ بيقول «الرقم ده مخترع» -----------------------------------------


def _line(text: str, page: int = 0, y: float = 10.0) -> TextLine:
    """سطر واحد على صفحة، بعرض تقديري يكفي جمله."""
    return TextLine(text=text, bbox=BBox(0.0, y, 6.0 * len(text), y + 12.0), page=page)


def test_a_number_the_reader_called_invented_does_not_become_a_field() -> None:
    """`candidate` من قارئ الأرقام: الخانة فاضية والسبب مكتوب، مش رقم يبان معقول."""
    from omni.extract.documents import INVENTED_NUMBER_NOTE, extract_fields

    lines = [_line("الإجمالي 11.00")]
    values = extract_fields(lines, ["total"], ocr=True, invented={0: {"11.00"}})
    assert values[0].value is None
    assert values[0].note == INVENTED_NUMBER_NOTE
    assert values[0].confidence == 0.0


def test_a_number_the_reader_read_stays_visible_with_its_warning() -> None:
    """`read`: الرقم يفضل ظاهر (عقد DF-08) — التحذير مكانه في تقرير الصفحة."""
    from omni.extract.documents import extract_fields

    lines = [_line("الإجمالي 246801357.00")]
    values = extract_fields(lines, ["total"], ocr=True, invented={0: {"11.00"}})
    assert values[0].value == "246801357.00"
    assert values[0].note.startswith("label=")


def test_only_a_number_that_lost_a_glyph_is_marked_invented() -> None:
    """`low_confidence` is doubt, not invention: the amount stays visible.

    Measured on a real invoice at 300 dpi: every correct amount is a candidate
    for one digit at 0.74-0.93, so gating on `uncertain` emptied amounts that
    were right. Only `glyph_dropped` says a place has provably moved.
    """
    from omni.extract.engine import _invented_numbers
    from omni.extract.models import BBox

    def reading(value: str, reason: str) -> NumberReading:
        return NumberReading(
            value=value,
            text=value,
            bbox=BBox(0, 0, 10, 4),
            page=0,
            confidence=0.8,
            uncertain=bool(reason),
            reason=reason,
        )

    readings = [
        reading("975310864", "low_confidence"),
        reading("246801357", "glyph_dropped"),
        reading("274", ""),
    ]
    assert _invented_numbers(readings) == {"246801357"}


def test_an_amount_that_mixes_the_two_digit_scripts_is_not_a_number() -> None:
    """A scan that returns «١1» has lost a shape: the field says so, and shows nothing."""
    from omni.extract.documents import MIXED_SCRIPT_NOTE, extract_fields

    lines = [_line("الإجمالي ١1 (ج.م) المبلغ اجمالي")]
    values = extract_fields(lines, ["total"], ocr=True)
    assert values[0].value is None
    assert values[0].note == MIXED_SCRIPT_NOTE


def test_the_printed_separators_survive_the_readers_digits() -> None:
    """DF-08b case 2: «١,٢٣٤.٥٦» مايتحولش لـ`123456` (أكبر ١٠٠ مرة)."""
    reading = NumberReading(
        value="123456",
        text="١٢٣٤٥٦",
        bbox=BBox(10, 10, 60, 20),
        page=0,
        confidence=0.99,
        uncertain=False,
    )
    word = Word(text="١,٢٣٤.٥٦", bbox=BBox(11, 11, 59, 19), page=0, confidence=0.88)

    merged = merge_into_words([word], [reading])

    texts = [item.text for item in merged]
    assert texts == ["١,٢٣٤.٥٦"]
    assert to_ascii(texts[0]) == "1,234.56"


def test_a_reading_that_disagrees_on_the_digit_count_leaves_the_word_alone() -> None:
    """DF-08b case 3: «2026/778899» رجع منها قراءة من رقم واحد — تتساب زي ما هي."""
    reading = NumberReading(
        value="5",
        text="٥",
        bbox=BBox(10, 10, 60, 20),
        page=0,
        confidence=0.99,
        uncertain=False,
    )
    word = Word(text="2026/778899", bbox=BBox(11, 11, 59, 19), page=0, confidence=0.93)

    merged = merge_into_words([word], [reading])

    assert [item.text for item in merged] == ["2026/778899"]


def _render_arabic_number(text: str, *, size: int) -> np.ndarray:
    """يرسم رقم عربي شرقي بالخط المشحون ويرجّع الصفحة رمادي عند ٣٠٠ dpi."""
    document = pymupdf.open()
    try:
        page = document.new_page(width=595, height=200)
        page.insert_font(fontname="ar", fontfile=FONT)
        page.insert_text((60, 100), text, fontsize=size, fontname="ar")
        pixmap = page.get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
        return np.frombuffer(pixmap.samples, dtype=np.uint8).reshape(pixmap.height, pixmap.width)
    finally:
        document.close()


def test_a_round_zero_is_read_not_dropped() -> None:
    """DF-08b case 1: «٣٧٤٨٢٥١٦٠» كانت ترجع ٨ أرقام (٣٧٤٨٢٥١٦) لأن الصفر المدوّر اتشال."""
    printed = "٣٧٤٨٢٥١٦٠"
    readings = read_numbers(_render_arabic_number(printed, size=14), page=0, dpi=300)

    assert readings, "مفيش قراءة خالص"
    assert len(readings) == 1, [(item.text, item.reason) for item in readings]
    assert to_ascii(readings[0].text) == to_ascii(printed)


def test_a_comma_is_never_promoted_to_a_zero() -> None:
    """الضابط السالب للسقف النسبي: الفاصلة بتتدلى تحت شريط الرقم فمش صفر."""
    printed = "١,٢٣٤"
    readings = read_numbers(_render_arabic_number(printed, size=14), page=0, dpi=300)

    assert readings
    text = "".join(item.text for item in readings)
    assert to_ascii(text).replace(",", "").replace(".", "") == "1234"
