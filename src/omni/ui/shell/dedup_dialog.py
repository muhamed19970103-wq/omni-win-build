"""شاشة شيل التكرار: اختيار عمود، معاينة العدد، تأكيد، وتراجع.

الحذف مش بيتنفّذ قبل ما المستخدم يشوف **كام صف هيتشال** ويوافق. النسخة
الكاملة بتتحفظ قبل الحذف، فزرار التراجع بيرجّع الجدول زي ما كان بالظبط.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from omni.analysis.dedup_rows import (
    DedupError,
    DedupPlan,
    apply_plan,
    plan_duplicates,
    restore_dedup,
)
from omni.branding.catalog import t
from omni.format.reasons import arabic_reason
from omni.ui.components.buttons import Button


class DedupDialog(QDialog):
    """حوار واحد: العمود، الوضع، العدد، موافقة، وتراجع."""

    def __init__(
        self, connection: Any, source: str, columns: list[str], parent: QWidget | None = None
    ) -> None:
        """Build the dialog around one table and its columns."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.dedup.title"))
        self._connection = connection
        self._source = source
        self._plan: DedupPlan | None = None
        self._backup: str | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        self.column = QComboBox(self)
        self.column.addItems(columns)
        self.column.currentTextChanged.connect(lambda _text: self.preview())
        layout.addWidget(self.column)
        self.mode = QComboBox(self)
        self.mode.addItem(t("shell.dedup.mode_exact"), "exact")
        self.mode.addItem(t("shell.dedup.mode_fuzzy"), "fuzzy")
        self.mode.currentIndexChanged.connect(lambda _index: self.preview())
        layout.addWidget(self.mode)
        self.summary = QLabel(t("shell.dedup.pick"), self)
        self.summary.setWordWrap(True)
        self.summary.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.summary)
        buttons = QHBoxLayout()
        self.preview_button = Button(
            t("shell.dedup.preview"), kind="secondary", size="md", parent=self
        )
        self.preview_button.clicked.connect(self.preview)
        self.apply_button = Button(t("shell.dedup.apply"), kind="primary", size="md", parent=self)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.confirm)
        self.undo_button = Button(t("shell.dedup.undo"), kind="ghost", size="md", parent=self)
        self.undo_button.setEnabled(False)
        self.undo_button.clicked.connect(self.undo)
        for button in (self.preview_button, self.apply_button, self.undo_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)

    def preview(self) -> DedupPlan | None:
        """احسب الخطة واعرض العدد — مفيش حذف في الخطوة دي."""
        column = self.column.currentText()
        mode = str(self.mode.currentData())
        try:
            plan = plan_duplicates(self._connection, self._source, column, mode=mode)
        except (DedupError, Exception) as error:
            self.summary.setText(
                t(
                    "shell.dedup.failed",
                    reason=arabic_reason(error, doing=t("shell.doing.find_duplicates")),
                )
            )
            self.apply_button.setEnabled(False)
            return None
        self._plan = plan
        if not plan.drop_rowids:
            self.summary.setText(t("shell.dedup.none"))
            self.apply_button.setEnabled(False)
            return plan
        self.summary.setText(
            t(
                "shell.dedup.preview_line",
                dropped=f"{len(plan.drop_rowids):,}",
                before=f"{plan.rows_before:,}",
                after=f"{plan.rows_after:,}",
                groups=f"{plan.groups:,}",
            )
        )
        self.apply_button.setEnabled(True)
        return plan

    def confirm(self) -> str | None:
        """نفّذ بعد الموافقة، واحفظ اسم النسخة للتراجع."""
        if self._plan is None:
            return None
        self._backup = apply_plan(self._connection, self._plan)
        self.undo_button.setEnabled(True)
        self.apply_button.setEnabled(False)
        self.summary.setText(t("shell.dedup.done", count=f"{len(self._plan.drop_rowids):,}"))
        return self._backup

    def undo(self) -> int:
        """رجّع الجدول من النسخة، وارجع عدد الصفوف بعد الرجوع."""
        if self._backup is None:
            return 0
        rows = restore_dedup(self._connection, self._source, self._backup)
        self.summary.setText(t("shell.dedup.undone", count=f"{rows:,}"))
        self.undo_button.setEnabled(False)
        return rows
