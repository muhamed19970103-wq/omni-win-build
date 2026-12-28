"""Every long job in one list, with the percentage and a cancel button."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtCore import QItemSelectionModel
from PySide6.QtWidgets import (
    QLabel,
    QProgressBar,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.ui.components.buttons import Button
from omni.ui.jobs import TaskRunner
from omni.ui.tokens import load_tokens

RUNNING = t("shell.jobs.running")
DONE = t("shell.common.done")
FAILED = t("shell.jobs.failed")
CANCELLED = t("shell.jobs.cancelled")
QUEUED = t("shell.jobs.queued")


@dataclass
class JobRow:
    """One tracked job and the state the centre last saw it in."""

    job_id: str
    name: str
    state: str = QUEUED
    percent: int = 0
    detail: str = ""


class _NoFocusBox(QStyledItemDelegate):
    """A row paints its selection, never a box around its words.

    Qt draws a focus rectangle around the current item's text whenever the tree
    holds the keyboard focus, and a row of text inside a tight box reads as a
    button — «ده زرار؟» was the question it earned (DF-300). The row still shows
    the selection colour, and the keyboard focus is drawn on the tree itself, so
    nothing is lost: a row that cannot be clicked never looks clickable.
    """

    def paint(self, painter: object, option: QStyleOptionViewItem, index: object) -> None:
        """Paint the row without the focus rectangle."""
        cleaned = QStyleOptionViewItem(option)
        self.initStyleOption(cleaned, index)  # type: ignore[arg-type]
        cleaned.state &= ~QStyle.StateFlag.State_HasFocus
        super().paint(painter, cleaned, index)  # type: ignore[arg-type]


class JobCenter(QWidget):
    """A tree of jobs; each row follows one ``TaskRunner``."""

    job_finished = Signal(str)

    def __init__(self, theme_name: str = "light", parent: QWidget | None = None) -> None:
        """Build an empty list and its heading."""
        super().__init__(parent)
        self.setObjectName("jobCenter")
        self.theme_name = theme_name
        self._tokens = load_tokens(theme_name)
        self._rows: list[JobRow] = []
        self._items: dict[str, QTreeWidgetItem] = {}
        self._runners: dict[str, TaskRunner] = {}
        self.heading = QLabel(t("shell.common.jobs_center"), self)
        self.heading.setObjectName("cardTitle")
        self.tree = QTreeWidget(self)
        self.tree.setObjectName("jobsTree")
        # DF-300: الصف المختار بيتلوّن، ومفيش مستطيل حوالين نصه — التركيز
        # للكيبورد بيبان على الشجرة نفسها (حد رفيع في الستايل).
        self.tree.setItemDelegate(_NoFocusBox(self.tree))
        self.tree.setHeaderLabels(
            [
                t("shell.jobs.column_task"),
                t("shell.jobs.column_state"),
                t("shell.jobs.column_progress"),
            ]
        )
        # DF-282: المركز الفاضي بيقول إنه فاضي. سطر واحد بدل مساحة بيضاء.
        self.empty = QLabel(t("shell.jobs.empty"), self)
        self.empty.setObjectName("jobsEmpty")
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.bar = QProgressBar(self)
        self.bar.setRange(0, 100)
        self.cancel_button = Button(
            t("shell.jobs.cancel_task"), kind="danger", size="sm", parent=self
        )
        self.cancel_button.clicked.connect(self.cancel_current)
        # DF-281: الزرار بيتعطّل وهو فاضي. «إلغاء المهمة» من غير مهمة مختارة
        # زرار ساكت بلبس تاني: بيتداس ومفيش حاجة بتحصل.
        self.cancel_button.setEnabled(False)
        self.tree.itemSelectionChanged.connect(self._sync_cancel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            self._tokens.space["sm"],
            self._tokens.space["sm"],
            self._tokens.space["sm"],
            self._tokens.space["sm"],
        )
        layout.setSpacing(self._tokens.space["xs"])
        layout.addWidget(self.heading)
        layout.addWidget(self.tree, 1)
        layout.addWidget(self.empty)
        layout.addWidget(self.bar)
        layout.addWidget(self.cancel_button)

    @property
    def rows(self) -> list[JobRow]:
        """Every tracked job, in the order it was added."""
        return list(self._rows)

    def track(self, name: str, runner: TaskRunner) -> JobRow:
        """Follow one runner: its progress, its end and its failure."""
        job_id = f"job-{len(self._rows) + 1}"
        row = JobRow(job_id=job_id, name=name)
        self._rows.append(row)
        self._runners[job_id] = runner
        item = QTreeWidgetItem([name, QUEUED, "0%"])
        item.setData(0, Qt.ItemDataRole.UserRole, job_id)
        self.tree.addTopLevelItem(item)
        self._items[job_id] = item
        runner.started.connect(lambda job_id=job_id: self._set_state(job_id, RUNNING))
        runner.progress.connect(lambda value, job_id=job_id: self._set_percent(job_id, value))
        runner.finished.connect(lambda _value, job_id=job_id: self._finish(job_id, DONE, "100%"))
        runner.failed.connect(lambda error, job_id=job_id: self._finish(job_id, FAILED, error))
        runner.cancelled.connect(lambda job_id=job_id: self._finish(job_id, CANCELLED, ""))
        self.empty.setVisible(False)
        self._sync_cancel()
        return row

    def row(self, job_id: str) -> JobRow | None:
        """One tracked job by its id."""
        for row in self._rows:
            if row.job_id == job_id:
                return row
        return None

    def _sync_cancel(self) -> None:
        """الزرار مفعّل بس لما فيه صف مختار وشغله لسه مخلصش."""
        item = self.tree.currentItem()
        enabled = False
        if item is not None:
            job_id = str(item.data(0, Qt.ItemDataRole.UserRole))
            row = self.row(job_id)
            enabled = row is not None and row.state in (QUEUED, RUNNING) and job_id in self._runners
        self.cancel_button.setEnabled(enabled)

    def cancel_current(self) -> bool:
        """Cancel the job selected in the tree, if there is one."""
        item = self.tree.currentItem()
        if item is None:
            return False
        job_id = str(item.data(0, Qt.ItemDataRole.UserRole))
        runner = self._runners.get(job_id)
        if runner is None:
            return False
        runner.cancel()
        return True

    def _set_state(self, job_id: str, state: str) -> None:
        """Record and paint a new state for one job."""
        row = self.row(job_id)
        if row is None:
            return
        row.state = state
        self._items[job_id].setText(1, state)
        self._sync_cancel()

    def _set_percent(self, job_id: str, value: int) -> None:
        """Record and paint a new percentage."""
        row = self.row(job_id)
        if row is None:
            return
        row.percent = value
        row.state = RUNNING
        self._items[job_id].setText(1, RUNNING)
        self._items[job_id].setText(2, f"{value}%")
        if self.tree.currentItem() is self._items[job_id]:
            self.bar.setValue(value)

    def _finish(self, job_id: str, state: str, detail: str) -> None:
        """Close one job and announce it."""
        row = self.row(job_id)
        if row is None:
            return
        row.state = state
        row.detail = detail
        self._items[job_id].setText(1, state)
        self._items[job_id].setText(2, detail)
        self._sync_cancel()
        self.job_finished.emit(job_id)
