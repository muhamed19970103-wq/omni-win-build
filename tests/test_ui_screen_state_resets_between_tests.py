"""حالة الشاشة ما بتتسرّبش من تست لتست: الخط والستايل والوضع بيرجعوا لافتراضيهم.

العيب اللي الاختبار ده بيحرسه: الخط والستايل الشغال حالة عامة على
`QApplication`. تست بيقيس على خط كبير، أو بيجرّب الوضع الداكن، بيسيبها وراه؛
فتست تاني (زي مقارنة عرض النص المرسوم بعرض الخانة) بيفشل بعد تركيبة معيّنة
وبينجح لوحده — أحمر عشوائي على CI.
"""

from __future__ import annotations

import pytest

pytest.importorskip("PySide6")
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from omni.ui import b_theme
from omni.ui.app import create_app
from screen_state import default_font, reset_screen_state


def _dirty(application: QApplication) -> None:
    """تست بيسيب وراه خط كبير وستايل ممسوح ووضع داكن."""
    b_theme.apply(application, "dark")
    font = QFont(application.font())
    font.setPointSize(16)
    application.setFont(font)
    application.setStyleSheet("")


def test_a_dirty_application_is_put_back_to_the_default_state() -> None:
    application = create_app([])
    _dirty(application)
    assert application.font().pointSize() == 16, "الضابط: التست ما غيّرش الخط"
    assert reset_screen_state(application) is True, "الحالة المتسخة ما اترجعتش"
    assert application.font() == default_font(), application.font().family()
    assert application.styleSheet() == b_theme.sheet_for("light")
    assert b_theme.current_mode(application) == "light"


def test_a_clean_application_is_not_repainted_for_nothing() -> None:
    application = create_app([])
    reset_screen_state(application)
    assert reset_screen_state(application) is False, "إعادة التلوين اتعملت والشاشة سليمة"
