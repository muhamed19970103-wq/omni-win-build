"""شاشة الضريبة: بند ومبلغ وتاريخ، والناتج بمصدره — ومن غير صفر كدّاب.

الضرايب كانت في المكتبة بس: ضريبة الدخل والخصم والإضافة ونسبة الفاتورة
والإهلاك الضريبي كلهم بيمروا في الاختبارات، ومحمد ماكانش قادر يوصلهم من
البرنامج (DF-74). الشاشة دي هي الطريق: يختار البند، يكتب المبلغ والتاريخ،
والحساب بيتاخد من الحزمة اللي في الشجرة، ويطلع بقراره ومصدره.

قاعدة واحدة بتحكم الشاشة: **اللي مش محسوب بيتقال مش محسوب**. الحالة اللي القانون
بيستبعدها أو اللي محتاجة قرار مهني مابتعرضش صفر ولا شرطة تبان رقم: بتعرض
«مش محسوب — محتاج قرار» والسبب، والجدول بيفضل فاضي من الرقم.

التصدير بيكتب التقرير جنب ملف المدخلات ونسخة المستند اللي النسبة مقروءة منه،
فالورقة اللي بتتسلّم بتشيل دليلها معاها.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QDateEdit,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.commercial.state import state_root
from omni.fiscal.taxcase import (
    CHOICE,
    DAY,
    CaseInput,
    TaxCase,
    TaxCaseError,
    TaxOutcome,
    arabic_input_error,
    cases,
    compute_case,
)
from omni.fiscal.taxcase import (
    case as case_by_id,
)
from omni.format.reasons import arabic_reason
from omni.reporting.tax_report import write_tax_report
from omni.ui.components.base import TokenWidget
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.fields import Field, SelectField

__all__ = ["TaxScreen"]


#: اسم ملف حزمة جوه نص خطأ: `eg-vat-2026.json`.
_PACK_FILE = re.compile(r"([A-Za-z0-9_.\-]+\.json)")


def pack_file_name(error: BaseException) -> str:
    """اسم ملف الحزمة اللي وقعت، من نص الخطأ — فاضي لو النص مسمّاهوش."""
    match = _PACK_FILE.search(str(error))
    return match.group(1) if match else ""


def ltr(text: str) -> str:
    """مسار في وسط جملة عربية: علامتا LRE/PDF بتخلياه يتقري من الشمال لليمين.

    الكارت العربي بيرسم النص من اليمين، فمسار زي
    `/home/x/.omnianalyzer/logs/tax-packs.log` كان بيتعرض بالشرطة الأولى في
    الآخر — واللي بياخد المسار عشان يبعته بياخده غلط (X4).
    """
    return f"\u202a{text}\u202c"


def detail_log_path() -> Path:
    """مكان سطر التفاصيل الخام اللي بيتقال للشخص إنه يبعته."""
    return state_root() / "logs" / "tax-packs.log"


def log_pack_failure(error: BaseException) -> Path:
    """اكتب التفاصيل الخام في لوج، وارجع مساره.

    قبل كده النص الخام كان بيتشال بالكامل ومحدش بيكتبه في أي مكان (التعليق كان
    بيقول «مكانه اللوج» ومفيش نداء لوج أصلًا)، فالشخص اللي شاف الكارت ما كانش
    عنده حاجة يبعتها (عدسة الواجهة، جولة ٤).
    """
    target = detail_log_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(tz=UTC).isoformat(timespec="seconds")
    with target.open("a", encoding="utf-8") as handle:
        handle.write(f"{stamp} {type(error).__name__}: {error}\n")
    return target


class TaxScreen(TokenWidget):
    """شاشة واحدة: اختيار البند، مدخلاته، والنتيجة بجدول وتصدير."""

    #: آخر حساب اتعرض، عشان الشِل يحدّث اللي محتاج يتحدّث.
    computed = Signal(object)

    #: المدخلات اللي أنتجت `_outcome` بالظبط، وقت الحساب (تُملأ عند أول حساب).
    _outcome_inputs: dict[str, str] | None = None

    def __init__(
        self,
        theme_name: str = "light",
        parent: Any = None,
        *,
        root: str | Path | None = None,
    ) -> None:
        """شاشة فاضية بتقول إنها مستنية بند، وبتقرا البنود من الحزم."""
        super().__init__(theme_name, parent)
        self.setObjectName("taxScreen")
        self._root = root
        self._outcome: TaxOutcome | None = None
        self._case: TaxCase | None = None
        self._inputs: dict[str, QWidget] = {}

        self.card = Card(t("shell.tax.title"), theme_name, self, stretch=False, header=True)
        self.subtitle = QLabel(t("shell.tax.subtitle"), self.card)
        self.subtitle.setObjectName("CardSub")
        self.subtitle.setWordWrap(True)

        self.export_word = Button(t("shell.tax.export_word"), "secondary", parent=self.card)
        self.export_word.clicked.connect(lambda: self.choose_export(".docx"))
        self.export_excel = Button(t("shell.tax.export_excel"), "secondary", parent=self.card)
        self.export_excel.clicked.connect(lambda: self.choose_export(".xlsx"))
        self.card.add_header_widget(self.export_excel)
        self.card.add_header_widget(self.export_word)

        self.case_picker = SelectField(t("shell.tax.cases"), [], theme_name, self.card)
        self.case_picker.combo.currentIndexChanged.connect(self._on_case_changed)

        self.form_row = QWidget(self.card)
        self.form_layout = QHBoxLayout(self.form_row)
        self.form_layout.setContentsMargins(0, 0, 0, 0)
        self.compute_button = Button(t("shell.tax.compute"), "primary", parent=self.card)
        self.compute_button.clicked.connect(self._on_compute_pressed)

        self.summary = QLabel(t("shell.tax.empty"), self.card)
        self.summary.setObjectName("CardSub")
        self.summary.setWordWrap(True)
        self.pack_line = QLabel("", self.card)
        self.pack_line.setObjectName("CardSub")
        self.pack_line.setWordWrap(True)
        self.legal = QLabel("", self.card)
        self.legal.setObjectName("CardSub")
        self.legal.setWordWrap(True)
        self.notes = QLabel("", self.card)
        self.notes.setObjectName("CardSub")
        self.notes.setWordWrap(True)

        self.table = DataTable(
            columns=[
                Column("index", "", kind="index", align="center"),
                Column("case", t("shell.tax.columns.case"), kind="text", align="start", prose=True),
                # الفلوس بتتحدد صريح، مش باستنتاج من عنوان العمود: «أساس» مش
                # في MONEY_WORDS، فالأساس كان بيطلع 1,000,000 والملف 1,000,000.00
                # في نفس الصف اللي فيه 25,000.00.
                Column(
                    "base",
                    t("shell.tax.columns.base"),
                    kind="number",
                    align="end",
                    money=True,
                    unit="EGP",
                ),
                Column("rate", t("shell.tax.columns.rate"), kind="number", align="end"),
                Column(
                    "tax",
                    t("shell.tax.columns.tax"),
                    kind="number",
                    align="end",
                    money=True,
                    unit="EGP",
                ),
                # عمود «المصدر» اتشال من الجدول: عنوان المصدر القانوني بيوصل
                # ١٠٠ حرف، وأرضية العمود ٢٠٠ بكسل، فكان بيطلع «... 405 لسنة»
                # — دليل مقصوص أسوأ من دليل مش موجود. العنوان كامل في السطر
                # اللي فوق الجدول (`pack_line`) بلف تلقائي، ومعه اسم الحزمة
                # وحالة المراجعة، وفي تلميح الخانة لو المصدر رجع لعمود تاني.
                Column(
                    "status",
                    t("shell.tax.columns.status"),
                    kind="text",
                    align="center",
                    prose=True,
                ),
            ],
            rows=[],
            mode=theme_name,
            page_size=20,
            parent=self.card,
        )

        self.card.body.addWidget(self.subtitle, 0)
        self.card.body.addWidget(self.case_picker, 0)
        self.card.body.addWidget(self.form_row, 0)
        self.card.body.addWidget(self.compute_button, 0)
        self.card.body.addWidget(self.summary, 0)
        self.card.body.addWidget(self.pack_line, 0)
        self.card.body.addWidget(self.legal, 0)
        self.card.body.addWidget(self.notes, 0)
        self.card.body.addWidget(self.table, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.card, 1)
        self.reload_cases()

    # ------------------------------------------------------------------ cases

    def reload_cases(self) -> int:
        """اقرا البنود من الحزم، واعرضها. حزمة مكسورة بتخلي القايمة فاضية بالسبب."""
        try:
            every = cases(self._root)
        except Exception as error:
            # حزمة تالفة: العنوان بيسمّي اللي وقع (الحزم الضريبية)، والملاحظة
            # بتقول السبب والخطوة اللي بعدها. قبل كده الاتنين كانوا نفس الجملة،
            # فالمستخدم ما كانش عارف لا أي حزمة ولا يعمل إيه (DF-15).
            # النص الخام (إنجليزي وفيه مسار مطلق) مكانه اللوج مش الشاشة.
            pack = pack_file_name(error)
            where = log_pack_failure(error)
            self.summary.setText(
                t("shell.tax.pack_failed_named", name=pack) if pack else t("shell.tax.pack_failed")
            )
            reason = arabic_reason(error, fallback_ar="")
            lines = [reason] if reason and reason != t("shell.tax.pack_failed") else []
            lines.append(t("shell.tax.pack_failed_next"))
            lines.append(t("shell.tax.pack_details", path=ltr(str(where))))
            self.notes.setText("\n".join(lines))
            return 0
        self.case_picker.combo.blockSignals(True)
        self.case_picker.combo.clear()
        for entry in every:
            self.case_picker.combo.addItem(entry.title_ar, entry.case_id)
        self.case_picker.combo.blockSignals(False)
        if every:
            self.case_picker.combo.setCurrentIndex(0)
            self.set_case(every[0].case_id)
        return len(every)

    def _on_compute_pressed(self, _checked: bool = False) -> None:
        """الزرار بيبعت حالة التحديد مع الإشارة؛ الحساب مالوش علاقة بيها."""
        self.compute()

    def set_case(self, case_id: str) -> None:
        """اختار بند بالإسم، وابني مدخلاته.

        نتيجة البند القديم بتتشال مع تبديل البند: رقم اتحسب على مدخلات بند تاني
        تحت عنوان جديد هو تقرير مدموج من بندين، وأي مراجع بيعيد الحساب من الملف
        بيطلع رقم غير اللي على الورق.
        """
        entry = case_by_id(case_id)
        self._forget_outcome()
        self._case = entry
        index = self.case_picker.combo.findData(case_id)
        if index >= 0 and self.case_picker.combo.currentIndex() != index:
            self.case_picker.combo.blockSignals(True)
            self.case_picker.combo.setCurrentIndex(index)
            self.case_picker.combo.blockSignals(False)
        self._build_inputs(entry)

    def _forget_outcome(self) -> None:
        """امسح كل أثر لنتيجة سابقة: الرقم والملخص والحزمة والمادة والملاحظات."""
        self._outcome = None
        self._outcome_inputs = None
        self.table.set_rows([])
        self.summary.setText(t("shell.tax.empty"))
        self.pack_line.setText("")
        self.legal.setText("")
        self.notes.setText("")

    def _on_case_changed(self, _index: int) -> None:
        chosen = self.case_picker.combo.currentData()
        if chosen:
            self.set_case(str(chosen))

    def _clear_inputs(self) -> None:
        while self.form_layout.count():
            item = self.form_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()
        self._inputs.clear()

    def _build_inputs(self, entry: TaxCase) -> None:
        """مدخلات البند: مبلغ، تاريخ، أو قايمة — كل واحد بنوعه."""
        self._clear_inputs()
        for spec in entry.inputs:
            widget = self._input_widget(spec)
            self._inputs[spec.key] = widget
            self.form_layout.addWidget(widget, 1)

    def _input_widget(self, spec: CaseInput) -> QWidget:
        if spec.kind == CHOICE:
            select = SelectField(
                spec.label_ar,
                [choice.label_ar for choice in spec.choices],
                self._mode,
                self.form_row,
            )
            index = select.combo.findText(spec.default) if spec.default else -1
            for position, choice in enumerate(spec.choices):
                if choice.key == spec.default:
                    index = position
            if index >= 0:
                select.combo.setCurrentIndex(index)
            select.setProperty("input_key", spec.key)
            return select
        if spec.kind == DAY:
            holder = QWidget(self.form_row)
            column = QVBoxLayout(holder)
            column.setContentsMargins(0, 0, 0, 0)
            label = QLabel(spec.label_ar, holder)
            label.setObjectName("fieldLabel")
            edit = QDateEdit(holder)
            edit.setCalendarPopup(True)
            edit.setDisplayFormat("yyyy-MM-dd")
            edit.setDate(QDate.currentDate())
            edit.setObjectName(f"date_{spec.key}")
            column.addWidget(label)
            column.addWidget(edit)
            return holder
        field = Field(spec.label_ar, t("shell.tax.input.amount"), self._mode, self.form_row)
        field.edit.setObjectName(f"money_{spec.key}")
        return field

    @property
    def _mode(self) -> str:
        return self.theme_name

    # ----------------------------------------------------------------- values

    def inputs(self) -> dict[str, str]:
        """اللي المستخدم كتبه، بمفاتيح البند."""
        values: dict[str, str] = {}
        entry = self._case
        if entry is None:
            return values
        for spec in entry.inputs:
            widget = self._inputs.get(spec.key)
            if widget is None:
                continue
            if spec.kind == CHOICE:
                select = widget
                index = select.combo.currentIndex()
                values[spec.key] = spec.choices[index].key if 0 <= index < len(spec.choices) else ""
            elif spec.kind == DAY:
                edit = widget.findChild(QDateEdit, f"date_{spec.key}")
                values[spec.key] = edit.date().toString("yyyy-MM-dd") if edit else ""
            else:
                field = widget
                values[spec.key] = field.text.strip()
        return values

    def set_value(self, key: str, value: str) -> None:
        """اكتب قيمة في مدخل بالإسم — نفس المسار اللي المستخدم بيستخدمه."""
        widget = self._inputs.get(key)
        if widget is None:
            raise TaxCaseError(f"this case has no input {key!r}")
        entry = self._case
        spec = next((item for item in (entry.inputs if entry else ()) if item.key == key), None)
        if spec is None:
            raise TaxCaseError(f"this case has no input {key!r}")
        if spec.kind == CHOICE:
            index = next(
                (position for position, choice in enumerate(spec.choices) if choice.key == value),
                -1,
            )
            if index < 0:
                raise TaxCaseError(f"{value!r} is not one of {spec.key}'s options")
            widget.combo.setCurrentIndex(index)
        elif spec.kind == DAY:
            edit = widget.findChild(QDateEdit, f"date_{key}")
            if edit is None:
                raise TaxCaseError(f"{key}: the date field is missing")
            parsed = QDate.fromString(value, "yyyy-MM-dd")
            if not parsed.isValid():
                raise TaxCaseError(f"{value!r} is not an ISO date")
            edit.setDate(parsed)
        else:
            widget.edit.setText(value)

    # ---------------------------------------------------------------- compute

    def compute(self) -> TaxOutcome | None:
        """احسب البند اللي على الشاشة، واعرض الناتج أو السبب."""
        entry = self._case
        if entry is None:
            self.summary.setText(t("shell.tax.empty"))
            return None
        values = self.inputs()
        try:
            outcome = compute_case(entry.case_id, values, root=self._root)
        except (TaxCaseError, ValueError) as error:
            # مسار الحساب مش مسار التصدير: «التصدير ماحصلش» على مبلغ غلط بتقول
            # للمستخدم حاجة ماحصلتش، والمفتاحين المخصصين كانوا موجودين ومش مستخدمين.
            # الرسالة العربية من طبقة الضريبة نفسها اللي الـCLI بيستخدمها: القالب
            # `error_amount` كان بيحط نص الاستثناء الإنجليزي جوّه جملة عربية
            # («…: amount is not a number: 'abc'»).
            self.summary.setText(arabic_input_error(entry, error))
            self.table.set_rows([])
            self._outcome = None
            return None
        self.show_outcome(outcome, inputs=values)
        return outcome

    def show_outcome(self, outcome: TaxOutcome, *, inputs: dict[str, str] | None = None) -> None:
        """اعرض نتيجة جاهزة — نفس المسار اللي `compute` بيستخدمه."""
        self._outcome = outcome
        self._outcome_inputs = dict(inputs) if inputs is not None else dict(self.inputs())
        self.table.set_rows([{"index": 1, **outcome.row()}])
        if outcome.computed:
            self.summary.setText(
                t("shell.tax.ready", case=outcome.title_ar, status=outcome.status_ar)
            )
        else:
            # «الحساب جاهز» على حالة مش محسوبة بتوعد برقم مش موجود. العنوان
            # بيقول الحالة نفسها، والسبب تحتيه في الملاحظات.
            self.summary.setText(
                t("shell.tax.not_computed", case=outcome.title_ar, status=outcome.status_ar)
            )
        self.pack_line.setText(
            t(
                "shell.tax.pack_line",
                pack=outcome.pack,
                source=outcome.source.title_ar or outcome.source.source_id,
                review=(
                    t("shell.tax.pack_reviewed")
                    if outcome.pack_approved
                    else t("shell.tax.pack_unreviewed")
                ),
            )
        )
        self.legal.setText(outcome.citation or "")
        notes = list(outcome.notes_ar)
        if not outcome.computed:
            notes.insert(0, t("shell.tax.not_computed_hint"))
        self.notes.setText("\n".join(note for note in notes if note))
        self.computed.emit(outcome)

    @property
    def outcome(self) -> TaxOutcome | None:
        """آخر حساب اتعرض، أو `None` قبل أول حساب."""
        return self._outcome

    # ----------------------------------------------------------------- export

    def choose_export(self, suffix: str) -> Path | None:
        """اسأل عن مكان الملف، واكتب التقرير لو اختار."""
        path, _filter = QFileDialog.getSaveFileName(
            self, t("shell.tax.export_word"), f"tax-computation{suffix}", f"*{suffix}"
        )
        if not path:
            return None
        return self.export(Path(path))

    def export(self, path: str | Path) -> Path | None:
        """اكتب التقرير في `path` بنفس المسار اللي الزرار بيستخدمه."""
        outcome = self._outcome
        if outcome is None:
            self.notes.setText(t("shell.tax.export_empty"))
            return None
        chosen = self._case.case_id if self._case is not None else ""
        if chosen != outcome.case_id:
            # البند اللي في القايمة مش البند اللي الرقم اتحسب منه: التقرير ده
            # هيكتب نتيجة بند على مدخلات بند تاني، وده أسوأ من مفيش تقرير.
            self.notes.setText(t("shell.tax.export_stale_case"))
            return None
        target = Path(path)
        try:
            written = write_tax_report(
                outcome,
                dict(self._outcome_inputs or self.inputs()),
                out=target,
                root=self._report_root(),
            )
        except (OSError, ValueError) as error:
            self.notes.setText(t("shell.tax.export_failed", reason=error))
            return None
        self.notes.setText(t("shell.tax.export_done", path=ltr(str(written.path))))
        return written.path

    def _report_root(self) -> Path:
        """جذر الشجرة اللي التقرير بياخد منه نسخة المستند."""
        if self._root is not None:
            return Path(self._root)
        from omni.core.frozen import resource_root  # noqa: PLC0415 - بيتحمّل عند التصدير

        return resource_root()

    @property
    def rows(self) -> list[dict[str, str]]:
        """الصفوف اللي على الجدول — للاختبار، مش للشاشة."""
        return [] if self._outcome is None else [self._outcome.row()]
