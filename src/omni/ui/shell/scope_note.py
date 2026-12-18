"""سطر النطاق: هل الشاشة دي بتقرا الملف المفتوح، ولا بتشتغل من حاجة تانية.

قاعدة محمد: «كل حاجة في التبويب إما بتشتغل فعلًا أو بتقول إنها مش متاحة».
الشاشات اللي بتشتغل من ملف تاني (كشف بنك، سجل أصول، إعدادات) كانت بتبان
وكأنها على الملف المفتوح. السطر ده بيقول الحقيقة في كل تاب: إما «على الملف
المفتوح: كذا»، أو «مش على الملف المفتوح — محتاجة كذا».
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from omni.branding.catalog import t

#: حالة الشاشة: بتقرا الملف المفتوح، أو بتشتغل من مصدر تاني.
ON_FILE = "on_file"
OFF_FILE = "off_file"


class ScopeNote(QLabel):
    """سطر واحد فوق الشاشة بيقول نطاقها."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the line in its neutral state."""
        super().__init__(parent)
        self.setObjectName("ScopeNote")
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._state = ""
        self._needs = ""
        self.setVisible(False)

    def on_file(self, name: str) -> str:
        """الشاشة بتقرا الجدول المفتوح ده."""
        self._state = ON_FILE
        self._needs = ""
        self.setText(t("shell.scope.on_file", name=name))
        self.setVisible(True)
        return self.text()

    def off_file(self, needs: str) -> str:
        """الشاشة مش على الملف المفتوح، ومحتاجة الحاجة دي."""
        self._state = OFF_FILE
        self._needs = needs
        self.setText(t("shell.scope.off_file", needs=needs))
        self.setVisible(True)
        return self.text()

    def state(self) -> str:
        """``on_file`` أو ``off_file``، أو فاضي قبل ما الشِل يقول حاجة."""
        return self._state

    def needs(self) -> str:
        """اللي الشاشة محتاجاه، لما تكون مش على الملف المفتوح."""
        return self._needs


def attach_scope_note(screen: Any) -> ScopeNote:
    """حط سطر النطاق فوق الشاشة، وارجعه — سطر واحد لكل شاشة."""
    existing = getattr(screen, "scope_note", None)
    if isinstance(existing, ScopeNote):
        return existing
    note = ScopeNote(screen)
    layout = screen.layout()
    if isinstance(layout, QVBoxLayout):
        layout.insertWidget(0, note)
    screen.scope_note = note
    return note
