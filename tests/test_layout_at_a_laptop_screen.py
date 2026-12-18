"""التخطيط على لابتوب 1366×768: مفيش حاجة بتطلع بره النافذة.

محمد على لابتوب، والتخطيط كان بيطلب حوالي ١٤٠٠ بكسل: الشريط الجانبي وأيقوناته
كانوا بيقعدوا على حافة النافذة بالحرف فبيبانوا مقطوعين، وكان فيه شريط تمرير
أفقي تحت. التست ده بيقيس الهندسة الفعلية: أي ويدجت ظاهر وحافته اليمين أو
الشمال بره النافذة = فشل، مش «شكل مش حلو».
"""

from __future__ import annotations

import os

import duckdb
import pandas as pd
import pytest
from PySide6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import main_window
from omni.ui.grid import DuckTableModel

#: المقاسين اللي محمد بيشتغل عليهم: لابتوبه 1366×768، وشاشة أكبر 1440×900.
SCREENS = ((1366, 768), (1440, 900))


@pytest.fixture(scope="module")
def app():
    """QApplication واحدة، لأن النافذة هنا نافذة حقيقية مش صورة."""
    return QApplication.instance() or QApplication([])


def _model() -> DuckTableModel:
    frame = pd.DataFrame(
        {
            "الشهر": ["يناير", "فبراير", "مارس"],
            "الحساب": ["حساب 101", "حساب 102", "حساب 103"],
            "المبلغ": [12000.0, 84500.5, -3200.0],
            "المستند": ["INV-1001", "INV-1002", "INV-1003"],
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


def _settle() -> None:
    """خلّي التخطيط يستقر قبل ما تقيس: القياس قبل كده بيقرا مقاسات قديمة."""
    for _ in range(8):
        QApplication.processEvents()


@pytest.mark.parametrize(("width", "height"), SCREENS)
def test_no_widget_hangs_over_the_window_edge(width: int, height: int) -> None:
    """كل ويدجت ظاهر جوه حدود النافذة على 1366×768 و1440×900."""
    window = main_window(_model(), dataset_label="دفتر أستاذ تجريبي", theme_name="light")
    window.resize(width, height)
    window.show()
    _settle()
    overflow: list[str] = []
    for child in window.findChildren(object):
        if not hasattr(child, "isVisible") or not hasattr(child, "mapTo"):
            continue
        if not child.isVisible() or child.width() <= 1:
            continue
        left = child.mapTo(window, child.rect().topLeft()).x()
        right = left + child.width()
        if right <= 0 or left >= width:
            # ويدجت مخبّي بره الشاشة بالكامل (زي QTabBar الداخلي لـQStackedWidget)
            continue
        if left < -1 or right > width + 1:
            overflow.append(f"{type(child).__name__}({child.objectName()!r}) {left}..{right}")
    window.close()
    assert overflow == [], f"على {width}×{height}: {overflow[:6]}"


@pytest.mark.parametrize(("width", "height"), SCREENS)
def test_the_sidebar_icons_are_not_on_the_window_edge(width: int, height: int) -> None:
    """أيقونات الضلع بتبعد عن حافة النافذة، مش واخداها بالحرف (كانت بتبان مقطوعة)."""
    from omni.ui.shell.b_shell import SideNav

    window = main_window(_model(), dataset_label="دفتر أستاذ تجريبي", theme_name="light")
    window.resize(width, height)
    window.show()
    _settle()
    sidebar = window.findChild(SideNav)
    assert sidebar is not None
    icons = [child for child in sidebar.findChildren(object) if child.objectName() == "NavIcon"]
    assert icons, "مفيش أيقونات في الضلع"
    tight = []
    for icon in icons:
        right = icon.mapTo(window, icon.rect().topLeft()).x() + icon.width()
        if right > width - 4:
            tight.append(f"{icon.text()!r} عند {right}")
    window.close()
    assert tight == [], f"على {width}×{height}: {tight}"


@pytest.mark.parametrize(("width", "height"), SCREENS)
def test_the_content_needs_no_horizontal_scroll(width: int, height: int) -> None:
    """مفيش شريط تمرير أفقي على النافذة: المحتوى بيدخل في العرض المتاح."""
    window = main_window(_model(), dataset_label="دفتر أستاذ تجريبي", theme_name="light")
    window.resize(width, height)
    window.show()
    _settle()
    scroll = window.centralWidget()
    bar = scroll.horizontalScrollBar() if hasattr(scroll, "horizontalScrollBar") else None
    visible = bool(bar is not None and bar.isVisible())
    maximum = int(bar.maximum()) if bar is not None else 0
    window.close()
    assert not visible, f"على {width}×{height}: شريط أفقي ظاهر بمدى {maximum}"
    assert maximum == 0
