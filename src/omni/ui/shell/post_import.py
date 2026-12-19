"""لوحة «بعد الاستيراد»: الملف ده إيه، وفيه إيه، وبعد كده نعمل إيه.

قبلها كان المستخدم بيستورد ملف ويقعد قدام جدول صامت: مفيش اسم ملف، مفيش عدد
مشاكل، ومفيش طريق لأي أداة. اللوحة دي بتقول الأرقام من نتيجة الاستيراد نفسها،
وبتفتح الأدوات اللي موجودة فعلًا — والزرار اللي مش وراه حاجة بيقول إنه مش
متاح، ما بيفتحش فراغ.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from omni.branding.catalog import t
from omni.ui.components.base import TokenFrame
from omni.ui.components.buttons import Button

#: الأزرار الخمسة، بترتيبها، ومفتاح الأمر اللي كل واحد بيبعته.
#: الأزرار الخمسة بمفاتيح الكتالوج، مش بنصّ عربي مكتوب في الملف. الكلمات نفسها
#: ما بتتغيّرش — دي أسماء محمد الحرفية — لكن مصدرها الكتالوج زي أي نص تاني.
ACTIONS: tuple[tuple[str, str], ...] = (
    ("clean", "shell.post_import.clean"),
    ("dedup", "shell.post_import.dedup"),
    ("compare", "shell.post_import.compare"),
    ("check", "shell.post_import.check"),
    ("report", "shell.post_import.report"),
)


class PostImportPanel(TokenFrame):
    """سطر واحد فوق الجدول: الملف، أعداده، وعدّاد المشاكل، والأدوات."""

    action = Signal(str)

    def __init__(self, theme_name: str = "light", parent: QWidget | None = None) -> None:
        """Build the strip hidden; the first import shows it."""
        super().__init__(theme_name, parent)
        self.setObjectName("PostImportPanel")
        self._buttons: dict[str, Button] = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 6, 12, 6)
        outer.setSpacing(4)
        # سطر الأرقام فوق، وسطر الأدوات تحته: الكارت بيبقى ضيّق في تخطيط
        # النافذة، والأزرار الخمسة في سطر واحد كانت بتخرج برّه الكارت.
        top = QHBoxLayout()
        top.setSpacing(8)
        self.headline = QLabel("", self)
        self.headline.setObjectName("PostImportHeadline")
        self.headline.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.facts = QLabel("", self)
        self.facts.setObjectName("PostImportFacts")
        self.facts.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        top.addWidget(self.headline, 1)
        top.addWidget(self.facts, 0)
        outer.addLayout(top)
        # سطر الملاحظات: اللي المستخدم لازم يعرفه وما كانش بيشوفه — شيتات مخفية،
        # وورقة فيها أكتر من جدول وهو شايف واحد بس. السكوت هنا معناه حسبة ناقصة
        # وهو مش عارف.
        self.notes = QLabel("", self)
        self.notes.setObjectName("PostImportNotes")
        self.notes.setWordWrap(True)
        self.notes.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.notes.setVisible(False)
        outer.addWidget(self.notes)
        tools = QHBoxLayout()
        tools.setSpacing(6)
        for key, label_key in ACTIONS:
            button = Button(t(label_key), kind="ghost", size="sm", parent=self)
            button.clicked.connect(lambda _checked=False, name=key: self.action.emit(name))
            tools.addWidget(button, 0)
            self._buttons[key] = button
        tools.addStretch(1)
        outer.addLayout(tools)
        self.setVisible(False)

    def show_import(
        self,
        *,
        source: str,
        sheets: int,
        rows: int,
        columns: int,
        issues: int,
        notes: str = "",
    ) -> None:
        """Fill the strip from one import's own numbers and show it."""
        self.headline.setText(t("shell.post_import.headline", name=source))
        parts = [
            t("shell.post_import.sheets", count=f"{sheets:,}"),
            t("shell.post_import.rows", count=f"{rows:,}"),
            t("shell.post_import.columns", count=f"{columns:,}"),
        ]
        if issues:
            parts.append(t("shell.post_import.issues", count=f"{issues:,}"))
        else:
            parts.append(t("shell.post_import.no_issues"))
        self.facts.setText(" • ".join(parts))
        self.notes.setText(notes)
        self.notes.setVisible(bool(notes))
        self.setVisible(True)

    def set_available(self, key: str, available: bool, *, why: str = "") -> None:
        """زرار مش وراه حاجة بيقول كده، ما بيسيبش وعد في الواجهة."""
        button = self._buttons.get(key)
        if button is None:
            return
        button.setEnabled(available)
        if not available and why:
            button.setToolTip(why)

    def buttons(self) -> dict[str, Any]:
        """The buttons, by action key — for the tests and the wiring."""
        return dict(self._buttons)
