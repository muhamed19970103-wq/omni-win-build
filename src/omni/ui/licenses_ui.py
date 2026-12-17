"""شاشة «التراخيص» — نص تراخيص الحزم اللي البرنامج بيشحنها (DF-101 + DF-102).

Qt/PySide6 وpython-bidi تحت LGPL، والـLGPL بتطلب تلاتة: الإشعار، ونص الترخيص
كامل، وإن المستخدم يقدر يستبدل المكتبة. النص كله في `THIRD-PARTY-NOTICES.txt`
اللي بيتحزّم جنب ملف التشغيل، والشاشة دي بتقراه وبتعرضه زي ما هو، وبتقول لمحمد
بالعربي إزاي يستبدل Qt لو حب.
"""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

NOTICES_NAME = "THIRD-PARTY-NOTICES.txt"

#: جملة الاستبدال: نفس اللي في أول ملف الإشعارات، عشان الشاشة والورق مايختلفوش.
REPLACE_HINT = (
    "مكتبات Qt موجودة في مجلد اسمه PySide6 جنب ملف التشغيل. لو حبيت تستبدلها "
    "بنسخة Qt من عندك، استبدل الملفات هناك وافتح البرنامج تاني — مفيش إعادة بناء "
    "ومفيش مفتاح."
)


def notices_path() -> Path | None:
    """مكان ملف الإشعارات: جنب ملف التشغيل، أو في الشجرة وقت التطوير."""
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).parent / NOTICES_NAME)
        bundle = getattr(sys, "_MEIPASS", None)
        if bundle:
            candidates.append(Path(bundle) / NOTICES_NAME)
    candidates.append(Path(__file__).resolve().parents[3] / "docs" / "legal" / NOTICES_NAME)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def notices_text() -> str:
    """نص الإشعارات، أو رسالة تقول إن الملف مش موجود ومكانه فين."""
    path = notices_path()
    if path is None:
        return (
            "ملف الإشعارات (THIRD-PARTY-NOTICES.txt) مش موجود جنب البرنامج. "
            "لازم يكون في نفس مجلد ملف التشغيل."
        )
    return path.read_text(encoding="utf-8", errors="replace")


class LicencesDialog(QDialog):
    """نص التراخيص كامل، قابل للتحديد والنسخ، ومعه سطر الاستبدال."""

    def __init__(self, parent: QWidget | None = None, *, text: str | None = None) -> None:
        """اعرض النص (أو نص بديل للاختبار) مع سطر الاستبدال وزرار إغلاق."""
        super().__init__(parent)
        self.setWindowTitle("التراخيص")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setMinimumSize(760, 520)
        layout = QVBoxLayout(self)
        hint = QLabel(REPLACE_HINT, self)
        hint.setWordWrap(True)
        hint.setObjectName("licencesHint")
        layout.addWidget(hint)
        body = QPlainTextEdit(text if text is not None else notices_text(), self)
        body.setReadOnly(True)
        body.setObjectName("licencesBody")
        layout.addWidget(body)
        close = QPushButton("إغلاق", self)
        close.setObjectName("licencesClose")
        close.clicked.connect(self.accept)
        layout.addWidget(close)
        self.body = body
        self.hint = hint
