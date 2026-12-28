"""A place for everything the app has to tell the user, in one list."""

from __future__ import annotations

import time
from dataclasses import dataclass, replace

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.ui.components.base import check_tone
from omni.ui.tokens import load_tokens


@dataclass(frozen=True)
class Notice:
    """One message, with the tone it is shown in and whether it was read."""

    notice_id: int
    text: str
    tone: str
    created_at: float
    read: bool = False

    def as_read(self) -> Notice:
        """The same notice, marked as read."""
        return replace(self, read=True)


class NotificationCenter(QWidget):
    """A list of notices and the count of the ones nobody has read."""

    unread_changed = Signal(int)

    def __init__(self, theme_name: str = "light", parent: QWidget | None = None) -> None:
        """Build an empty list with a header that shows the unread count."""
        super().__init__(parent)
        self.setObjectName("notificationCenter")
        self.theme_name = theme_name
        self._tokens = load_tokens(theme_name)
        self._notices: list[Notice] = []
        self._next_id = 1
        self.heading = QLabel(t("shell.common.notifications"), self)
        self.heading.setObjectName("cardTitle")
        self.counter = QLabel(t("shell.common.nothing_new"), self)
        self.counter.setObjectName("muted")
        self.list = QListWidget(self)
        # DF-296: سطر الإشعار كان بيتقص في العمود الشمال (عرض القايمة ١٠٠ والنص
        # بيطلب ٢٤٩). الطول الكامل بيتلفّ على أكتر من سطر بدل ما يتقص آخره،
        # والتمرير الأفقي بيفضل شغّال لو حد حب يقرا السطر كله في سطر واحد.
        self.list.setWordWrap(True)
        self.list.setTextElideMode(Qt.TextElideMode.ElideNone)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.mark_read = QPushButton(t("shell.notifications.mark_all"), self)
        self.mark_read.setObjectName("markAllRead")
        self.mark_read.clicked.connect(self.mark_all_read)
        self.empty_label = QLabel(t("shell.notifications.empty"), self)
        self.empty_label.setObjectName("emptyHint")
        self.empty_label.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            self._tokens.space["sm"],
            self._tokens.space["sm"],
            self._tokens.space["sm"],
            self._tokens.space["sm"],
        )
        layout.setSpacing(self._tokens.space["xs"])
        layout.addWidget(self.heading)
        layout.addWidget(self.counter)
        layout.addWidget(self.empty_label)
        layout.addWidget(self.list, 1)
        layout.addWidget(self.mark_read)
        self._refresh_counter()

    def hide_heading(self) -> None:
        """Drop the inner title when the dock around this panel already shows it."""
        self.heading.setVisible(False)

    @property
    def notices(self) -> list[Notice]:
        """Every notice, newest last."""
        return list(self._notices)

    @property
    def unread_count(self) -> int:
        """How many notices nobody has read."""
        return sum(1 for notice in self._notices if not notice.read)

    def push(self, text: str, tone: str = "info") -> Notice:
        """Add one notice and tell the header."""
        notice = Notice(
            notice_id=self._next_id,
            text=text,
            tone=check_tone(tone),
            created_at=time.time(),
        )
        self._next_id += 1
        self._notices.append(notice)
        item = QListWidgetItem(text)
        item.setData(Qt.ItemDataRole.UserRole, notice.notice_id)
        self.list.addItem(item)
        self._fit_rows()
        self._refresh_counter()
        return notice

    def mark_all_read(self) -> int:
        """Mark everything read and hand back how many that was."""
        changed = self.unread_count
        self._notices = [notice.as_read() for notice in self._notices]
        self._refresh_counter()
        return changed

    def clear(self) -> None:
        """Drop every notice, for a fresh session."""
        self._notices.clear()
        self.list.clear()
        self._refresh_counter()

    def _fit_rows(self) -> int:
        """Give every notice the height its words need at the panel's width.

        A notice line is one sentence, and the left column is narrower than that
        sentence: without a height for the wrapped text the row kept one line's
        height and the end of the sentence was simply cut off, with nothing to
        scroll to (DF-296). The width is the list's own, so the same code holds
        when the window is resized or the column is dragged wider.
        """
        width = max(80, self.list.viewport().width() - 8)
        metrics = self.list.fontMetrics()
        fitted = 0
        for index in range(self.list.count()):
            item = self.list.item(index)
            if item is None:
                continue
            box = metrics.boundingRect(
                QRect(0, 0, width, 10000), int(Qt.TextFlag.TextWordWrap), item.text()
            )
            height = max(metrics.height(), box.height()) + 6
            item.setSizeHint(QSize(width, height))
            fitted += 1
        self.list.doItemsLayout()
        return fitted

    def resizeEvent(self, event: object) -> None:
        """Refit the notice rows when the column changes width."""
        super().resizeEvent(event)  # type: ignore[arg-type]
        self._fit_rows()

    def _refresh_counter(self) -> None:
        """Repaint the header and announce the new unread count."""
        unread = self.unread_count
        if unread:
            # «3 غير مقروء» كلمة مكسورة: العدّاد لازم يقول اسمه بصيغته.
            text = count_of(unread, "shell.notifications.unread", latin=True)
        else:
            text = t("shell.common.nothing_new")
        self.counter.setText(text)
        has_notices = bool(self._notices)
        self.empty_label.setVisible(not has_notices)
        self.counter.setVisible(has_notices)
        self.list.setVisible(has_notices)
        self.mark_read.setVisible(has_notices)
        self.unread_changed.emit(unread)
