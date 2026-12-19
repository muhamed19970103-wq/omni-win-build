"""حوار البحث في الصفوف: خانة واحدة، والبحث بيجري على الجدول كله."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from omni.branding.catalog import t
from omni.ui.components.buttons import Button


class TableSearchDialog(QDialog):
    """خانة بحث واحدة، بارتفاع محتواها."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the box and its two buttons."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.find.title"))
        self.query = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        self.hint = QLabel(t("shell.find.hint"), self)
        self.hint.setWordWrap(True)
        self.hint.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.hint)
        self.field = QLineEdit(self)
        self.field.setObjectName("findField")
        self.field.setPlaceholderText(t("shell.find.placeholder"))
        self.field.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.field.setClearButtonEnabled(True)
        self.field.returnPressed.connect(self.accept_query)
        layout.addWidget(self.field)
        self.error = QLabel("", self)
        self.error.setObjectName("muted")
        self.error.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.error)
        buttons = QHBoxLayout()
        self.cancel_button = Button(t("shell.dialog.cancel"), kind="ghost", size="md", parent=self)
        self.cancel_button.clicked.connect(self.reject)
        self.run_button = Button(t("shell.find.run"), kind="primary", size="md", parent=self)
        self.run_button.clicked.connect(self.accept_query)
        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.run_button)
        layout.addLayout(buttons)
        self.field.setMinimumWidth(520)
        layout.activate()
        self.setFixedSize(580, layout.sizeHint().height() + 24)

    def accept_query(self) -> None:
        """اقبل لو فيه نص، وإلا اشرح النقص."""
        text = self.field.text().strip()
        if not text:
            self.error.setText(t("shell.find.empty"))
            return
        self.query = text
        self.accept()
