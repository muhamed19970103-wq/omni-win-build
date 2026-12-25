"""The analysis headline is three facts, not six.

It used to read «صفّان · ٤ أعمدة · مفيش صفوف مكررة · مصاريف 1,200.50 · مجموع
«فاتورة» 1,200.50 (100.0%) · أكبر شهر 01-2026 1,200.50» — the total twice, six
facts on one line, one alignment. It now says the rows, the columns and one
number; the rest belongs to the table and the screen's own detail lines.
"""

from __future__ import annotations

import re

import polars as pl
import pytest

from omni.branding.catalog import t


@pytest.fixture
def money_frame() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "البيان": ["فاتورة", "سداد", "فاتورة"],
            "مدين": [1200.5, 0.0, 1200.5],
            "التاريخ": ["2026-01-05", "2026-01-09", "2026-01-05"],
        }
    )


def test_the_line_has_three_parts(qapp, money_frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(money_frame)
    line = screen.summary()
    assert line.count("·") == 2, f"the headline carries more than three facts: {line}"


def test_the_line_does_not_repeat_the_total(qapp, money_frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(money_frame)
    line = screen.summary()
    amounts = re.findall(r"\d[\d,]*\.\d{2}", line)
    assert amounts, f"the headline carries no total at all: {line}"
    assert len(amounts) == len(set(amounts)) == 1, (
        f"the same amount appears more than once on one line: {line}"
    )


def test_the_duplicates_sentence_left_the_headline(qapp, money_frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(money_frame)
    line = screen.summary()
    assert "مكررة" not in line, f"the duplicates sentence is back on the headline: {line}"
    assert t("shell.analysis.money.none") not in line, line


def test_the_analysis_table_does_not_show_hash_twice(qapp) -> None:
    """A file whose first column is «#» used to show two columns with that header."""
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    frame = pl.DataFrame({"#": [1, 2], "البيان": ["فاتورة", "سداد"], "مدين": [10.0, 20.0]})
    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    assert "#" in screen.data_columns(), "the file's own «#» column disappeared"
    assert t("shell.analysis.columns.index") != "#", (
        "the screen's row number still uses the file's own header"
    )


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    """The application, without pytest-qt: the build machine has no such plugin."""
    from PySide6.QtWidgets import QApplication as _App

    return _App.instance() or _App([])
