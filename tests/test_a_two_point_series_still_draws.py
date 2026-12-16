"""سلسلة من نقطتين لازم تترسم، مش تضرب.

العيب اللي الاختبار ده بيحرسه: ودجت ضيّق بيحسب هدف تقليل ٢، و`lttb` كان
بيرفض أي هدف أقل من `MIN_LTTB_POINTS` — فسلسلة من نقطتين كانت بترمي
`ValueError: target must be at least 3 points, not 2` بدل ما ترسم.

الحد الأدنى لسه بيتفرض على السلسلة الطويلة (شوف
`tests/test_viz_aggregation_integrity.py::test_a_target_below_three_points_is_refused`)،
اللي بيتغيّر هنا إن السلسلة الأقصر من الهدف مش محتاجة تقليل من الأساس.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

from omni.viz.aggregate import MIN_LTTB_POINTS, lttb

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from omni.ui.components.line_chart import InteractiveLineChart


@pytest.fixture(scope="module", autouse=True)
def app():
    """واحد لكل الملف، زي أي تست واجهة تاني."""
    return QApplication.instance() or QApplication([])


def test_two_points_asked_for_two_points_are_not_a_bad_target() -> None:
    """هدف ٢ على سلسلة من نقطتين = السلسلة كلها، مش استثناء."""
    kept = lttb([0.0, 1.0], [5.0, 7.0], 2)
    assert list(kept) == [0, 1]


def test_a_long_series_still_refuses_a_target_below_the_minimum() -> None:
    """التحكّم السلبي: ١٠٠٠ نقطة بهدف ٢ لسه بيترفض."""
    x = np.arange(1000, dtype=float)
    with pytest.raises(ValueError, match="at least"):
        lttb(x, np.sin(x / 10.0), 2)


def test_the_chart_widget_draws_a_two_point_series() -> None:
    """الودجت نفسه: نقطتين بتترسم، وعدد النقط المعروضة ٢."""
    chart = InteractiveLineChart()
    shown = chart.set_series([("يناير", 1250.0), ("فبراير", -900.0)], target=2)
    assert shown == 2
    _labels, values = chart.points()
    assert len(values) == 2
    assert chart.reduction_note() == ""
    chart.close()


def test_the_chart_widget_never_asks_for_fewer_than_the_minimum() -> None:
    """سلسلة طويلة بهدف صغير: الهدف بيترفع للحد الأدنى بدل ما يضرب."""
    chart = InteractiveLineChart()
    shown = chart.set_series([(str(index), float(index)) for index in range(100)], target=2)
    assert shown == MIN_LTTB_POINTS
    chart.close()
