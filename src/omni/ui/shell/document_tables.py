"""تاب «جداول المستند»: كل جدول في مستند وورد/بوربوينت كجدول حقيقي.

الشاشة الافتراضية بتعرض المستند كصفوف (فقرة، جدول، صف جدول) — ده مفيد للبحث
والتصدير، لكن الجدول نفسه بيبان كنص فيه `|`. التاب ده بيرسم كل جدول بأعمدته:
قايمة بالجداول، وتحتها جدول بأعمدة الجدول الأصلي وخلاياه.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QComboBox, QLabel, QTableView, QVBoxLayout, QWidget

from omni.branding.catalog import t


class DocumentTables(QWidget):
    """جداول المستند كجداول حقيقية، واحد في كل مرة."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the chooser and the table view, both empty."""
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        # ليبل + سهم: خانة نص عادية مش بتبان قايمة، وده نفس اللي اتصلح في
        # قايمة الشيتات.
        self.chooser_label = QLabel(t("shell.document_tables.choose"), self)
        layout.addWidget(self.chooser_label)
        self.chooser = QComboBox(self)
        self.chooser.setObjectName("documentTableChooser")
        self.chooser.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.chooser.setStyleSheet(
            "QComboBox#documentTableChooser {"
            " border: 1px solid palette(mid); border-radius: 6px;"
            " padding: 2px 8px 2px 22px; background: palette(base); }"
            "QComboBox#documentTableChooser::drop-down {"
            " subcontrol-origin: padding; subcontrol-position: left center;"
            " width: 20px; border: none; }"
            "QComboBox#documentTableChooser::down-arrow {"
            " image: none; width: 0px; height: 0px;"
            " border-left: 5px solid transparent; border-right: 5px solid transparent;"
            " border-top: 6px solid palette(text); margin-left: 6px; }"
        )
        self.chooser.currentIndexChanged.connect(self._show_current)
        layout.addWidget(self.chooser)
        self.empty = QLabel(t("shell.document_tables.none"), self)
        self.empty.setWordWrap(True)
        layout.addWidget(self.empty)
        self.view = QTableView(self)
        self.view.setObjectName("documentTableView")
        self.view.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.view.setAlternatingRowColors(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.view, 1)
        self._tables: list[tuple[str, list[list[str]]]] = []
        self.show_tables([])

    def show_tables(self, tables: list[tuple[str, list[list[str]]]]) -> int:
        """اعرض الجداول؛ بيرجّع عددها عشان الشِل يقرر يعرض التاب ولا لأ."""
        self._tables = tables
        self.chooser.blockSignals(True)
        self.chooser.clear()
        for title, _rows in tables:
            self.chooser.addItem(title)
        self.chooser.blockSignals(False)
        has_tables = bool(tables)
        self.chooser.setVisible(has_tables)
        self.chooser_label.setVisible(has_tables)
        self.view.setVisible(has_tables)
        self.empty.setVisible(not has_tables)
        if has_tables:
            self.chooser.setCurrentIndex(0)
            self._show_current()
        else:
            self.view.setModel(None)
        return len(tables)

    def table_at(self, index: int) -> tuple[str, list[list[str]]] | None:
        """الجدول اللي على الشاشة دلوقتي، للاختبارات وللتقرير."""
        if 0 <= index < len(self._tables):
            return self._tables[index]
        return None

    def _show_current(self, _index: int = 0) -> None:
        """ارسم الجدول المختار بأعمدته الحقيقية."""
        chosen = self.table_at(self.chooser.currentIndex())
        if chosen is None:
            self.view.setModel(None)
            return
        _title, rows = chosen
        header = rows[0] if rows else []
        model = QStandardItemModel(self.view)
        model.setHorizontalHeaderLabels([str(cell) for cell in header])
        for row in rows[1:]:
            items = [QStandardItem(str(cell)) for cell in row]
            for item in items:
                item.setEditable(False)
            model.appendRow(items)
        self.view.setModel(model)
        self.view.resizeColumnsToContents()


def tables_of(outline: Any) -> list[tuple[str, list[list[str]]]]:
    """جداول المستند من القراءة نفسها، وبعنوان زي اللي في الشاشة الرئيسية."""
    tables: list[tuple[str, list[list[str]]]] = []
    for table in getattr(outline, "tables", ()) or ():
        title = t(
            "shell.document.table_title",
            number=f"{table.index + 1}",
            rows=f"{table.rows}",
            columns=f"{table.columns}",
        )
        tables.append((title, [list(row) for row in table.cells]))
    return tables
