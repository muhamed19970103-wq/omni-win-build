"""تاب «PDF → إكسل»: جداول الـPDF على الشاشة الأول، وبعدين تتكتب في مصنف.

الترتيب ده مقصود: محمد بيشوف **إيه اللي اتلقى** (كام جدول، في أي صفحة، بكام
صف وعمود) قبل ما أي ملف إكسل يتفتح. الشاشة ما بتكتبش حاجة وقت القراءة — زر
الكتابة هو الوحيد اللي بيلمس القرص، وبيقول بعدها إيه اللي اتكتب فين وبأي اسم
معرّف، عشان الصيغ اللي هو بيكتبها في إكسل تلاقي الاسم.

المسار واحد: `omni.export.pdf_workbook.pdf_to_excel` هو نفسه اللي الـCLI
بينادي، فمفيش نسختين من نفس المنطق.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QRadioButton,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.export.pdf_workbook import (
    TableBlock,
    formula_conflicts,
    pdf_to_excel,
    read_tables,
)
from omni.format.reasons import arabic_reason
from omni.ui.components.base import TokenWidget
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.labels import rows_word
from omni.ui.jobs import TaskRunner

#: الأعمدة اللي بتتعرض في قايمة الجداول اللي اتلقت، بمفاتيح الكتالوج وبس.
_SHOWN: tuple[tuple[str, str], ...] = (
    ("shell.pdf_excel.columns.table", "text"),
    ("shell.pdf_excel.columns.pages", "text"),
    ("shell.pdf_excel.columns.rows", "number"),
    ("shell.pdf_excel.columns.width", "number"),
    ("shell.pdf_excel.columns.header", "text"),
)


class PdfExcelScreen(TokenWidget):
    """اختار PDF، شوف جداوله، واكتبها في إكسل — شيت جديد أو مكان في شيت."""

    #: اتكتب مصنف: النص الجاهز للعرض (نفس اللي في سطر الحالة).
    written = Signal(str)

    def __init__(  # noqa: PLR0915 - شاشة واحدة بتتبني مرة
        self, theme_name: str = "light", parent: QWidget | None = None
    ) -> None:
        """شاشة فاضية: مفيش PDF ومفيش جداول لحد ما `load` تتنده."""
        super().__init__(theme_name, parent)
        self.setObjectName("pdfExcelScreen")
        self._source: Path | None = None
        self._blocks: list[TableBlock] = []
        self._target: Path | None = None
        #: قراءة الجداول على خيط تاني: قراءة كشف ١١ صفحة بتاخد ~٢٥ ثانية على
        #: خيط الواجهة، فالشاشة كانت بتتجمّد واللي داس «اختار ملف PDF» بيحس إن
        #: الزرار مابيقراش الملف أصلًا (شكوى محمد على 0.1.31).
        self._reader = TaskRunner(self)
        self._reader.finished.connect(self._on_tables_read)
        self._reader.failed.connect(self._on_read_failed)

        self._card = Card(t("shell.pdf_excel.title"), theme_name, self, stretch=False)
        self._intro = QLabel(t("shell.pdf_excel.no_file"), self._card)
        self._intro.setObjectName("CardSub")
        self._intro.setWordWrap(True)
        self._card.body.addWidget(self._intro, 0)

        self._pick = Button(t("shell.pdf_excel.open"), "primary", parent=self._card)
        self._pick.clicked.connect(self.choose_pdf)
        top = QWidget(self._card)
        top_row = QHBoxLayout(top)
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(self.tokens.space["sm"])
        top_row.addWidget(self._pick)
        top_row.addStretch(1)
        self._card.body.addWidget(top, 0)

        self._count = QLabel("", self._card)
        self._count.setObjectName("CardSub")
        self._count.setWordWrap(True)
        self._card.body.addWidget(self._count, 0)

        self._table = DataTable(
            columns=[
                Column(key, t(key), kind=kind, align="end" if kind == "number" else "start")
                for key, kind in _SHOWN
            ],
            mode=theme_name,
            page_size=10,
            parent=self._card,
        )
        self._table.setObjectName("PdfExcelTables")
        self._card.body.addWidget(self._table, 1)

        self._where = QLabel(t("shell.pdf_excel.where"), self._card)
        self._card.body.addWidget(self._where, 0)
        self._new = QRadioButton(t("shell.pdf_excel.new_workbook"), self._card)
        self._new.setChecked(True)
        self._new.toggled.connect(self._sync_destination)
        self._existing = QRadioButton(t("shell.pdf_excel.existing"), self._card)
        self._existing.toggled.connect(self._sync_destination)
        self._card.body.addWidget(self._new, 0)
        self._card.body.addWidget(self._existing, 0)

        place = QWidget(self._card)
        place_row = QHBoxLayout(place)
        place_row.setContentsMargins(0, 0, 0, 0)
        place_row.setSpacing(self.tokens.space["sm"])
        self._choose_target = Button(t("shell.pdf_excel.choose_target"), "secondary", parent=place)
        self._choose_target.clicked.connect(self.choose_target)
        self._target_label = QLabel(t("shell.pdf_excel.no_target_file"), place)
        self._target_label.setObjectName("CardSub")
        self._sheet = QComboBox(place)
        self._sheet.setObjectName("pdfExcelSheet")
        self._cell = QLineEdit("A1", place)
        self._cell.setObjectName("pdfExcelCell")
        self._cell.setMaximumWidth(self.tokens.space["xl"])
        place_row.addWidget(self._choose_target)
        place_row.addWidget(self._target_label, 1)
        place_row.addWidget(QLabel(t("shell.pdf_excel.sheet"), place))
        place_row.addWidget(self._sheet)
        place_row.addWidget(QLabel(t("shell.pdf_excel.cell"), place))
        place_row.addWidget(self._cell)
        self._place_row = place
        self._card.body.addWidget(place, 0)

        self._index = QCheckBox(t("shell.pdf_excel.index"), self._card)
        self._index.setChecked(True)
        self._card.body.addWidget(self._index, 0)

        self._write = Button(t("shell.pdf_excel.write"), "primary", parent=self._card)
        self._write.setEnabled(False)
        self._write.clicked.connect(self.write)
        bottom = QWidget(self._card)
        bottom_row = QHBoxLayout(bottom)
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(self.tokens.space["sm"])
        bottom_row.addWidget(self._write)
        bottom_row.addStretch(1)
        self._card.body.addWidget(bottom, 0)

        self._status = QLabel("", self._card)
        self._status.setObjectName("CardSub")
        self._status.setWordWrap(True)
        self._card.body.addWidget(self._status, 0)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            self.tokens.space["md"],
            self.tokens.space["md"],
            self.tokens.space["md"],
            self.tokens.space["md"],
        )
        layout.addWidget(self._card)
        self._sync_destination()

    # ------------------------------------------------------------------ المدخل

    def choose_pdf(self) -> None:
        """اختار PDF من القرص، واقرا جداوله (بلا أي كتابة)."""
        chosen, _filter = QFileDialog.getOpenFileName(
            self, t("shell.pdf_excel.open"), "", t("shell.pdf_excel.pdf_filter")
        )
        if chosen:
            self.load(Path(chosen))

    def load(self, path: Path) -> int:
        """اقرا جداول `path` على خيط تاني واعرضها لما تخلص.

        بيرجّع 1 لو القراءة بدأت، و0 لو فيه قراءة شغالة أو الملف مش موجود.
        الشاشة بتفضل حيّة، والزرار بيتقفل، وسطر الحالة بيقول «بقرا…».
        """
        if self._reader.is_running():
            return 0
        self._source = Path(path)
        if not self._source.exists():
            self._status.setText(
                t("shell.pdf_excel.read_failed", reason=t("shell.pdf_excel.missing"))
            )
            return 0
        self._status.setText(t("shell.pdf_excel.reading", name=self._source.name))
        self._pick.setEnabled(False)
        started = self._reader.start(lambda _report, _cancelled: read_tables(self._source))
        if not started:
            self._pick.setEnabled(True)
            return 0
        return 1

    def _on_tables_read(self, blocks: list[TableBlock]) -> None:
        """على خيط الواجهة: الجداول وصلت، اعرضها."""
        self._pick.setEnabled(True)
        self.show_tables(list(blocks or []))

    def _on_read_failed(self, error: str) -> None:
        """على خيط الواجهة: القراءة سقطت، قول السبب بالعربي."""
        self._pick.setEnabled(True)
        self._blocks = []
        self.show_tables([])
        self._status.setText(
            t(
                "shell.pdf_excel.read_failed",
                reason=arabic_reason(error, doing=t("shell.pdf_excel.read_doing")),
            )
        )

    def is_reading(self) -> bool:
        """فيه قراءة شغالة دلوقتي."""
        return bool(self._reader.is_running())

    def show_tables(self, blocks: list[TableBlock]) -> int:
        """اعرض البلوكات على الشاشة؛ بيرجّع عددها."""
        self._blocks = list(blocks)
        rows = [
            [
                block.sheet,
                ", ".join(str(page + 1) for page in block.pages) or "—",
                len(block.rows),
                block.columns,
                block.header[0] if block.header else "—",
            ]
            for block in blocks
        ]
        self._table.set_rows(rows)
        name = self._source.name if self._source is not None else ""
        if not blocks:
            self._count.setText(t("shell.pdf_excel.none", name=name))
            self._status.setText("")
            self._write.setEnabled(False)
            return 0
        pages = len({page for block in blocks for page in block.pages})
        total = sum(len(block.rows) for block in blocks)
        self._count.setText(
            t(
                "shell.pdf_excel.found",
                name=name,
                tables=count_of(len(blocks), "shell.pdf_excel.tables", latin=True),
                rows=rows_word(total),
                pages=count_of(pages, "shell.pdf_excel.pages", latin=True),
            )
        )
        self._status.setText("")
        self._write.setEnabled(True)
        return len(blocks)

    def choose_target(self) -> None:
        """اختار المصنف الموجود اللي البلوكات هتلزق فيه، واقرا شيتاته."""
        chosen, _filter = QFileDialog.getOpenFileName(
            self, t("shell.pdf_excel.choose_target"), "", t("shell.pdf_excel.xlsx_filter")
        )
        if chosen:
            self.set_target(Path(chosen))

    def set_target(self, path: Path) -> list[str]:
        """حدّد المصنف الموجود، واملأ قايمة الشيتات منه؛ بيرجّع الشيتات."""
        from openpyxl import load_workbook  # noqa: PLC0415 - بيتحمّل عند الحاجة بس

        self._target = Path(path)
        self._target_label.setText(self._target.name)
        try:
            workbook = load_workbook(self._target, read_only=True)
            sheets = list(workbook.sheetnames)
            workbook.close()
        except Exception as error:
            sheets = []
            self._status.setText(
                t(
                    "shell.pdf_excel.target_failed",
                    reason=arabic_reason(error, doing=t("shell.pdf_excel.target_doing")),
                )
            )
        self._sheet.clear()
        self._sheet.addItems(sheets)
        return sheets

    # ------------------------------------------------------------------ الكتابة

    def _sync_destination(self) -> None:
        """«مكان في مصنف موجود» بس هو اللي بيفتح اختيار المصنف والشيت والخلية."""
        placing = bool(self._existing.isChecked())
        self._place_row.setVisible(placing)
        # الفهرس شيت جديد في مصنف جديد؛ جوه مصنف محمد بنكتب بلوك واحد ونسیبه
        # هو يقرر يعمل فهرس ولا لأ.
        self._index.setEnabled(not placing)

    def _confirm_overwrite(self, conflicts: list[str]) -> bool:
        """حوار التأكيد قبل الكتابة فوق صيغ: الافتراضي «لأ»."""
        answer = QMessageBox.question(
            self,
            t("shell.pdf_excel.conflict_title"),
            t(
                "shell.pdf_excel.conflict_body",
                cells=t("shell.pdf_excel.conflict_sep").join(conflicts[:8]),
            ),
            QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def destination(self) -> str:
        """``new`` لمصنف جديد، و``place`` لمكان في مصنف موجود."""
        return "place" if self._existing.isChecked() else "new"

    def write(self) -> Path | None:
        """اكتب البلوكات في إكسل، وقول إيه اللي اتكتب فين وبأي اسم."""
        if not self._blocks:
            self._status.setText(t("shell.pdf_excel.none", name=""))
            return None
        if self.destination() == "place":
            if self._target is None or not self._sheet.currentText():
                self._status.setText(t("shell.pdf_excel.no_target"))
                return None
            target = self._target
            sheet = self._sheet.currentText()
            cell = self._cell.text().strip() or "A1"
        else:
            stem = self._source.stem if self._source else t("shell.pdf_excel.tables_suffix")
            suggested = str(Path.home() / f"{stem} {t('shell.pdf_excel.workbook_suffix')}")
            chosen, _filter = QFileDialog.getSaveFileName(
                self,
                t("shell.pdf_excel.write"),
                suggested,
                t("shell.pdf_excel.xlsx_filter"),
            )
            if not chosen:
                return None
            target = Path(chosen)
            if target.suffix.lower() not in {".xlsx", ".xlsm"}:
                target = target.with_suffix(".xlsx")
            sheet = None
            cell = "A1"
        if sheet is not None:
            conflicts = formula_conflicts(target, sheet, cell, self._blocks)
            if conflicts and not self._confirm_overwrite(conflicts):
                self._status.setText(t("shell.pdf_excel.cancelled"))
                return None
        try:
            result = pdf_to_excel(
                self._source,
                target,
                sheet=sheet,
                cell=cell,
                index=self._index.isChecked(),
                overwrite_formulas=True,
            )
        except Exception as error:
            self._status.setText(
                t(
                    "shell.pdf_excel.write_failed",
                    reason=arabic_reason(error, doing=t("shell.pdf_excel.write_doing")),
                )
            )
            return None
        where = (
            t("shell.pdf_excel.saved_place", sheet=sheet or "", cell=cell)
            if sheet is not None
            else t("shell.pdf_excel.saved_new", sheets=result.sheets)
        )
        names = " · ".join([*result.names, *result.column_names]) or "—"
        message = t(
            "shell.pdf_excel.saved",
            rows=result.rows,
            name=result.path.name,
            where=where,
            names=names,
        )
        self._status.setText(message)
        # سطر العدّ ما يفضلش يقول «مفيش حاجة اتكتبت» بعد ما الملف اتكتب.
        pages = len({page for block in self._blocks for page in block.pages})
        self._count.setText(
            t(
                "shell.pdf_excel.found_written",
                name=result.path.name,
                tables=count_of(len(result.blocks), "shell.pdf_excel.tables", latin=True),
                rows=rows_word(result.rows),
                pages=count_of(pages, "shell.pdf_excel.pages", latin=True),
            )
        )
        self.written.emit(message)
        return result.path
