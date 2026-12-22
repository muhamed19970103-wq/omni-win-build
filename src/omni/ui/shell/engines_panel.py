"""تبويب «المحرّكات»: محركات كانت مبنية وبلا طريق من الشاشة.

كل قسم بيقول اسمه بالعربي، ومحتاجه إيه من الجدول، ونتيجته على الجدول المفتوح
فعلًا. اللي مش موصول بيظهر كارت حالة بيقول الحقيقة — مفيش زرار بيفتح فراغ.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.engines import ADAPTERS, EngineError, EngineResult, run_engine
from omni.engines.adapters import status_cards
from omni.engines.bank_route import read_statement_transactions, reconcile_statement
from omni.ui.components.cards import Card
from omni.ui.components.numbers import format_amount, format_number
from omni.ui.tokens import load_tokens

#: علامات اتجاه ومسافات بتتكتب في نص الجدول للعرض بس. المحرك لازم يشوف الرقم
#: نضيف: «‎1,500.00» مش float، فأي محرك كان هيرفض جدول فيه أرقام معروضة.
#: بالنقط الرقمية مش كنص: النص كان بيحط محارف عربية-الشكل في ملف شاشة،
#: وقاعدة i18n بتمنع أي نص عربي بره الكتالوج.
_INVISIBLE = dict.fromkeys(
    (0x200E, 0x200F, 0x061C, 0x202A, 0x202B, 0x202C, 0x2066, 0x2067, 0x2068, 0x2069), None
)


def as_number(text: str) -> Any:
    """النص المعروض كرقم لو ينفع، وإلا النص زي ما هو."""
    cleaned = text.translate(_INVISIBLE).replace("\xa0", " ").strip().replace(",", "")
    # Decimal مش float: محركات الحساب بترفض الـfloat عشان الأرقام تفضل مضبوطة.
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return text


def cell_value(model: Any, row: int, column: int) -> Any:
    """قيمة الخلية قبل التنسيق: الرقم زي ما هو في الملف، مش نص العرض.

    `raw_value` بترجّع القيمة الأصلية من الصفحة المقروءة. لو الموديل مش بيعرضها،
    بنرجع لنص العرض — وبعدها `as_number` هي اللي بتحوّل النص الرقمي.
    """
    raw = model.raw_value(row, column) if hasattr(model, "raw_value") else None
    if raw is None:
        fallback = model.data(model.index(row, column), Qt.ItemDataRole.DisplayRole)
        return as_number("" if fallback is None else str(fallback))
    if isinstance(raw, (bool, Decimal)):
        return raw
    if isinstance(raw, (int, float)):
        # float بيتقري من أقصر صورة عشرية ليه: 0.0049 تفضل 0.0049.
        return Decimal(repr(raw))
    if isinstance(raw, str):
        return as_number(raw)
    return raw


def shown(value: Any) -> str:
    """الرقم كما يتعرض: خانتين للكسور، والعدد الصحيح بلا كسور.

    العرض بس — التصدير بيحتفظ بالدقة الكاملة اللي المحرك طلعها.
    """
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)
    if number == number.to_integral_value():
        return format_number(number)
    return format_amount(number)


#: فوق العدد ده من الصفوف، المحرك بيشتغل على أول كام صف — والإجابة بتقول كده
#: على الشاشة صريح (كام صف من إجمالي كام). تحته، المحرك بياخد الجدول كله:
#: مجموع محسوب على جزء من الجدول من غير ما المستخدم يعرف مرفوض في مراجعة حسابية.
FULL_ROWS = 20_000

#: أقل ارتفاع لجدول النتيجة — أقل من كده آخر صف بيتقص.
RESULT_MINIMUM_HEIGHT = 264

#: أقل ارتفاع مرئي لجدول النتيجة. الجدول جوّه منطقة تمرير، فآخر صف بيوصل له
#: المستخدم بالتمرير، والتاب مش بيفرض ٢٦٤ بكسل على ارتفاع النافذة كلها.
# ارتفاع نتائج المحرّك: رأس + صفوف ظاهرة، والباقي بيتحرّك جوه الجدول.
# الرقم القديم ١٣٢px كان بيطلّع الصفحة فوق مساحة التاب على ١٠٢٤×٧٦٨.
RESULT_VISIBLE_HEIGHT = 72


class EnginesPanel(QWidget):
    """محركات تحليلية على الجدول المفتوح، وكروت حالة للباقي."""

    #: ليه الزرار ماعملش حاجة: مفيش نتيجة بعد، أو مفيش جدول مفتوح.
    refused = Signal(str)

    def __init__(  # noqa: PLR0915 - التبويب بيبني أجزاءه في مكان واحد
        self, model: Any, theme_name: str = "light", parent: QWidget | None = None
    ) -> None:
        """يبني التبويب: اختيار المحرك، نتيجة، وكروت الحالة."""
        super().__init__(parent)
        self.setObjectName("enginesPanel")
        self._model = model
        self._tokens = load_tokens(theme_name)
        self._result: EngineResult | None = None
        self._total_rows = 0

        outer = QVBoxLayout(self)
        # الهوامش الرأسية أصغر من الأفقية، زي باقي الشاشات: ١٦px فوق وتحت كانوا
        # بيدفعوا الصفحة فوق مساحة التاب على ١٠٢٤×٧٦٨.
        outer.setContentsMargins(
            self._tokens.space["lg"],
            self._tokens.space["sm"],
            self._tokens.space["lg"],
            self._tokens.space["sm"],
        )
        outer.setSpacing(self._tokens.space["md"])

        heading = QLabel(t("shell.engines.title"), self)
        heading.setObjectName("type-headline")
        outer.addWidget(heading)

        self.card = Card(t("shell.engines.card"), theme_name, header=True, stretch=True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(self._tokens.space["sm"])
        self.picker = QComboBox(self.card)
        for key, entry in ADAPTERS.items():
            self.picker.addItem(f"{entry.title} — {entry.pack}", key)
        self.picker.currentIndexChanged.connect(self._show_needs)
        row.addWidget(self.picker, 1)
        self.run_button = QPushButton(t("shell.engines.run"), self.card)
        self.run_button.setObjectName("runEngine")
        self.run_button.clicked.connect(self.run_selected)
        row.addWidget(self.run_button)
        self.export_button = QPushButton(t("shell.engines.export"), self.card)
        self.export_button.setObjectName("exportEngineResult")
        self.export_button.setEnabled(False)
        # الزرار بيبعت `checked: bool` مع الإشارة، والدالة بتاخد `path` أول
        # أرجومنت — فكانت بتاخد `False` كمسار وتفيض بـTypeError بدل ما تسأل
        # عن الملف. اللامبدا بتوصّل الزرار بدالة بلا أرجومنت.
        # اللامبدا مقصودة: رَفّ الدالة مباشرةً هو العيب نفسه.
        self.export_button.clicked.connect(lambda: self.export_result())  # noqa: PLW0108
        row.addWidget(self.export_button)
        holder = QWidget(self.card)
        holder.setLayout(row)
        self.card.add(holder)

        self.needs = QLabel("", self.card)
        self.needs.setObjectName("muted")
        # الرقم اللي في السطر ده («٨ نقاط على الأقل») جزء من وصف المحرك لنفسه،
        # مش رقم محسوب من الجدول: التصريح ده بيقول لمفتش الأرقام مصدره.
        self.needs.setProperty(
            "numberSource", "the chosen engine's own needs line, written by its adapter"
        )
        self.card.add(self.needs)
        self.notes = QLabel("", self.card)
        self.notes.setObjectName("muted")
        self.notes.setWordWrap(True)
        self.notes.setProperty(
            "numberSource", "the engine's own result note or its refusal, from the engine"
        )
        self.card.add(self.notes)
        self.table = QTableWidget(0, 0, self.card)
        self.table.setObjectName("engineResults")
        self.table.verticalHeader().setVisible(False)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # نتيجة من ٦ صفوف كانت بتتقص عند آخر صف في نافذة 1366×768: الجدول
        # بياخد ارتفاعه من الكارت، والكارت بياخده من المساحة الفاضلة.
        # الجدول جوّه منطقة تمرير: التاب ده أطول تاب في النافذة، ولما الجدول
        # نفسه كان بيفرض ٢٦٤ بكسل على التخطيط كان التاب بيرفع أدنى ارتفاع للنافذة
        # فوق الـ١٠٨٠ (٨٨ بكسل سكرول رأسي على شاشة 1920×1080). جوّه منطقة تمرير،
        # آخر صف لسه بيوصل له المستخدم بالتمرير، والنافذة مش بتكبر عشانه.
        self.table_scroll = QScrollArea(self.card)
        self.table_scroll.setWidgetResizable(True)
        self.table_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.table_scroll.setMinimumHeight(RESULT_VISIBLE_HEIGHT)
        self.table_scroll.setWidget(self.table)
        self.card.add(self.table_scroll)
        outer.addWidget(self.card, 1)

        self.bank_card = Card(t("shell.engines.bank_card"), theme_name, header=True, stretch=False)
        bank_row = QHBoxLayout()
        bank_row.setContentsMargins(0, 0, 0, 0)
        bank_row.setSpacing(self._tokens.space["sm"])
        self.bank_button = QPushButton(t("shell.engines.load_statement"), self.bank_card)
        self.bank_button.setObjectName("loadStatement")
        # نفس الحكاية: `checked` كان بيتقرا كمسار كشف، فالزرار يرمي بدل
        # ما يفتح حوار الملف.
        self.bank_button.clicked.connect(lambda: self.load_statement())  # noqa: PLW0108
        bank_row.addWidget(self.bank_button)
        self.bank_notes = QLabel(
            t("shell.engines.bank_note"),
            self.bank_card,
        )
        self.bank_notes.setObjectName("muted")
        self.bank_notes.setWordWrap(True)
        # أسماء صيغ الكشف (MT940 · CAMT.053 · OFX) من قارئ الكشوف، مش أرقام بيانات.
        self.bank_notes.setProperty(
            "numberSource", "the statement formats the bank reader accepts, from the reader"
        )
        bank_row.addWidget(self.bank_notes, 1)
        bank_holder = QWidget(self.bank_card)
        bank_holder.setLayout(bank_row)
        self.bank_card.add(bank_holder)
        outer.addWidget(self.bank_card, 0)

        self.cards_card = Card(t("shell.engines.not_wired"), theme_name, header=True, stretch=False)
        self.cards_label = QLabel("", self.cards_card)
        self.cards_label.setObjectName("muted")
        self.cards_label.setWordWrap(True)
        self.cards_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.cards_card.add(self.cards_label)
        outer.addWidget(self.cards_card, 0)
        self._show_cards()
        self._show_needs()

    # --- القراءة من الجدول المفتوح -------------------------------------
    def _positions(self) -> list[int]:
        """أعمدة البيانات الحقيقية — عمود رقم الصف مش بيانات."""
        model = self._model
        offset = int(getattr(model, "data_offset", 0))
        return list(range(offset, model.columnCount()))

    def _columns(self) -> list[str]:
        model = self._model
        return [
            str(model.headerData(position, Qt.Orientation.Horizontal))
            for position in self._positions()
        ]

    def _rows(self) -> list[list[Any]]:
        """صفوف الجدول للمحرك: القيمة الخام، والجدول كله لحد `FULL_ROWS`.

        القيمة بتتقرا من الموديل قبل التنسيق (`raw_value`). القراءة من
        `DisplayRole` كانت بتسلّم المحرك **الرقم بعد التقريب** بخانتين، فمجموع
        ألف صف كان بيطلع ناقص، و`0.123456` كان بيوصل `0.12`.
        """
        model = self._model
        total = int(model.rowCount())
        self._total_rows = total
        limit = min(total, FULL_ROWS)
        positions = self._positions()
        return [[cell_value(model, row, column) for column in positions] for row in range(limit)]

    def _sample_note(self) -> str:
        """سطر بيقول إن النتيجة على جزء من الجدول — فاضي لما المحرك ياخد الكل."""
        if self._total_rows <= FULL_ROWS:
            return ""
        return t(
            "shell.engines.sampled",
            used=f"{FULL_ROWS:,}",
            total=f"{self._total_rows:,}",
        )

    # --- العرض ----------------------------------------------------------
    def _show_needs(self) -> None:
        key = self.picker.currentData()
        entry = ADAPTERS.get(str(key))
        self.needs.setText(t("shell.engines.needs", needs=entry.needs) if entry is not None else "")
        self.notes.setText("")

    def _show_cards(self) -> None:
        lines: list[str] = []
        for card in status_cards():
            lines.append(f"• {card.title} — {card.notes[0] if card.notes else ''}")
        self.cards_label.setText("\n".join(lines))

    def run_selected(self) -> EngineResult | None:
        """شغّل المحرك المختار على الجدول المفتوح."""
        key = str(self.picker.currentData())
        self.notes.setText("")
        try:
            result = run_engine(key, self._columns(), self._rows())
        except EngineError as error:
            self._result = None
            self.export_button.setEnabled(False)
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            self.notes.setText(t("shell.engines.failed", error=error))
            return None
        self._result = result
        self.export_button.setEnabled(True)
        self._fill(result)
        return result

    def load_statement(self, path: str | None = None) -> EngineResult | None:
        """اقرا كشف بنك وطابقه على الجدول المفتوح."""
        target = path
        if target is None:
            chosen, _ = QFileDialog.getOpenFileName(
                self, t("shell.engines.choose_statement"), "", t("shell.engines.statement_filter")
            )
            if not chosen:
                return None
            target = chosen
        try:
            transactions = read_statement_transactions(target)
            result = reconcile_statement(self._rows(), transactions)
        except EngineError as error:
            self.notes.setText(t("shell.engines.failed", error=error))
            self.bank_notes.setText(str(error))
            return None
        self._result = result
        self.export_button.setEnabled(True)
        self._fill(result)
        sample = self._sample_note()
        self.bank_notes.setText(" · ".join(part for part in (sample, *result.notes) if part))
        return result

    def _fill(self, result: EngineResult) -> None:
        self.table.setColumnCount(len(result.columns))
        self.table.setHorizontalHeaderLabels(list(result.columns))
        self.table.setRowCount(len(result.rows))
        for row_index, values in enumerate(result.rows):
            for column_index, value in enumerate(values):
                self.table.setItem(row_index, column_index, QTableWidgetItem(shown(value)))
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        notes = list(result.notes)
        sample = self._sample_note()
        if sample:
            notes.insert(0, sample)
        self.notes.setText(" · ".join(notes))

    def export_result(self, path: str | None = None) -> Path | None:
        """صدّر النتيجة كـCSV بجوار المشروع."""
        if self._result is None:
            # زرار التصدير قبل أي تشغيل كان بيسكت تمامًا؛ بقى يقول السبب.
            self.refused.emit(t("shell.engines.needs_run"))
            return None
        target = path
        if target is None:
            chosen, _ = QFileDialog.getSaveFileName(
                self, t("shell.engines.export"), t("shell.engines.export_name"), "CSV (*.csv)"
            )
            if not chosen:
                return None
            target = chosen
        destination = Path(target)
        lines = [",".join(self._result.columns)]
        lines.extend(",".join(f'"{value}"' for value in row) for row in self._result.rows)
        sample = self._sample_note()
        if sample:
            # التحذير آخر صف بعد سطر فاضي: إكسل وأي أداة بتقرا CSV لازم تلاقي
            # العناوين في أول صف. الأول كان بيقعد قبلهم فيبوّظ الجدول كله.
            lines.append("")
            lines.append(f"# {sample}")
        destination.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
        return destination
