"""شاشتين: فصل جزء من الجدول في جدول تاني، ودمج جدولين على مفتاح.

الاتنين بيعرضوا الخطة بالأرقام الأول (كام صف هيتنقل / كام صف هيتولّد)،
والفصل بيحفظ نسخة كاملة قبل النقل فزرار التراجع بيرجّع الأصل زي ما كان.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QLabel,
    QLineEdit,
    QWidget,
)

from omni.analysis.split_merge import (
    JOIN_KINDS,
    SplitMergeError,
    apply_merge,
    apply_split,
    plan_merge,
    plan_split,
    restore_split,
)
from omni.branding.catalog import t
from omni.format.reasons import arabic_reason
from omni.ui.components.buttons import Button
from omni.ui.shell.dialog_bits import buttons_row, field_label, heading, prepare


def _label(text: str, parent: QWidget) -> QLabel:
    """سطر نص عادي، متسطّر لليمين زي باقي الواجهة."""
    line = QLabel(text, parent)
    line.setWordWrap(True)
    line.setAlignment(Qt.AlignmentFlag.AlignRight)
    return line


class SplitDialog(QDialog):
    """فصل صفوف بقيمة معيّنة في جدول جديد، مع معاينة وتراجع."""

    def __init__(
        self, connection: Any, source: str, columns: list[str], parent: QWidget | None = None
    ) -> None:
        """Build the dialog around the open table and its columns."""
        super().__init__(parent)
        self.setWindowTitle(t("shell.split.title"))
        self._connection = connection
        self._source = source
        self._plan: Any = None
        self._backup: str | None = None
        self.result_table: str | None = None

        layout = prepare(self)
        layout.addWidget(heading(t("shell.dialog.heading.split"), self))
        self.column = QComboBox(self)
        self.column.addItems(columns)
        self.column.currentTextChanged.connect(lambda _text: self.preview())
        layout.addWidget(field_label(t("shell.dialog.label.column"), self))
        layout.addWidget(self.column)
        self.value = QLineEdit(self)
        self.value.setPlaceholderText(t("shell.split.value"))
        self.value.textChanged.connect(lambda _text: self.preview())
        layout.addWidget(field_label(t("shell.dialog.label.value"), self))
        layout.addWidget(self.value)
        self.summary = _label(t("shell.split.pick"), self)
        layout.addWidget(self.summary)

        self.preview_button = Button(
            t("shell.split.preview"), kind="secondary", size="md", parent=self
        )
        self.preview_button.clicked.connect(self.preview)
        self.apply_button = Button(t("shell.split.apply"), kind="primary", size="md", parent=self)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.confirm)
        self.undo_button = Button(t("shell.split.undo"), kind="ghost", size="md", parent=self)
        self.undo_button.setEnabled(False)
        self.undo_button.clicked.connect(self.undo)
        layout.addStretch(1)
        layout.addLayout(
            buttons_row(self, self.apply_button, self.preview_button, self.undo_button)
        )

    def preview(self) -> Any:
        """احسب الخطة واعرض الأرقام — مفيش نقل في الخطوة دي."""
        value = self.value.text().strip()
        if not value:
            self.summary.setText(t("shell.split.pick"))
            self.apply_button.setEnabled(False)
            return None
        try:
            plan = plan_split(self._connection, self._source, self.column.currentText(), value)
        except SplitMergeError as error:
            self.summary.setText(t("shell.split.failed", reason=arabic_reason(error)))
            self.apply_button.setEnabled(False)
            self._plan = None
            return None
        self._plan = plan
        self.summary.setText(
            t(
                "shell.split.preview_line",
                moving=f"{plan.moving:,}",
                after=f"{plan.rows_after:,}",
                target=plan.target,
            )
        )
        self.apply_button.setEnabled(True)
        return plan

    def confirm(self) -> str | None:
        """نفّذ الفصل بعد الموافقة، وخلّي التراجع متاح."""
        if self._plan is None:
            return None
        try:
            self._backup = apply_split(self._connection, self._plan)
        except SplitMergeError as error:
            self.summary.setText(t("shell.split.failed", reason=arabic_reason(error)))
            return None
        self.result_table = self._plan.target
        self.summary.setText(t("shell.split.done", target=self.result_table))
        self.apply_button.setEnabled(False)
        self.undo_button.setEnabled(True)
        return self.result_table

    def undo(self) -> int:
        """تراجع: الأصل يرجع زي ما كان، وجدول الفصل بيتشال."""
        if self._plan is None or self._backup is None:
            return 0
        rows = restore_split(self._connection, self._source, self._plan.target, self._backup)
        self.summary.setText(t("shell.split.undone", rows=f"{rows:,}"))
        self.undo_button.setEnabled(False)
        self.result_table = None
        return rows


class MergeDialog(QDialog):
    """دمج الجدول المفتوح مع جدول تاني على مفتاح مشترك."""

    def __init__(
        self,
        connection: Any,
        left: str,
        tables: list[str],
        left_columns: list[str],
        parent: QWidget | None = None,
        *,
        labels: dict[str, str] | None = None,
    ) -> None:
        """Build the dialog around the open table and the tables next to it.

        ``labels`` هي أسماء الملفات اللي المستخدم عارفها لكل جدول: القايمة كانت
        بتعرض الأسماء الداخلية (`src_2`، `__omni_work__…`) وهو مالوش دعوة بيها.
        """
        super().__init__(parent)
        self.setWindowTitle(t("shell.merge.title"))
        self._connection = connection
        self._left = left
        self._plan: Any = None
        self.result_table: str | None = None

        layout = prepare(self)
        layout.addWidget(heading(t("shell.dialog.heading.merge"), self))
        self.table = QComboBox(self)
        shown = labels or {}
        for name in tables:
            self.table.addItem(shown.get(name, name), name)
        self.table.currentTextChanged.connect(lambda _text: self._refill_keys())
        layout.addWidget(field_label(t("shell.dialog.label.table"), self))
        layout.addWidget(self.table)
        self.key = QComboBox(self)
        self.key.addItems(left_columns)
        self.key.currentTextChanged.connect(lambda _text: self.preview())
        layout.addWidget(field_label(t("shell.dialog.label.key"), self))
        layout.addWidget(self.key)
        self.how = QComboBox(self)
        for kind in JOIN_KINDS:
            self.how.addItem(t(f"shell.merge.kind.{kind}"), kind)
        self.how.currentIndexChanged.connect(lambda _index: self.preview())
        layout.addWidget(field_label(t("shell.dialog.label.kind"), self))
        layout.addWidget(self.how)
        self.summary = _label(t("shell.merge.pick"), self)
        layout.addWidget(self.summary)

        self.preview_button = Button(
            t("shell.merge.preview"), kind="secondary", size="md", parent=self
        )
        self.preview_button.clicked.connect(self.preview)
        self.apply_button = Button(t("shell.merge.apply"), kind="primary", size="md", parent=self)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.confirm)
        layout.addStretch(1)
        layout.addLayout(buttons_row(self, self.apply_button, self.preview_button))

    def _right_table(self) -> str:
        """اسم الجدول اليمين الداخلي، واللي على الشاشة هو اسم الملف."""
        return str(self.table.currentData() or self.table.currentText())

    def _right_columns(self) -> list[str]:
        """أعمدة الجدول اليمين."""
        right = self._right_table()
        described = self._connection.execute(f'DESCRIBE "{right}"').fetchall()
        return [str(row[0]) for row in described]

    def _refill_keys(self) -> None:
        """المفاتيح المشتركة بين الجدولين بس."""
        left = {self.key.itemText(index) for index in range(self.key.count())}
        shared = [name for name in self._right_columns() if name in left]
        self.key.blockSignals(True)
        self.key.clear()
        self.key.addItems(shared)
        self.key.blockSignals(False)
        self.preview()

    def preview(self) -> Any:
        """احسب خطة الدمج واعرض الأرقام — مفيش جدول بيتعمل هنا."""
        right = self._right_table()
        key = self.key.currentText()
        if not right or not key:
            self.summary.setText(t("shell.merge.pick"))
            self.apply_button.setEnabled(False)
            return None
        how = str(self.how.currentData())
        try:
            plan = plan_merge(self._connection, self._left, right, key, how=how)
        except SplitMergeError as error:
            self.summary.setText(t("shell.merge.failed", reason=arabic_reason(error)))
            self.apply_button.setEnabled(False)
            self._plan = None
            return None
        self._plan = plan
        self.summary.setText(
            t(
                "shell.merge.preview_line",
                rows=f"{plan.rows:,}",
                left_only=f"{plan.left_only:,}",
                right_only=f"{plan.right_only:,}",
            )
        )
        self.apply_button.setEnabled(True)
        return plan

    def confirm(self) -> str | None:
        """نفّذ الدمج في جدول جديد."""
        if self._plan is None:
            return None
        try:
            self.result_table = apply_merge(self._connection, self._plan)
        except SplitMergeError as error:
            self.summary.setText(t("shell.merge.failed", reason=arabic_reason(error)))
            return None
        self.summary.setText(t("shell.merge.done", target=self.result_table))
        self.apply_button.setEnabled(False)
        return self.result_table
