"""The import screen: see the file before it becomes a table."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.core.exceptions import OmniError, OmniValueError
from omni.format.reasons import arabic_reason
from omni.imports.service import supported_file_patterns
from omni.ui.components.badges import Badge
from omni.ui.components.buttons import Button
from omni.ui.grid import display_value
from omni.ui.jobs import TaskRunner
from omni.ui.shell.db_connect import DbConnectPanel
from omni.ui.tokens import load_tokens

COLUMN_WIDTH = 140


SHEET_PLACEHOLDER = "—"


class ImportScreen(QWidget):
    """A path, a preview, a table name, and one button that loads it.

    The reading and loading themselves are handed in as callables, so this
    widget knows nothing about duckdb or the file formats.
    """

    import_requested = Signal(str, str)
    # كلمة سر الملف، لما الملف يطلبها فعلًا: (اسم الملف، كلمة السر).
    password_submitted = Signal(str, str)
    preview_requested = Signal(str)
    #: سبب إن الزرار ماعملش حاجة (مسار فاضي، أو قارئ القياس مش موصول).
    refused = Signal(str)

    def __init__(  # noqa: PLR0915
        self,
        previewer: Callable[..., dict[str, Any]] | None = None,
        theme_name: str = "light",
        parent: QWidget | None = None,
        measurement_previewer: Callable[[str], dict[str, Any]] | None = None,
    ) -> None:
        """Build the screen; ``previewer`` reads a path and returns plain data."""
        super().__init__(parent)
        self.setObjectName("importScreen")
        self.theme_name = theme_name
        self._tokens = load_tokens(theme_name)
        self._previewer = previewer
        # قارئ ملفات القياس بيتنادى صراحةً من زراره، ومش بيدخل الكشف التلقائي.
        self._measurement_previewer = measurement_previewer
        self.preview: dict[str, Any] | None = None

        self.heading = QLabel(t("shell.import.title"), self)
        self.heading.setObjectName("type-title")
        self.hint = QLabel(t("shell.import.subtitle"), self)
        self.hint.setObjectName("muted")
        self.path_field = QLineEdit(self)
        self.path_field.setPlaceholderText(t("shell.import.path_placeholder"))
        self.browse_button = Button(t("shell.import.browse"), kind="secondary", parent=self)
        self.browse_button.clicked.connect(self.choose_path)
        self.preview_button = Button(t("shell.import.preview"), kind="secondary", parent=self)
        self.preview_button.clicked.connect(lambda _checked=False: self.request_preview())
        self.measurement_button = Button(
            t("shell.import.measurement"), kind="secondary", parent=self
        )
        self.measurement_button.clicked.connect(
            lambda _checked=False: self.start_measurement_preview()
        )
        self.db_button = Button(t("shell.import.from_database"), kind="secondary", parent=self)
        self.db_button.setObjectName("dbToggleButton")
        self.db_button.clicked.connect(self.toggle_database)
        self.db_panel = DbConnectPanel(parent=self)
        self.db_panel.setVisible(False)
        self.kind_badge = Badge(t("shell.import.no_file"), tone="neutral", parent=self)
        self.notes = QLabel("", self)
        self.notes.setObjectName("muted")
        self.notes.setWordWrap(True)
        self.table = QTableWidget(self)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sheet_label = QLabel(t("shell.import.sheet"), self)
        self.sheet_label.setObjectName("muted")
        self.sheet_box = QComboBox(self)
        self.sheet_box.setObjectName("sheetChooser")
        self.sheet_box.setMinimumWidth(160)
        # A combo with no items has nothing for a screen reader to name, so it
        # carries one placeholder until a workbook brings its sheets.
        self.sheet_box.addItem(SHEET_PLACEHOLDER)
        self.sheet_box.setAccessibleName(t("shell.import.sheet"))
        self.sheet_box.currentTextChanged.connect(self._sheet_chosen)
        self.sheet_label.setVisible(False)
        self.sheet_box.setVisible(False)
        # قايمة الترميز: «تلقائي» (الكشف) وتحتها التلاتة اللي شغل مكتب مصري
        # بيحتاجها. مخفية لحد ما المعاينة تقول إن الملف نصي، لأن إكسل وPDF
        # مالهمش ترميز يتغيّر (DF-144، قرار المالك ١ يناير ٢٠٢٧).
        self.encoding_label = QLabel(t("shell.import.encoding"), self)
        self.encoding_label.setObjectName("muted")
        self.encoding_box = QComboBox(self)
        self.encoding_box.setObjectName("encodingChooser")
        self.encoding_box.setAccessibleName(t("shell.import.encoding"))
        for label, value in (
            (t("shell.import.encoding_auto"), ""),
            ("UTF-8", "utf-8"),
            ("Windows-1256", "cp1256"),
            ("UTF-16", "utf-16"),
        ):
            self.encoding_box.addItem(label, value)
        self.encoding_box.currentIndexChanged.connect(
            lambda _index: self._encoding_chosen()
        )
        self.encoding_label.setVisible(False)
        self.encoding_box.setVisible(False)
        self.name_field = QLineEdit(self)
        self.name_field.setPlaceholderText(t("shell.import.table_name"))
        # اسم الجدول تابع للملف اللي اتفتح: ملف جديد = اسم جديد. الاسم اللي
        # بيكتبه المستخدم بإيده لنفس الملف هو اللي بيفضل (DF-316).
        self._name_source = ""
        self.name_field.textEdited.connect(self._name_edited)
        self.import_button = Button(t("shell.common.import"), kind="primary", parent=self)
        self.import_button.clicked.connect(self.request_import)
        # حقل كلمة السر: مخفي دايمًا إلا لما الملف يطلب كلمة سر فعلية. الملف
        # اللي مش مقفول مايشوفش الحقل ده أصلًا، واللي مقفول بيقوله في سطر واحد
        # بدل رسالة «تالف» (DF-الملف المقفول).
        self.password_label = QLabel(t("shell.import.password_label_plain"), self)
        self.password_field = QLineEdit(self)
        self.password_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_field.setPlaceholderText(t("shell.import.password_hint"))
        self.password_button = Button(t("shell.import.password_open"), kind="primary", parent=self)
        self.password_button.clicked.connect(self.submit_password)
        self.password_field.returnPressed.connect(self.submit_password)
        self.password_label.setVisible(False)
        self.password_field.setVisible(False)
        self.password_button.setVisible(False)
        self._password_file = ""
        self.status = QLabel("", self)
        self.status.setObjectName("muted")
        # القراءة بتجري على خيط تاني، فالشاشة محتاجة تقول إنها شغالة بدل ما تتجمّد
        # من غير أي علامة (DF-234). المدى 0..0 = مؤشر بيدور، لأن القراءة مش بتقول
        # نسبة، والنسبة المخترعة أسوأ من مؤشر صادق.
        self.busy = QProgressBar(self)
        self.busy.setObjectName("measurementBusy")
        self.busy.setRange(0, 0)
        self.busy.setTextVisible(False)
        self.busy.setMaximumWidth(120)
        self.busy.setVisible(False)
        self._measurement_runner = TaskRunner(self)
        self._measurement_runner.finished.connect(self._on_measurement_finished)
        self._measurement_runner.failed.connect(self._on_measurement_failed)

        top = QGridLayout()
        top.addWidget(self.path_field, 0, 0)
        top.addWidget(self.browse_button, 0, 1)
        top.addWidget(self.preview_button, 0, 2)
        top.addWidget(self.measurement_button, 0, 3)
        top.addWidget(self.busy, 0, 4)
        top.addWidget(self.kind_badge, 0, 5)
        top.addWidget(self.db_button, 0, 6)
        self.password_row = QGridLayout()
        self.password_row.addWidget(self.password_label, 0, 0)
        self.password_row.addWidget(self.password_field, 0, 1)
        self.password_row.addWidget(self.password_button, 0, 2)
        bottom = QGridLayout()
        bottom.addWidget(self.sheet_label, 0, 0)
        bottom.addWidget(self.sheet_box, 0, 1)
        bottom.addWidget(self.encoding_label, 1, 0)
        bottom.addWidget(self.encoding_box, 1, 1)
        bottom.addWidget(self.name_field, 0, 2)
        bottom.addWidget(self.import_button, 0, 3)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            self._tokens.space["lg"],
            self._tokens.space["lg"],
            self._tokens.space["lg"],
            self._tokens.space["lg"],
        )
        layout.setSpacing(self._tokens.space["sm"])
        layout.addWidget(self.heading)
        layout.addWidget(self.hint)
        layout.addLayout(top)
        layout.addWidget(self.db_panel)
        layout.addWidget(self.notes)
        layout.addWidget(self.table, 1)
        layout.addLayout(bottom)
        layout.addLayout(self.password_row)
        layout.addWidget(self.status)

    def toggle_database(self) -> bool:
        """Show or hide the database connection form; returns whether it is shown."""
        shown = not self.db_panel.isVisibleTo(self)
        self.db_panel.setVisible(shown)
        return shown

    def choose_path(self) -> str | None:
        """Ask for a file, put it in the field and show its preview."""
        path, _selected = QFileDialog.getOpenFileName(
            self,
            t("shell.import.browse"),
            str(Path.home()),
            t("shell.controller.file_filters", patterns=supported_file_patterns()),
        )
        if not path:
            return None
        self.path_field.setText(path)
        self.request_preview()
        return path

    def chosen_encoding(self) -> str:
        """الترميز اللي المستخدم اختاره، أو نص فاضي معناه «تلقائي»."""
        value = self.encoding_box.currentData()
        return str(value or "")

    def _encoding_chosen(self) -> None:
        """تغيير الترميز بيعيد قراءة نفس الملف فورًا، من غير اختياره تاني."""
        if self.path_field.text().strip():
            self.request_preview()

    def request_preview(self, sheet: str | None = None) -> dict[str, Any] | None:
        """Ask for a preview of the typed path, from one sheet when one is named."""
        path = self.path_field.text().strip()
        if not path:
            self.status.setText(t("shell.import.need_path"))
            return None
        self.preview_requested.emit(path)
        if self._previewer is None:
            return None
        # A previewer that only takes a path keeps working: the sheet is an
        # addition to the contract, not a replacement for it.
        encoding = self.chosen_encoding()
        try:
            payload = self._read_preview(path, sheet, encoding)
        except OmniError as refusal:
            self.show_refusal(refusal)
            return None
        except Exception as error:
            # أي حاجة تانية من القارئ (ملف تالف، محرك ناقص) بتوصل كسطر عربي.
            # قبل كده كانت بتطلع من الزرار كاستثناء، فالمستخدم ما يشوفش أي رسالة.
            self.status.setText(
                t(
                    "shell.import.preview_failed",
                    reason=arabic_reason(error, doing=t("shell.doing.preview_file")),
                )
            )
            return None
        self.set_preview(payload)
        return payload

    def _read_preview(
        self, path: str, sheet: str | None, encoding: str
    ) -> dict[str, Any]:
        """اقرا المعاينة بالترميز المختار، ومن غير كسر قارئ بياخد المسار بس."""
        if self._previewer is None:
            return {}
        if encoding:
            try:
                return self._previewer(path, sheet, encoding=encoding)
            except OmniError as refusal:
                if getattr(refusal, "code", "") in {"OMNI-ING-012", "OMNI-IO-010"}:
                    # الملف مش بالترميز اللي اختاره: جملة واحدة تقول كده وتقول
                    # الطريق الراجع، بدل خطأ إنجليزي من القارئ.
                    raise OmniValueError(
                        t("shell.import.encoding_failed", encoding=encoding),
                        code="OMNI-ING-013",
                        context={"encoding": encoding, "path": path},
                    ) from refusal
                raise
            except TypeError as error:
                if "encoding" not in str(error):
                    raise
                # قارئ قديم مالوشencoding: بنقرا بالتلقائي ونقول للمستخدم إن
                # اختياره مش بيتطبّق بدل ما نسيب الشاشة تفضل زي ما هي.
                self.status.setText(t("shell.import.encoding_failed", encoding=encoding))
        return self._previewer(path, sheet) if sheet else self._previewer(path)

    def request_measurement_preview(self) -> dict[str, Any] | None:
        """اقرا المسار كملف قياس واعرضه قبل أي استيراد.

        الرفض بيتعرض بكوده ورسالته بالمصري، ومفيش traceback بيوصل للمستخدم.
        """
        path = self.path_field.text().strip()
        if not path:
            self.status.setText(t("shell.import.need_path"))
            return None
        if self._measurement_previewer is None:
            self.status.setText(t("shell.import.measurement_off"))
            return None
        try:
            payload = self._measurement_previewer(path)
        except OmniError as refusal:
            self.show_refusal(refusal)
            return None
        except Exception as error:
            self.status.setText(
                t(
                    "shell.import.preview_failed",
                    reason=arabic_reason(error, doing=t("shell.doing.preview_file")),
                )
            )
            return None
        self.set_preview(payload)
        return payload

    def start_measurement_preview(self) -> bool:
        """اقرا ملف القياس على خيط تاني، والشاشة تفضل حيّة (DF-234).

        الزرار بينفّذ على خيط الواجهة قبل كده، فالشاشة كانت بتتجمّد لحد ما
        القراءة تخلص. دلوقتي القراءة بتمشي في `TaskRunner`، والزرار بيتقفل
        ومؤشر بيدور بيبان، وكل لمسة ويدجت بتحصل على خيط الواجهة في الأحداث.
        """
        if self._measurement_runner.is_running():
            return False
        path = self.path_field.text().strip()
        if not path:
            self.status.setText(t("shell.import.need_path"))
            self.refused.emit(t("shell.import.need_path"))
            return False
        if self._measurement_previewer is None:
            self.status.setText(t("shell.import.measurement_off"))
            self.refused.emit(t("shell.import.measurement_off"))
            return False
        self._set_busy(True)
        started = self._measurement_runner.start(
            lambda _report, _cancelled: self._read_measurement(path)
        )
        if not started:
            self._set_busy(False)
        return started

    def _read_measurement(self, path: str) -> tuple[str, Any]:
        """على الخيط التاني: قراءة بس. مفيش ويدجت بيتلمس من هنا."""
        reader = self._measurement_previewer
        if reader is None:
            return "off", None
        try:
            return "ok", reader(path)
        except OmniError as refusal:
            return "refusal", refusal
        except Exception as error:  # every reader failure is a line for the reader
            return "failed", str(error)

    def _on_measurement_finished(self, result: tuple[str, Any]) -> None:
        """على خيط الواجهة: اللي القراءة رجعته بيتعرض زي ما الزرار المتزامن كان بيعرضه."""
        self._set_busy(False)
        kind, value = result
        if kind == "ok":
            self.set_preview(value)
        elif kind == "refusal":
            self.show_refusal(value)
        else:
            self.status.setText(t("shell.import.preview_failed", reason=arabic_reason(value)))

    def _on_measurement_failed(self, message: str) -> None:
        """خطأ مش متوقع في الـrunner نفسه: الزرار يرجع يتفتح، والرسالة عربية."""
        self._set_busy(False)
        self.status.setText(t("shell.import.preview_failed", reason=arabic_reason(message)))

    def _set_busy(self, busy: bool) -> None:
        """مؤشر الشغل والزرارين: مقفولين طول ما القراءة شغالة، ومفتوحين بعدها."""
        self.busy.setVisible(busy)
        self.measurement_button.setEnabled(not busy)
        self.preview_button.setEnabled(not busy)
        if busy:
            self.status.setText(t("shell.import.measurement_running"))

    def show_refusal(self, refusal: OmniError) -> None:
        """الملف اترفض: الكود والرسالة، والجدول بيتفضّى — مش معاينة نصها صح."""
        self.preview = None
        self.table.clear()
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        self.notes.setText("")
        self.kind_badge.setText(t("shell.import.refused"))
        self.kind_badge.setProperty("tone", "danger")
        self.kind_badge.style().unpolish(self.kind_badge)
        self.kind_badge.style().polish(self.kind_badge)
        # الكود مش في الجملة: «OMNI-EXT-017» جوه نص عربي بيقرا كضجيج، والقارئ
        # محتاجه في اللوج والنسخ مش في وشه (DF-206b). الجملة تفضل عربية،
        # والكود في التلميح وعلى الحافظة.
        # DF-283: الكود وسم في آخر السطر زي سطر فشل التحميل، مش مخفي ومش
        # قاطع الجملة. الجملة العربية كاملة الأول، وبعد آخر فاصل الكود.
        self.status.setText(
            t("shell.import.refused_message", message=refusal.message, code=refusal.code)
        )
        self.status.setToolTip(t("shell.import.refused_code", code=refusal.code))

    def _sheet_chosen(self, name: str) -> None:
        """The user picked another sheet: read it and show what it holds."""
        if not name or not self.preview:
            return
        if name == self.preview.get("sheet"):
            return
        self.request_preview(name)

    def chosen_sheet(self) -> str | None:
        """The sheet the user chose, or None when the file has a single sheet."""
        if not self.sheet_box.isVisibleTo(self) or self.sheet_box.count() <= 1:
            return None
        return self.sheet_box.currentText() or None

    def set_preview(self, payload: dict[str, Any]) -> None:
        """Fill the badge, the notes and the table from a preview payload."""
        self.preview = payload
        self.kind_badge.setText(str(payload.get("kind", t("shell.import.file"))))
        self.kind_badge.setProperty("tone", "info")
        self.kind_badge.style().unpolish(self.kind_badge)
        self.kind_badge.style().polish(self.kind_badge)
        self._fill_sheets(payload)
        notes = list(payload.get("notes", []))
        # الملف النصي هو الوحيد اللي المعاينة بتحكي فيه عن الترميز؛ إكسل وPDF
        # مالهمش ترميز، فالقايمة بتفضل مخفية عندهم.
        text_file = any(t("shell.import.encoding") in note for note in notes)
        self.encoding_label.setVisible(text_file)
        self.encoding_box.setVisible(text_file)
        notes.append(t("shell.import.rows", count=f"{payload.get('row_count', 0):,}"))
        self.notes.setText(" • ".join(notes))
        # «None» كانت بتتطبع في كل خانة فاضية وفي كل عنوان عمود بلا نص: أول
        # حاجة المستخدم بيشوفها بعد ما يختار الملف، وكانت بتبان مكسورة.
        # الخانة الفاضية بتفضل فاضية، والعنوان الفاضي بياخد اسم موضعه.
        columns = [
            str(column).strip()
            if column is not None and str(column).strip()
            else f"column_{index + 1}"
            for index, column in enumerate(payload.get("columns", []))
        ]
        rows = list(payload.get("rows", []))
        self.table.clear()
        self.table.setColumnCount(len(columns))
        self.table.setRowCount(len(rows))
        self.table.setHorizontalHeaderLabels(columns)
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                shown = "" if value is None else display_value(value, columns[column_index])
                self.table.setItem(row_index, column_index, QTableWidgetItem(shown))
        for column_index in range(self.table.columnCount()):
            self.table.setColumnWidth(column_index, COLUMN_WIDTH)
        source = self.path_field.text().strip() or str(payload.get("source", ""))
        if source != self._name_source or not self.name_field.text().strip():
            stem = str(payload.get("source", "table")).rsplit(".", 1)[0]
            self.name_field.setText(stem or "table")
            self._name_source = source
        self.status.setText(t("shell.import.ready", kind=payload.get("source")))

    def _name_edited(self, _text: str) -> None:
        """المستخدم كتب الاسم بنفسه: يفضل زي ما هو على نفس الملف."""
        self._name_source = self.path_field.text().strip()

    def _fill_sheets(self, payload: dict[str, Any]) -> None:
        """Offer the workbook's sheets, and hide the chooser when there is one."""
        sheets = [str(name) for name in payload.get("sheets", [])]
        self.sheet_box.blockSignals(True)
        self.sheet_box.clear()
        self.sheet_box.addItems(sheets)
        current = str(payload.get("sheet") or (sheets[0] if sheets else ""))
        if current:
            self.sheet_box.setCurrentText(current)
        self.sheet_box.blockSignals(False)
        many = len(sheets) > 1
        self.sheet_label.setVisible(many)
        self.sheet_box.setVisible(many)

    def request_import(self) -> tuple[str, str] | None:
        """Ask for the import with the typed path and table name."""
        path = self.path_field.text().strip()
        name = self.name_field.text().strip()
        if not path or not name:
            self.status.setText(t("shell.import.need_path_and_name"))
            return None
        self.import_requested.emit(path, name)
        self.status.setText(t("shell.import.imports", name=name))
        return (path, name)

    def clear_status(self) -> None:
        """امسح سطر «يستورد: …» — الشغل خلص، والسطر مش بيقول حاجة صح بعده."""
        self.status.setText("")

    def ask_for_password(self, file_name: str) -> None:
        """الملف طلب كلمة سر: اعرض الحقل وخلّي المؤشر فيه."""
        self._password_file = file_name
        self.password_label.setText(t("shell.import.password_label", name=file_name))
        for widget in (self.password_label, self.password_field, self.password_button):
            widget.setVisible(True)
        self.status.setText(t("shell.import.password_needed", name=file_name))
        self.password_field.clear()
        self.password_field.setFocus()

    def hide_password(self) -> None:
        """اخفي حقل كلمة السر، وامسح اللي فيه."""
        self.password_field.clear()
        for widget in (self.password_label, self.password_field, self.password_button):
            widget.setVisible(False)

    def submit_password(self) -> tuple[str, str] | None:
        """المستخدم كتب كلمة السر وضغط «افتح»."""
        secret = self.password_field.text()
        if not secret:
            self.status.setText(t("shell.import.password_empty"))
            return None
        file_name = self._password_file
        self.status.setText(t("shell.import.password_trying", name=file_name))
        self.hide_password()
        self.password_submitted.emit(file_name, secret)
        return (file_name, secret)
