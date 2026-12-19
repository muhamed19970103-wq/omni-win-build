"""شاشة تحديد وتصدير: شرط، عدّاد، وتصدير الصفوف المطابقة كجدول جديد.

الأصل ما بيتغيّرش: التصدير بيبني جدول جديد جنبه. والعدّاد بيتحسب قبل
التصدير عشان المستخدم يشوف كام صف قبل ما يطلّعه.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from omni.analysis.selection import (
    OPERATORS,
    Selection,
    SelectionError,
    count_selection,
    export_selection,
)
from omni.branding.catalog import t
from omni.format.reasons import arabic_reason
from omni.ui.components.buttons import Button
from omni.ui.shell.dialog_bits import buttons_row, field_label, heading, prepare


class SelectionDialog(QDialog):
    """اختيار عمود وشرط وقيمة، ثم تصدير المطابق كجدول جديد."""

    def __init__(
        self, connection: Any, source: str, columns: list[str], parent: QWidget | None = None
    ) -> None:
        """Build the dialog around one table."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.selection.title"))
        self._connection = connection
        self._source = source
        self.result_table: Selection | None = None
        layout = prepare(self)
        layout.addWidget(heading(t("shell.dialog.heading.selection"), self))
        row = QHBoxLayout()
        row.setSpacing(8)
        self.column = QComboBox(self)
        self.column.addItems(columns)
        self.operator = QComboBox(self)
        for label in OPERATORS:
            self.operator.addItem(label, label)
        self.value = QLineEdit(self)
        self.value.setPlaceholderText(t("shell.selection.value_hint"))
        for key, widget in (
            ("shell.dialog.label.column", self.column),
            ("shell.dialog.label.operator", self.operator),
            ("shell.dialog.label.value", self.value),
        ):
            cell = QVBoxLayout()
            cell.setSpacing(2)
            cell.addWidget(field_label(t(key), self))
            cell.addWidget(widget)
            row.addLayout(cell, 1)
        layout.addLayout(row)
        self.summary = QLabel(t("shell.selection.pick"), self)
        self.summary.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.count_button = Button(
            t("shell.selection.count"), kind="secondary", size="md", parent=self
        )
        self.count_button.clicked.connect(self.count)
        self.export_button = Button(
            t("shell.selection.export"), kind="primary", size="md", parent=self
        )
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export)
        layout.addStretch(1)
        layout.addLayout(buttons_row(self, self.export_button, self.count_button))

    def count(self) -> int:
        """عدّ المطابق، وخلّي التصدير متاح لو فيه صف واحد على الأقل."""
        try:
            rows = count_selection(
                self._connection,
                self._source,
                self.column.currentText(),
                str(self.operator.currentData()),
                self.value.text(),
            )
        except SelectionError as error:
            self.summary.setText(t("shell.selection.failed", reason=arabic_reason(error)))
            self.export_button.setEnabled(False)
            return 0
        self.summary.setText(t("shell.selection.count_line", count=f"{rows:,}"))
        self.export_button.setEnabled(rows > 0)
        return rows

    def export(self) -> Selection | None:
        """انسخ المطابق لجدول جديد وارجع اسمه وعدده."""
        try:
            selection = export_selection(
                self._connection,
                self._source,
                self.column.currentText(),
                str(self.operator.currentData()),
                self.value.text(),
            )
        except SelectionError as error:
            self.summary.setText(t("shell.selection.failed", reason=arabic_reason(error)))
            return None
        self.result_table = selection
        self.summary.setText(
            t("shell.selection.exported", table=selection.target, count=f"{selection.rows:,}")
        )
        return selection
