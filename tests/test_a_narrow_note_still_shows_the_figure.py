"""الرقم بيفضل على الشاشة في خانة ضيقة، ما دام بيدخلها لوحده.

DF-38 (١٢ ديسمبر ٢٠٢٦): عند ٨٠ بكسل كانت الخانة بتعرض «قيد غير مرحّ…» — الكلام
حوالين المبلغ بيفضل والمبلغ نفسه بيغيب، وهو اللي القارئ جه يشوفه. الرقم هنا
بيدخل الخانة كامل، فبيتعرض لوحده؛ وأضيق من كده بيرجع للسلوك القديم (كلام
مقطوع) لأن رقم مقصوص بيتقري غلط.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")

from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import QApplication

from omni.ui.components.data_table import fitted_words

NOTE = "قيد غير مرحّل بمبلغ 5,000.00"
FIGURE = "5,000.00"


@pytest.fixture(scope="module")
def full() -> QFontMetrics:
    application = QApplication.instance() or QApplication([])
    assert application is not None
    return QFontMetrics(QFont())


def test_the_figure_is_shown_alone_when_only_it_fits(full: QFontMetrics) -> None:
    """DF-38: خانة ضيقة كان الرقم بيغيب منها وهو داخل فيها لوحده.

    قبل الإصلاح، عند ٨٠ بكسل كانت الخانة بتعرض «قيد غير مرحّ…» — الكلام حوالين
    الرقم بيفضل والرقم نفسه بيختفي، وهو اللي القارئ جه يشوفه.
    """
    note = "قيد غير مرحّل بمبلغ 5,000.00"
    figure = "5,000.00"
    alone = full.horizontalAdvance(figure)
    drawn = fitted_words(full, note, alone + 8)
    assert drawn == figure, drawn


def test_below_the_figure_width_the_words_are_still_better_than_a_cut_figure(
    full: QFontMetrics,
) -> None:
    """أضيق من الرقم نفسه: مفيش رقم مقصوص، والكلام بيفضل زي الأول."""
    note = "قيد غير مرحّل بمبلغ 5,000.00"
    narrow = full.horizontalAdvance("5,000.00") - 4
    drawn = fitted_words(full, note, narrow)
    assert "5,000.00" not in drawn, drawn
    assert "…" in drawn, drawn
