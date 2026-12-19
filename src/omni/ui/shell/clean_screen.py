"""شاشة «تنظيف»: الأدوات اللي بتغيّر شكل الجدول في مكان واحد.

شريط المراحل بيوصل هنا على خطوة «تنظيف». الشاشة ما بتعملش الشغل بنفسها: كل
زرار بيفتح الأداة اللي بتعمله، والأداة هي اللي بتعرض الخطة وتاخد الموافقة
وتوفّر التراجع. الزرار اللي أداته لسه مش جاهزة بيقول كده بدل ما يفتح فراغ.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QWidget

from omni.branding.catalog import t
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.shell.dialog_bits import buttons_row, heading, prepare


class CleanDialog(QDialog):
    """ثلاث أدوات: شيل التكرار، فصل جزء من الجدول، ودمج جدولين."""

    #: اسم الأداة اللي المستخدم طلبها.
    action = Signal(str)

    def __init__(self, parent: Any = None, theme_name: str = "light") -> None:
        """Build the dialog with one card and three buttons."""
        super().__init__(parent)
        self.setObjectName("cleanScreen")
        self.setWindowTitle(t("shell.clean.title"))
        self._tokens: dict[str, int] = {"sm": 8, "md": 16}
        self._card = Card(t("shell.clean.title"), theme_name, self, stretch=False)
        note = QLabel(t("shell.clean.note"), self._card)
        note.setObjectName("CardSub")
        note.setWordWrap(True)
        note.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._card.body.addWidget(note, 0)

        self._buttons: dict[str, Button] = {}
        row = QWidget(self._card)
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(self._tokens["sm"])
        for key, label, tip in (
            ("dedup", t("shell.clean.dedup"), t("shell.clean.dedup_tip")),
            ("split", t("shell.clean.split"), t("shell.clean.split_tip")),
            ("merge", t("shell.clean.merge"), t("shell.clean.merge_tip")),
            # تنضيف البيانات نفسها (مسافات، أرقام كنص، صفوف وأعمدة فاضية):
            # ده اللي «نظّف» كان بيوعد بيه من غير ما يعمله.
            ("tidy", t("shell.clean.tidy"), t("shell.clean.tidy_tip")),
        ):
            button = Button(label, "secondary", parent=row)
            button.setToolTip(tip)
            button.clicked.connect(lambda _checked=False, name=key: self.action.emit(name))
            row_layout.addWidget(button)
            self._buttons[key] = button
        row_layout.addStretch(1)
        self._card.body.addWidget(row, 0)

        self._status = QLabel(t("shell.clean.waiting"), self._card)
        self._status.setObjectName("CardSub")
        self._card.body.addWidget(self._status, 0)

        layout = prepare(self)
        layout.addWidget(heading(t("shell.dialog.heading.clean"), self))
        layout.addWidget(self._card, 1)
        self.setMinimumHeight(210)
        layout.addLayout(buttons_row(self))

    def buttons(self) -> dict[str, Button]:
        """The three buttons, by action name."""
        return dict(self._buttons)

    def set_available(self, key: str, available: bool, *, why: str = "") -> None:
        """زرار مش وراه حاجة بيقول كده، ما بيسيبش وعد في الواجهة."""
        button = self._buttons.get(key)
        if button is None:
            return
        button.setEnabled(available)
        if why:
            button.setToolTip(why)

    def set_status(self, text: str) -> str:
        """سطر واحد تحت الأزرار: آخر نتيجة أو اللي ناقص."""
        self._status.setText(text)
        return text

    def status(self) -> str:
        """The line under the buttons, as it reads on screen."""
        return self._status.text()
