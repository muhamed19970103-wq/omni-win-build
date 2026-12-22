"""تاب «جداول المستند»: كل جدول في مستند وورد/بوربوينت كجدول حقيقي.

الشاشة الافتراضية بتعرض المستند كصفوف (فقرة، جدول، صف جدول) — ده مفيد للبحث
والتصدير، لكن الجدول نفسه بيبان كنص فيه `|`. التاب ده بيرسم كل جدول بأعمدته:
قايمة بالجداول، وتحتها جدول بأعمدة الجدول الأصلي وخلاياه.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.export.pdf_workbook import docx_to_excel
from omni.format.reasons import arabic_reason
from omni.ui.components.qss import sheet_switcher_rules


class DocumentTables(QWidget):
    """جداول المستند كجداول حقيقية، واحد في كل مرة."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Build the chooser and the table view, both empty."""
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        # حالتين، وواحدة بس منهم بتترسم: صفحة الجداول وصفحة «مفيش جدول».
        # التبديل بينهم بـQStackedWidget عشان رسالة «لا يوجد جدول» مستحيل
        # تظهر جنب قايمة مليانة — مش مسألة إخفاء وليبل سايح في نفس الليّاوت.
        self._pages = QStackedWidget(self)
        self._table_page = QWidget(self._pages)
        page = QVBoxLayout(self._table_page)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(8)
        # ليبل + سهم: خانة نص عادية مش بتبان قايمة، وده نفس اللي اتصلح في
        # قايمة الشيتات.
        self.chooser_label = QLabel(t("shell.document_tables.choose"), self._table_page)
        page.addWidget(self.chooser_label)
        self.chooser = QComboBox(self._table_page)
        self.chooser.setObjectName("documentSheetSwitcher")
        self.chooser.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # الستايل من مكان واحد مع قايمة الورقة: نفس الشكل، ومفيش أرقام بكسل في
        # كود الشاشة (token_lint بيمنعها).
        self.chooser.setStyleSheet(sheet_switcher_rules())
        self.chooser.currentIndexChanged.connect(self._show_current)
        page.addWidget(self.chooser)
        self.view = QTableView(self._table_page)
        self.view.setObjectName("documentTableView")
        self.view.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.view.setAlternatingRowColors(True)
        self.view.horizontalHeader().setStretchLastSection(True)
        page.addWidget(self.view, 1)
        # التصدير من نفس التاب: نفس كاتب PDF، ومسار واحد للأسماء المعرّفة.
        self.export_button = QPushButton(t("shell.document_tables.export"), self._table_page)
        self.export_button.setObjectName("documentTablesExport")
        # `checked: bool` كان بيوصل كـ`target`، فالتصدير كان بيفيض بـ
        # `'bool' object has no attribute 'exists'` بدل ما يسأل عن اسم ملف.
        self.export_button.clicked.connect(lambda: self.export_to_excel())  # noqa: PLW0108
        page.addWidget(self.export_button)
        self._pages.addWidget(self._table_page)
        self._empty_page = QWidget(self._pages)
        empty_layout = QVBoxLayout(self._empty_page)
        empty_layout.setContentsMargins(0, 0, 0, 0)
        self.empty = QLabel(t("shell.document_tables.none"), self._empty_page)
        self.empty.setWordWrap(True)
        empty_layout.addWidget(self.empty)
        empty_layout.addStretch(1)
        self._pages.addWidget(self._empty_page)
        layout.addWidget(self._pages, 1)
        self.status = QLabel("", self)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self._tables: list[tuple[str, list[list[str]]]] = []
        self._source: Path | None = None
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
        self.export_button.setVisible(has_tables)
        self.chooser.setVisible(has_tables)
        self.chooser_label.setVisible(has_tables)
        self.view.setVisible(has_tables)
        # صفحة واحدة بس بتترسم: القايمة أو رسالة «مفيش جدول»، مش الاتنين.
        self._pages.setCurrentIndex(0 if has_tables else 1)
        if has_tables:
            self.chooser.setCurrentIndex(0)
            self._show_current()
        else:
            self.view.setModel(None)
        return len(tables)

    def show_source(self, source: Path) -> None:
        """الملف المفتوح — التصدير بيقرا منه بنفسه، مش من الجدول المرسوم."""
        self._source = Path(source)

    def export_to_excel(self, target: Path | None = None) -> Path | None:
        """اكتب جداول المستند في مصنف جديد، وارجّع المسار أو None لو مفيش ملف."""
        if self._source is None:
            self.status.setText(t("shell.document_tables.no_source"))
            return None
        chosen = target
        if chosen is None:
            suggested = self._source.with_suffix(".xlsx")
            picked, _filter = QFileDialog.getSaveFileName(
                self, t("shell.document_tables.export"), str(suggested), "*.xlsx"
            )
            if not picked:
                return None
            chosen = Path(picked)
        if chosen.exists() and not self._confirm_add_inside(chosen):
            return None
        try:
            result = docx_to_excel(self._source, chosen)
        except Exception as error:  # الرسالة بتوصل عربي، مش traceback
            self.status.setText(
                t(
                    "shell.document_tables.export_failed",
                    reason=arabic_reason(error, doing=t("shell.document_tables.export")),
                )
            )
            return None
        self.status.setText(
            t(
                "shell.document_tables.exported",
                path=str(result.path),
                rows=f"{result.rows}",
                sheets=f"{result.sheets}",
            )
        )
        return result.path

    def _confirm_add_inside(self, chosen: Path) -> bool:
        """المصنف موجود: نقول بوضوح إننا **هنضيف جواه**، مش هنحل محله.

        السؤال ده مش تزيين: المسار القديم كان بيعمل مصنف جديد بنفس الاسم،
        فشيتات وصيغ الملف القديم تختفي من غير ما حد يسأل.
        """
        answer = QMessageBox.question(
            self,
            t("shell.document_tables.add_inside_title"),
            t("shell.document_tables.add_inside", path=chosen.name),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        return answer == QMessageBox.StandardButton.Yes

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
