"""The PDF written here: Arabic joins and reads right to left, and 500 rows work.

The wrap rule is asserted on the text, not on the picture: every line of a
broken path must end at a slash, and a word with no slash must never be cut.
The page itself is checked by extracting the text boxes ReportLab wrote, which
says where each run sits on the page.
"""

from __future__ import annotations

import unicodedata
import re
from pathlib import Path

import pytest
from reportlab.pdfbase import pdfmetrics
from tests.perf_support import timed_twice

from omni.reporting.pdf_arabic import (
    BODY_SIZE,
    FONT_DIR,
    REGULAR,
    ReportColumn,
    _break_at_slash,
    _register_fonts,
    wrap_display,
    write_arabic_pdf,
)
from omni.reporting.pdf_reader import page_texts

COLUMNS = [
    ReportColumn("ID", 16),
    ReportColumn("البيان", 56),
    ReportColumn("الملف", 46),
    ReportColumn("الاختبار", 36),
    ReportColumn("الرقم المقاس", 22),
]


def _row(number: int) -> list[str]:
    return [
        f"A6-{number}",
        "«an ADR is required before implementation»",
        "docs/adr/0007-plugin-isolation-and-keys.md",
        "tests/test_plugin_isolation.py",
        f"{number} اختبار",
    ]


def _report(path: Path, rows: list[list[str]]) -> object:
    return write_arabic_pdf(
        path,
        title="تقرير المرحلة A6 — إقفال البنود",
        intro="الجدول تحت بيقارن كل بند بما اتسلّم فعلًا.",
        columns=COLUMNS,
        rows=rows,
        footer="الإجمالي: بنود واختبارات.",
    )


def test_a_long_path_breaks_at_its_slashes_only() -> None:
    """`src/omni/extract/pdf.py` may split at a slash and nowhere else."""
    _register_fonts()
    width = 60.0
    lines = wrap_display("src/omni/extract/pdf.py", width)
    assert len(lines) > 1, "the fixture must be too wide for one line"
    for line in lines[:-1]:
        assert line.endswith("/"), f"{line!r} does not end at a slash"
    rebuilt = "".join(lines)
    assert rebuilt == "src/omni/extract/pdf.py"


def test_a_word_with_no_slash_is_never_cut() -> None:
    """A broken word reads worse than a long one, so the token is left whole."""
    _register_fonts()
    long_word = "مصطلحطويلجدامنغيرفواصلعلىالاطلاق"
    lines = wrap_display(long_word, 30.0)
    assert lines == [long_word]


def test_the_slash_break_keeps_every_part_whole() -> None:
    assert _break_at_slash("a/b/c.py") == ["a/", "b/", "c.py"]
    assert _break_at_slash("no-slash") == ["no-slash"]
    assert "".join(_break_at_slash("src/omni/x.py")) == "src/omni/x.py"


def test_the_report_is_written_and_paginated(tmp_path: Path) -> None:
    result = _report(tmp_path / "report.pdf", [_row(number) for number in range(1, 501)])
    assert result.path.exists()
    assert result.rows == 500
    assert result.pages >= 5, f"500 rows came out in {result.pages} pages"
    assert result.bytes > 20_000


def test_five_hundred_rows_stay_inside_a_time_budget(tmp_path: Path) -> None:
    """The budget is measured, not assumed: the number is the assertion."""

    def build_once() -> float:
        report = _report(tmp_path / "report.pdf", [_row(number) for number in range(1, 501)])
        return report.seconds

    seconds, _elapsed_ms = timed_twice(build_once, 20_000.0)
    assert seconds < 20.0, f"500 rows took {seconds:.1f}s twice"


def test_more_rows_need_more_pages(tmp_path: Path) -> None:
    small = _report(tmp_path / "small.pdf", [_row(number) for number in range(1, 51)])
    large = _report(tmp_path / "large.pdf", [_row(number) for number in range(1, 501)])
    assert large.pages > small.pages


def test_columns_wider_than_the_page_are_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="columns ask for"):
        write_arabic_pdf(
            tmp_path / "wide.pdf",
            title="x",
            columns=[ReportColumn("a", 120), ReportColumn("b", 120)],
            rows=[["1", "2"]],
        )


def test_a_short_row_is_padded_not_dropped(tmp_path: Path) -> None:
    result = _report(tmp_path / "short.pdf", [["A6-1"], _row(2)])
    assert result.rows == 2


