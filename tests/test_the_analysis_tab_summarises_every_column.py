"""تاب التحليل: ملخص كل عمود جانب الجدول، على نوعه.

رقمي: مجموع · عدد · أكبر · أصغر. تاريخ: أول · آخر · عدد الشهور.
نص: قيم مختلفة · الأكثر تكرارًا.
"""

from __future__ import annotations

import os

import polars as pl
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="module")
def app():
    from omni.ui.app import create_app  # noqa: PLC0415 - يحتاج Qt

    return create_app([])


@pytest.fixture
def frame() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "البيان": ["فاتورة", "سداد", "فاتورة", "سداد", "فاتورة"],
            "مدين": [1200.5, 0.0, 300.0, 0.0, 500.0],
            "التاريخ": ["2026-01-05", "2026-01-09", "2026-02-01", "2026-03-11", "2026-03-20"],
        }
    )


def _lines(screen) -> list[str]:
    from PySide6.QtWidgets import QLabel  # noqa: PLC0415 - يحتاج Qt

    panel = screen.findChild(type(screen._summary_card), "columnSummary")
    assert panel is not None
    return [label.text() for label in panel.findChildren(QLabel)]


def test_every_column_gets_a_line_beside_the_table(app, frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    lines = _lines(screen)
    joined = "\n".join(lines)
    assert "ملخص الأعمدة" in joined
    for name in frame.columns:
        assert any(line.startswith(f"{name}:") for line in lines), (name, lines)


def test_a_number_column_shows_sum_count_largest_smallest(app, frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    line = next(text for text in _lines(screen) if text.startswith("مدين:"))
    assert "مجموع" in line and "عدد" in line and "أكبر" in line and "أصغر" in line
    assert "2,000.50" in line, line          # 1200.5 + 300 + 500
    assert "1,200.50" in line and "0.00" in line, line


def test_a_date_column_shows_first_last_and_month_count(app, frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    line = next(text for text in _lines(screen) if text.startswith("التاريخ:"))
    assert "أول" in line and "آخر" in line and "عدد الشهور" in line
    assert "3" in line, line                  # يناير وفبراير ومارس


def test_a_text_column_shows_distinct_and_the_most_frequent(app, frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    line = next(text for text in _lines(screen) if text.startswith("البيان:"))
    assert "قيم مختلفة" in line and "الأكثر تكرارًا" in line
    assert "فاتورة" in line, line


def test_the_panel_empties_with_the_frame(app, frame: pl.DataFrame) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    screen.set_frame(None)
    lines = _lines(screen)
    assert lines == ["ملخص الأعمدة"], lines


def test_one_monthly_chart_of_the_first_number_column(app, frame: pl.DataFrame) -> None:
    """رسم واحد: مجموع أول عمود رقمي لكل شهر، والتسمية بتقول العمود والشهور."""
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(frame)
    labels, values = screen._chart.points()
    assert labels == ["2026-01", "2026-02", "2026-03"], labels
    assert [round(float(value), 2) for value in values] == [1200.5, 300.0, 500.0], list(values)
    assert screen._chart_card.isVisibleTo(screen) is True
    assert "مدين" in screen._chart_caption.text()
    assert "3" in screen._chart_caption.text()


def test_a_frame_without_dates_says_there_is_no_chart(app) -> None:
    from omni.ui.shell.analysis import AnalysisScreen  # noqa: PLC0415 - يحتاج Qt

    screen = AnalysisScreen(None, "light")
    screen.set_frame(pl.DataFrame({"البيان": ["أ", "ب"], "مدين": [1.0, 2.0]}))
    assert screen._chart_card.isVisibleTo(screen) is False
    labels, values = screen._chart.points()
    assert labels == [] and len(values) == 0
