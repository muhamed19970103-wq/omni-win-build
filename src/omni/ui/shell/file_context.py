"""شريط «الملف الحالي»: اسم الملف وأعداده، ظاهر فوق كل تاب.

قاعدة محمد: «الملف اللي يتم استيراده هو محور البرنامج كله». الشريط ده بيخلّي
القاعدة مقيسة: أي تاب المستخدم واقف فيه، بيعرف على أي ملف شغال، وكام صف
وكام عمود. الرقم بيتحدّث من نتيجة الاستيراد نفسها، مش من تقدير.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QWidget

from omni.branding.catalog import t
from omni.ui.components.base import TokenFrame


class FileContextBar(TokenFrame):
    """سطر واحد: اسم الملف · الصفوف · الأعمدة، أو سطر «مفيش ملف»."""

    def __init__(self, theme_name: str = "light", parent: QWidget | None = None) -> None:
        """Build the strip with the empty state."""
        super().__init__(theme_name, parent)
        self.setObjectName("FileContextBar")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(10)
        self.name = QLabel(t("shell.file_context.none"), self)
        self.name.setObjectName("FileContextName")
        self.facts = QLabel("", self)
        self.facts.setObjectName("FileContextFacts")
        self.facts.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.name, 0)
        layout.addWidget(self.facts, 1)
        self._loaded = False

    def show_file(self, *, source: str, rows: int, columns: int, sheets: int = 1) -> None:
        """Name the file the whole app is working on, and its numbers."""
        self.name.setText(t("shell.file_context.name", name=source))
        parts = [
            t("shell.file_context.rows", count=f"{rows:,}"),
            t("shell.file_context.columns", count=f"{columns:,}"),
        ]
        if sheets > 1:
            parts.append(t("shell.file_context.sheets", count=f"{sheets:,}"))
        self.facts.setText(" • ".join(parts))
        self._loaded = True
        self.setVisible(True)

    def clear(self) -> None:
        """Back to the empty state, for a window with nothing open."""
        self.name.setText(t("shell.file_context.none"))
        self.facts.setText("")
        self._loaded = False

    def loaded(self) -> bool:
        """Whether a file is open — the tests and the shell ask this."""
        return self._loaded

    def text(self) -> str:
        """One line, as the reader sees it."""
        return f"{self.name.text()} {self.facts.text()}".strip()


def current_file_text(window: Any) -> str:
    """What the strip should say for a window's open table, or ''."""
    bar = getattr(window, "file_context", None)
    return bar.text() if bar is not None else ""
