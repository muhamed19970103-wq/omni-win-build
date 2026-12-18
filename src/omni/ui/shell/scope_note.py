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

#: حالة الشاشة: بتقرا الملف المفتوح، أو بتشتغل من مصدر تاني، أو مفيش جدول.
ON_FILE = "on_file"
OFF_FILE = "off_file"
NO_TABLE = "no_table"
PARTIAL = "partial"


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

    def partial(self, text: str) -> str:
        """الشاشة بتقرا جزء من الملف المفتوح، والباقي محتاج حاجة تانية."""
        self._state = PARTIAL
        self._needs = ""
        self.setText(text)
        self.setVisible(True)
        return self.text()

    def no_table(self) -> str:
        """مفيش جدول مفتوح — والسطر ما بيدّعيش إن فيه ملف."""
        self._state = NO_TABLE
        self._needs = ""
        self.setText(t("shell.scope.no_table"))
        self.setVisible(True)
        return self.text()

    def state(self) -> str:
        """``on_file`` أو ``off_file``، أو فاضي قبل ما الشِل يقول حاجة."""
        return self._state

    def needs(self) -> str:
        """اللي الشاشة محتاجاه، لما تكون مش على الملف المفتوح."""
        return self._needs


def refresh_scope_note(
    screen: Any, *, source: str = "", needs: str = "", partial: str = ""
) -> ScopeNote:
    """اضبط سطر النطاق من **حالة الشاشة نفسها**، مش من اسم بيتبعت لها.

    لو الشاشة بتشتغل من مصدر تاني (`needs`) بتقول كده دايمًا. ولو المفروض إنها
    على الملف المفتوح، السطر بيتأكد الأول إن الشاشة فعلًا خدت مصدرها
    (`has_source`)، وإلا بيقول «مفيش جدول مفتوح» — عشان ما يحصلش التناقض اللي
    كان: سطر بيقول «على الملف» وكارت تحته بيقول «لا جدول مفتوح».
    """
    note = attach_scope_note(screen)
    if partial:
        note.partial(partial)
        return note
    if needs:
        note.off_file(needs)
        return note
    has_source = getattr(screen, "has_source", None)
    ready = bool(has_source()) if callable(has_source) else bool(source)
    if ready and source:
        note.on_file(source)
    else:
        note.no_table()
    return note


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
