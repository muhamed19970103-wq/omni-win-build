"""حالة الشاشة العامة: إرجاع `QApplication` لخط التطبيق ووضعه الفاتح.

الخط والستايل الشغال والوضع (فاتح/داكن) حالة واحدة على التطبيق كله، مش على
الودجت: تست بيقيس على خط 16pt أو بيجرّب الوضع الداكن بيسيبها وراه للتست اللي
بعده، والفشل بيظهر في تست تاني خالص وبينجح لوحده. الدالة هنا هي الإرجاع
نفسه، و`tests/conftest.py` بينادي عليها بعد كل تست.
"""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from omni.ui import b_theme

__all__ = ["default_font", "reset_screen_state"]


def default_font() -> QFont:
    """خط التطبيق الافتراضي: عيلة التصميم بمقاسها الافتراضي."""
    return QFont(str(b_theme.tokens()["typography"]["family"]["primary"]))


def reset_screen_state(application: QApplication) -> bool:
    """إرجاع التطبيق لحالته الافتراضية، وبيرجّع `True` لو كان محتاج إرجاع.

    المقارنة قبل الإرجاع مقصودة: إعادة تلوين الشجرة كلها بتلف على كل ودجت
    (`b_theme.apply`)، فلو التست ما لمستش الشاشة مش هنعمل الشغل ده.
    """
    if (
        application.styleSheet() == b_theme.sheet_for("light")
        and application.font() == default_font()
    ):
        return False
    b_theme.apply(application, "light")
    return True
