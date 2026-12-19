"""حوار اختيار الأعمدة: علامة لكل عمود ظاهر، والإخفاء على الشاشة بس."""

from __future__ import annotations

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


class TableColumnsDialog(QDialog):
    """قايمة الأعمدة كلها بعلامات؛ المخفي بيبدأ من غير علامة."""

    def __init__(self, columns: list[str], hidden: set[str], parent: QWidget | None = None) -> None:
        """Build the list from the open table's columns and its hidden set."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.columns.title"))
        self.columns = [str(column) for column in columns]
        self._hidden = {str(name) for name in hidden}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        self.hint = QLabel(t("shell.columns.hint"), self)
        self.hint.setWordWrap(True)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.hint)
        self.list = QListWidget(self)
        self.list.setObjectName("ColumnChoice")
        for column in self.columns:
            item = QListWidgetItem(column, self.list)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Unchecked if column in self._hidden else Qt.CheckState.Checked
            )
        layout.addWidget(self.list)
        self.error = QLabel("", self)
        self.error.setObjectName("muted")
        self.error.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.error)
        buttons = QHBoxLayout()
        self.cancel_button = Button(t("shell.dialog.cancel"), kind="ghost", size="md", parent=self)
        self.cancel_button.clicked.connect(self.reject)
        self.run_button = Button(t("shell.columns.run"), kind="primary", size="md", parent=self)
        self.run_button.clicked.connect(self.accept_columns)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.run_button)
        layout.addLayout(buttons)
        rows = max(len(self.columns), 1)
        self.list.setFixedHeight(min(rows, 8) * 26 + 6)
        self.list.setMinimumWidth(420)
        layout.activate()
        self.setFixedSize(520, layout.sizeHint().height() + 24)

    def visible_columns(self) -> list[str]:
        """الأعمدة اللي عليها علامة، بترتيب الجدول."""
        picked: list[str] = []
        for row in range(self.list.count()):
            item = self.list.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                picked.append(str(item.text()))
        return picked

    def accept_columns(self) -> None:
        """اقبل لو فيه عمود ظاهر، وإلا اشرح النقص."""
        if not self.visible_columns():
            self.error.setText(t("shell.columns.pick_one"))
            return
        self.accept()