def test_the_numbers_sit_on_the_right_of_their_word(tmp_path: Path) -> None:
    """In Arabic the number is read first, so it is drawn to the right of the word.

    The positions come from PyMuPDF's character map. The reader glues a shaped
    word and the digits after it into one "word" («ﺍﺧﺘﺒﺎﺭ13»), so the comparison
    is between the digit characters and the letters on the same line, not between
    two extracted words. Shelling out to poppler's `pdftotext -bbox` failed on
    the Windows runner with exit 99 on a file this same test had just written.
    """
    pymupdf = pytest.importorskip("pymupdf", reason="the word positions need a PDF reader")
    source = tmp_path / "numbers.pdf"
    _report(source, [["A6-13", "«an ADR»", "docs/a.md", "tests/t.py", "13 اختبار"]])

    def arabic(char: str) -> bool:
        return (
            "\u0600" <= char <= "\u06ff"
            or "\ufe70" <= char <= "\ufeff"
            or "\ufb50" <= char <= "\ufdff"
        )

    checked = 0
    for page in pymupdf.open(source):
        for block in page.get_text("rawdict")["blocks"]:
            for line in block.get("lines", []):
                chars = [char for span in line.get("spans", []) for char in span.get("chars", [])]
                digits = [float(c["bbox"][0]) for c in chars if c["c"].isdigit()]
                letters = [float(c["bbox"][0]) for c in chars if arabic(c["c"])]
                if not digits or not letters:
                    continue
                # السطر المقصود هو اللي فيه «13» نفسها، مش أي سطر فيه رقم وعربي
                # (التذييل فيه «1 من صفحة 1» بالعكس).
                if "13" not in "".join(c["c"] for c in chars):
                    continue
                # السطر اللي فيه «13 اختبار»: رقم وخانة عربية ورا بعض.
                checked += 1
                assert max(digits) > max(letters), (
                    f"the number sits at {max(digits)}, left of the word at {max(letters)}"
                )

    assert checked, "no line carried both an Arabic word and a number"



def test_the_text_layer_carries_the_original_letters(tmp_path: Path) -> None:
    """P1-31: searching or copying Arabic inside the PDF finds the letters typed.

    The page is drawn in the joined forms Arabic needs; the reader of the file
    needs the letters the report was written in. One layer gives both: the glyphs
    are the joined forms, and the font's ToUnicode map says the letters, so search
    and copy have the letters to find without a second copy of the line.
    """
    source = tmp_path / "searchable.pdf"
    _report(source, [_row(2)])
    text = "\n".join(page_texts(source))
    assert "تقرير المرحلة" in text, "the title's own letters are not in the text layer"
    assert "الجدول تحت بيقارن كل بند" in text, "the intro's own letters are not in the text layer"
    assert "اختبار" in text, "a cell's own letters are not in the text layer"


@pytest.mark.xfail(
    strict=True,
    reason=(
        "DF-294: the marks never reach the page — arabic_reshaper drops them before anything "
        "is drawn (delete_harakat), so «اتسلّم» comes back «اتسلم» and «فعلًا» comes back "
        "«فعلا», measured 2026-12-28. Drawing them instead changes 150 pixels on a marked page "
        "and still loses the tanween, and ReportLab has no ActualText. Remove this marker when "
        "the text layer keeps the marks."
    ),
)
def test_the_text_layer_keeps_the_marks_the_writer_typed(tmp_path: Path) -> None:
    """A vocalised word has to come back vocalised, or search cannot find it."""
    source = tmp_path / "marks.pdf"
    _report(source, [["1", "اتسلّم فعلًا"]] + [_row(2)])
    text = "\n".join(page_texts(source))
    assert "اتسلّم" in text, "the shadda and the fatha are gone from the text layer"
    assert "فعلًا" in text, "the tanween is gone from the text layer"


def test_a_plain_font_from_the_same_file_cannot_take_the_letters_away(tmp_path: Path) -> None:
    """The reader tests build a plain TTFont from this very file, and ReportLab keeps
    one dynamic font per face name: whichever object claims the face first is the one
    every later name gets back. That plain font took the letters font's place in the
    full suite, the page still looked right, and only the text layer was wrong — which
    is how this shipped as green on its own and failed on the build machine.
    """
    from reportlab.pdfbase import pdfmetrics  # noqa: PLC0415 - the registry under test
    from reportlab.pdfbase.ttfonts import TTFont  # noqa: PLC0415

    face_file = str(FONT_DIR / "IBMPlexSansArabic-Regular.ttf")
    face_name = TTFont("AProbeOfTheFace", face_file).face.name
    # Start the way a fresh process that ran the reader tests first starts: the face
    # is unclaimed, and the first font to claim it is a plain one.
    pdfmetrics._fonts.pop(REGULAR, None)  # noqa: SLF001 - the registry under test
    pdfmetrics._dynFaceNames.pop(face_name, None)  # noqa: SLF001
    pdfmetrics.registerFont(TTFont("APlainCopyOfTheFace", face_file))
    _register_fonts()

    assert pdfmetrics.getFont(REGULAR) is not None
    assert type(pdfmetrics.getFont(REGULAR)).__name__ == "_LettersFont", (
        "a plain font from the same file took the face, so the letters map is gone"
    )

    source = tmp_path / "after-a-plain-font.pdf"
    _report(source, [_row(2)])
    text = "\n".join(page_texts(source))
    assert "الجدول تحت بيقارن كل بند" in text, "the letters did not survive the face collision"


def test_every_drawn_glyph_points_back_at_its_own_letters(tmp_path: Path) -> None:
    """The page draws the joined forms; the font's map is what says the letters.

    One layer, not two: the glyphs on the page are the joined forms Arabic needs
    and the pixels are what they always were, and the ToUnicode map points each
    glyph at its own letters (a joined lam-alef at both of them). This checks the
    map itself, and that the page still draws something.
    """
    pymupdf = pytest.importorskip("pymupdf", reason="the drawn glyphs need a PDF reader")
    source = tmp_path / "joined.pdf"
    _report(source, [_row(2)])
    with pymupdf.open(source) as document:
        text = "\n".join(page.get_text() for page in document)
    assert "تقرير المرحلة" in text, "the page's text layer does not give back the letters"
    # لام-ألف: one glyph, two letters.
    assert "إقفال" in text, "the lam-alef glyph lost one of its letters"
