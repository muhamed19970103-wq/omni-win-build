"""شاشة تنضيف الجدول: معاينة الأرقام، موافقة، وتراجع.

التنضيف بيعدّل بيانات المستخدم، فالقاعدة: **معاينة قبل التنفيذ وتراجع بعده**.
المعاينة بتقول كل رقم: كام خلية هتتقص، وكام عمود بيتحوّل لرقم، وكام صف وعمود
فاضيين هيتشالوا — والأرقام دي محسوبة من الجدول نفسه قبل أي تعديل.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from omni.analysis.clean_rows import CleanError, CleanPlan, apply_clean, plan_clean, restore
from omni.branding.catalog import t
from omni.format.reasons import arabic_reason
from omni.ui.components.buttons import Button


class TableCleanDialog(QDialog):
    """حوار واحد: معاينة، تنفيذ بعد الموافقة، وتراجع."""

    def __init__(self, connection: Any, source: str, parent: QWidget | None = None) -> None:
        """Build the dialog around one table."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.table_clean.title"))
        self._connection = connection
        self._source = source
        self._plan: CleanPlan | None = None
        self._backup: str | None = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)
        self.summary = QLabel(t("shell.table_clean.preview"), self)
        self.summary.setWordWrap(True)
        self.summary.setAlignment(Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.summary)
        buttons = QHBoxLayout()
        self.preview_button = Button(
            t("shell.table_clean.preview"), kind="secondary", size="md", parent=self
        )
        self.preview_button.clicked.connect(self.preview)
        self.apply_button = Button(
            t("shell.table_clean.apply"), kind="primary", size="md", parent=self
        )
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.confirm)
        self.undo_button = Button(t("shell.table_clean.undo"), kind="ghost", size="md", parent=self)
        self.undo_button.setEnabled(False)
        self.undo_button.clicked.connect(self.undo)
        for button in (self.preview_button, self.apply_button, self.undo_button):
            buttons.addWidget(button)
        layout.addLayout(buttons)
        # المعاينة بتتحسب أول ما الحوار يفتح: المستخدم بيشوف الأرقام قبل أي
        # ضغطة، والزرار «اعرض» بيعيد الحساب لو الجدول اتغيّر.
        self.preview()
        # الحوار بارتفاع محتواه: سطر واحد وزرارات مش محتاجين نافذة فاضية.
        # عرض كافي للسطر، وارتفاع على قد المحتوى: نافذة سطر واحد مش نافذة فاضية.
        self.summary.setMinimumWidth(680)
        layout.activate()
        self.setFixedSize(760, max(140, layout.sizeHint().height() + 24))

    def preview(self) -> CleanPlan | None:
        """احسب الخطة واعرض أرقامها — مفيش تعديل في الخطوة دي."""
        try:
            plan = plan_clean(self._connection, self._source)
        except (CleanError, Exception) as error:
            self.summary.setText(t("shell.table_clean.failed", reason=arabic_reason(error)))
            self.apply_button.setEnabled(False)
            return None
        self._plan = plan
        if plan.changes == 0:
            self.summary.setText(t("shell.table_clean.none"))
            self.apply_button.setEnabled(False)
            return plan
        self.summary.setText(
            t(
                "shell.table_clean.summary",
                trim=f"{plan.trim_cells:,}",
                numbers=f"{len(plan.number_columns):,}",
                rows=f"{len(plan.empty_rows):,}",
                columns=f"{len(plan.empty_columns):,}",
                before=f"{plan.rows_before:,}",
                after=f"{plan.rows_after:,}",
            )
        )
        self.apply_button.setEnabled(True)
        return plan

    def confirm(self) -> str | None:
        """نفّذ بعد الموافقة، واحفظ اسم النسخة للتراجع."""
        if self._plan is None:
            return None
        self._backup = apply_clean(self._connection, self._plan)
        self.undo_button.setEnabled(True)
        self.apply_button.setEnabled(False)
        self.summary.setText(t("shell.table_clean.done"))
        return self._backup

    def undo(self) -> int:
        """رجّع الجدول من النسخة، وارجع عدد الصفوف بعد الرجوع."""
        if self._backup is None:
            return 0
        rows = restore(self._connection, self._source, self._backup)
        self.summary.setText(t("shell.table_clean.undone", rows=f"{rows:,}"))
        self.undo_button.setEnabled(False)
        return rows
