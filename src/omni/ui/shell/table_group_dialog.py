"""حوار التجميع: تختار الأعمدة، والجدول بيتجمّع عليها في الخيط الخلفي.

التجميع مش بيلمس البيانات: بيعمل جدول ناتج فيه صف لكل مجموعة، وعدّاد صفوف،
ومجموع كل عمود رقمي — نفس منطق `group_by` في المحرك.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.ui.components.buttons import Button


class TableGroupDialog(QDialog):
    """قايمة أعمدة بعلامات، وزرار واحد بيرجّع المختار."""

    def __init__(self, columns: list[str], parent: QWidget | None = None) -> None:
        """Build the list from the open table's own columns."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.group.title"))
        self.columns = [str(column) for column in columns]
        self.keys: list[str] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        self.hint = QLabel(t("shell.group.hint"), self)
        self.hint.setWordWrap(True)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.hint)
        self.list = QListWidget(self)
        self.list.setObjectName("GroupColumns")
        for column in self.columns:
            item = QListWidgetItem(column, self.list)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
        layout.addWidget(self.list)
        self.error = QLabel("", self)
        self.error.setObjectName("muted")
        self.error.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.error)
        buttons = QHBoxLayout()
        self.cancel_button = Button(t("shell.dialog.cancel"), kind="ghost", size="md", parent=self)
        self.cancel_button.clicked.connect(self.reject)
        self.run_button = Button(t("shell.group.run"), kind="primary", size="md", parent=self)
        self.run_button.clicked.connect(self.accept_keys)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.run_button)
        layout.addLayout(buttons)
        self.list.itemChanged.connect(self._clear_error)
        # الحوار على قد محتواه: قايمة بارتفاع صفوفها (بحد أقصى ٨ صفوف ظاهرة)،
        # مش صندوق أبيض فاضي حوالين خمس عناصر.
        rows = max(len(self.columns), 1)
        self.list.setFixedHeight(min(rows, 8) * 26 + 6)
        self.list.setMinimumWidth(420)
        layout.activate()
        self.setFixedSize(520, layout.sizeHint().height() + 24)

    def _clear_error(self, *_args: Any) -> None:
        """علامة جديدة بتشيل رسالة الخطأ القديمة."""
        self.error.setText("")

    def chosen(self) -> list[str]:
        """الأعمدة اللي عليها علامة، بترتيب ظهورها في الجدول."""
        picked: list[str] = []
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                picked.append(str(item.text()))
        return picked

    def accept_keys(self) -> None:
        """اقبل لو فيه عمود مختار، وإلا قول للمستخدم إن الاختيار ناقص."""
        picked = self.chosen()
        if not picked:
            self.error.setText(t("shell.group.pick_one"))
            return
        self.keys = picked
        self.accept()
