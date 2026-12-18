"""قطع صغيرة مشتركة بين حوارات الأدوات: عنوان، عنوان حقل، وسطر أزرار.

الحوارات كانت بتفتح على حقول بلا عناوين وأزرار على الشمال. القطع دي بتخلّي
كل حوار بيقول إيه اللي بيعمله، وكل خانة ليها اسمها، والأزرار في مكان واحد
(«إلغاء» + الفعل الأساسي).
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from omni.branding.catalog import t
from omni.ui.components.buttons import Button

#: عرض الحوارات الموحّد: نفس المقاس لكل حوارات الأدوات.
DIALOG_WIDTH = 460


def heading(text: str, parent: QWidget) -> QLabel:
    """عنوان الحوار: سطر واحد بيقول الحوار بيعمل إيه."""
    label = QLabel(text, parent)
    label.setObjectName("DialogHeading")
    label.setWordWrap(True)
    label.setAlignment(Qt.AlignmentFlag.AlignRight)
    return label


def field_label(text: str, parent: QWidget) -> QLabel:
    """عنوان خانة: بيقول الخانة دي بتسأل عن إيه."""
    label = QLabel(text, parent)
    label.setObjectName("DialogFieldLabel")
    label.setAlignment(Qt.AlignmentFlag.AlignRight)
    return label


def buttons_row(parent: QWidget, primary: Any = None, *extra: Any) -> QHBoxLayout:
    """«إلغاء» وسطر الأزرار: الأساسي على اليمين، والباقي جنبه."""
    row = QHBoxLayout()
    row.setSpacing(8)
    row.addStretch(1)
    for widget in extra:
        row.addWidget(widget)
    if primary is not None:
        row.addWidget(primary)
    cancel = Button(t("shell.dialog.cancel"), kind="ghost", size="md", parent=parent)
    cancel.clicked.connect(parent.reject)  # type: ignore[attr-defined]
    row.addWidget(cancel)
    return row


def prepare(dialog: QWidget) -> QVBoxLayout:
    """هيّئ الحوار: عرض واحد، وهوامش ومسافات من نظام التصميم."""
    layout = QVBoxLayout(dialog)
    layout.setContentsMargins(18, 16, 18, 16)
    layout.setSpacing(8)
    dialog.setMinimumWidth(DIALOG_WIDTH)
    return layout
