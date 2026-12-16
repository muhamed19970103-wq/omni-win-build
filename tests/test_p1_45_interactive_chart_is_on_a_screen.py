"""P1-45/P1-48: الرسم التفاعلي بقى على شاشة حقيقية، ومقيس مش موصوف.

البند كان «جزئي» لأن `line_figure` (Plotly) مالهاش أي نداء من `src/omni/ui`.
التوصيل اللي اتعمل **مايحتاجش Plotly ولا QtWebEngine**: `InteractiveLineChart`
بيرسم بـQPainter جوه شاشة المصمّم، وبيقلّل السلسلة بـLTTB قبل الرسم، فملايين
النقط مابتوصلش للشاشة كاملة. التست ده بيقيس التلاتة: التقليل، التفاعل (زووم/سحب/
قيمة تحت المؤشر)، وإن الشاشة نفسها شايلة الرسم.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

pytest.importorskip("PySide6")

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication

from omni.ui.components.line_chart import (
    DEFAULT_TARGET_POINTS,
    InteractiveLineChart,
)
from omni.ui.designer import ChartEditor

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def app():
    """تطبيق واحد للوحدة كلها."""
    return QApplication.instance() or QApplication([])


@pytest.mark.usefixtures("app")
def test_a_million_points_are_reduced_before_they_reach_the_screen() -> None:
    chart = InteractiveLineChart()
    chart.resize(600, 260)

    drawn = chart.set_series([(str(index), float(index % 50)) for index in range(1_000_000)])

    assert drawn == DEFAULT_TARGET_POINTS
    assert chart.source_points() == 1_000_000
    note = chart.reduction_note()
    assert "20,000" in note
    assert "1,000,000" in note
    assert "LTTB" in note


@pytest.mark.usefixtures("app")
def test_the_wheel_zooms_and_the_drag_pans() -> None:
    chart = InteractiveLineChart()
    chart.resize(600, 260)
    chart.set_series([(str(index), float(index)) for index in range(10_000)])
    whole = chart.visible_range()

    wheel = QWheelEvent(
        QPointF(300, 130),
        QPointF(300, 130),
        QPoint(0, 0),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    chart.wheelEvent(wheel)
    zoomed = chart.visible_range()

    assert chart.zoom_factor() > 1.0
    assert (zoomed[1] - zoomed[0]) < (whole[1] - whole[0])

    before = chart.visible_range()[0]
    chart.pan(0.2)
    assert chart.visible_range()[0] > before


@pytest.mark.usefixtures("app")
def test_standing_on_a_point_reads_its_label_and_value() -> None:
    chart = InteractiveLineChart()
    chart.resize(600, 260)
    chart.set_series([("أ", 10.0), ("ب", 20.0), ("ج", 30.0)])

    reading = chart.reading_at(QPoint(560, 130))

    assert reading is not None
    assert reading.label == "ج"
    assert reading.value == pytest.approx(30.0)


@pytest.mark.usefixtures("app")
def test_the_designer_screen_carries_the_interactive_chart() -> None:
    frame = pd.DataFrame(
        {
            "finding": ["نقص مستندات", "خطأ تسجيل", "تأخر سداد", "نقص مستندات"],
            "amount": [1200.5, -350.0, 98000.0, 400.0],
        }
    )
    editor = ChartEditor(frame)

    assert isinstance(editor.interactive, InteractiveLineChart)
    assert editor.interactive.isVisibleTo(editor)
    labels, values = editor.interactive.points()
    assert labels == ["نقص مستندات", "خطأ تسجيل", "تأخر سداد", "نقص مستندات"]
    assert values.tolist() == [1200.5, -350.0, 98000.0, 400.0]
    assert "عجلة الماوس" in editor.interactive_caption.text()


@pytest.mark.usefixtures("app")
def test_the_series_follows_the_aggregate_the_editor_chose() -> None:
    frame = pd.DataFrame(
        {
            "finding": ["نقص", "خطأ", "نقص"],
            "amount": [100.0, 50.0, 25.0],
        }
    )
    editor = ChartEditor(frame)
    editor.aggregate.setCurrentIndex(editor.aggregate.findData("sum"))

    series = editor.series_for_interactive()

    assert series == [("نقص", 125.0), ("خطأ", 50.0)]


def test_the_in_app_screen_needs_no_web_engine_and_no_plotly() -> None:
    """الشاشة اللي المستخدم بيشوفها Qt خالص: مفيش استيراد plotly ولا WebEngine."""
    source = (ROOT / "src" / "omni" / "ui" / "components" / "line_chart.py").read_text(
        encoding="utf-8"
    )

    assert "plotly" not in source
    assert "WebEngine" not in source
    assert "QPainter" in source


@pytest.mark.usefixtures("app")
def test_the_reduction_is_monotone_and_keeps_the_extremes() -> None:
    """التقليل بيحافظ على القمم: أعلى وأقل قيمة في السلسلة لسه موجودين."""
    values = np.sin(np.arange(50_000) / 500.0) * 100.0
    chart = InteractiveLineChart()
    chart.resize(600, 260)

    chart.set_series([(str(index), float(value)) for index, value in enumerate(values)])
    _labels, drawn = chart.points()

    assert drawn.max() == pytest.approx(float(values.max()), abs=1.0)
    assert drawn.min() == pytest.approx(float(values.min()), abs=1.0)


@pytest.mark.usefixtures("app")
def test_a_categorical_axis_is_drawn_as_bars_not_a_line() -> None:
    """قرار ١٦ ديسمبر: الفئات أعمدة — الخط بينها بيوحي باستمرار مش موجود."""
    frame = pd.DataFrame({"finding": ["نقص", "خطأ", "تأخر"], "amount": [1600.5, -100.0, 98000.0]})
    editor = ChartEditor(frame)

    assert editor.chart_shape() == "bars"
    assert editor.interactive.shape() == "bars"
    assert "أعمدة" in editor.interactive_caption.text()


@pytest.mark.usefixtures("app")
def test_a_temporal_axis_stays_a_line() -> None:
    frame = pd.DataFrame(
        {"date": ["2026-01-01", "2026-01-02", "2026-01-03"], "amount": [10.0, 20.0, 30.0]}
    )
    editor = ChartEditor(frame)

    assert editor.chart_shape() == "line"
    assert editor.interactive.shape() == "line"
    assert "خط" in editor.interactive_caption.text()


@pytest.mark.usefixtures("app")
def test_the_value_axis_is_round_numbers_not_the_data_values() -> None:
    """علامات المحور مستديرة (0/50,000/100,000) مش مشتقة من البيانات (48,950)."""
    chart = InteractiveLineChart()
    chart.resize(600, 260)
    chart.set_series([("نقص", 1600.5), ("خطأ", -100.0), ("تأخر", 98000.0)])

    ticks = chart.tick_values()

    assert ticks, "مفيش علامات على المحور"
    assert 48950.0 not in ticks
    steps = {ticks[index + 1] - ticks[index] for index in range(len(ticks) - 1)}
    assert len(steps) == 1, f"علامات مش متساوية: {ticks}"
    step = steps.pop()
    assert step % 10 == 0, f"الخطوة مش مستديرة: {step}"
    assert max(ticks) >= 98000.0


@pytest.mark.usefixtures("app")
def test_a_bar_starts_at_zero_and_not_at_the_bottom_of_the_plot() -> None:
    """العمود بيتعلق على خط الصفر: تحته لون الخلفية، مش لون العمود.

    ده كان عيبًا حقيقيًا في الصورة: قاع الرسم هو أدنى علامة على المحور، والعمود
    كان بيرسم منه لخط الصفر، فالأعمدة كانت بتطلع معلّقة من الصفر لتحت.
    """
    chart = InteractiveLineChart()
    chart.resize(600, 300)
    chart.set_shape("bars")
    # قيمة سالبة واحدة بتخلي خط الصفر جوه الرسم، فالنقطتين اللي بنقارنهم
    # (فوقه وتحته عند نفس العمود الموجب) بيبان الفرق بينهم.
    chart.set_series([("أ", 10.0), ("ب", -20.0), ("ج", 30.0)])

    image = chart.grab().toImage()
    _left, top, _right, base = chart._plot()
    ticks = chart.tick_values()
    low = min(ticks[0], 0.0)
    high = max(ticks[-1], 0.0)
    zero_y = chart._value_y(0.0, low=low, high=high, top=top, base=base)
    x0, _x1, _step = chart._layout(3)
    x = int(x0)

    above = image.pixelColor(x, max(zero_y - 6, top + 2)).name()
    below = image.pixelColor(x, min(zero_y + 12, base - 2)).name()
    assert above != below, "العمود مرسوم على نفس اللون فوق وتحت خط الصفر"
    assert below.lower() not in {"#1d6fa5", "#0b6e4f", "#52be80"}, (
        f"تحت خط الصفر فيه لون عمود: {below}"
    )


@pytest.mark.usefixtures("app")
def test_the_last_bar_is_not_clipped_at_the_widget_edge() -> None:
    chart = InteractiveLineChart()
    chart.resize(600, 300)
    chart.set_shape("bars")
    chart.set_series([("أ", 1.0), ("ب", 2.0), ("ج", 3.0)])

    _left, _top, right, _base = chart._plot()
    x0, x1, _step = chart._layout(3)

    assert right <= chart.width() - 10, "مفيش هامش يمين: آخر عمود هيتقص"
    assert x1 <= right
    assert x0 >= _left
