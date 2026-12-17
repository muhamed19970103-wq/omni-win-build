"""تبويب «المحرّكات»: محركات كانت مبنية وبلا طريق من الشاشة.

كل قسم بيقول اسمه بالعربي، ومحتاجه إيه من الجدول، ونتيجته على الجدول المفتوح
فعلًا. اللي مش موصول بيظهر كارت حالة بيقول الحقيقة — مفيش زرار بيفتح فراغ.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omni.engines import ADAPTERS, EngineError, EngineResult, run
from omni.engines.adapters import status_cards
from omni.engines.bank_route import read_statement_file, reconcile
from omni.ui.components.cards import Card
from omni.ui.tokens import load_tokens

#: علامات اتجاه ومسافات بتتكتب في نص الجدول للعرض بس. المحرك لازم يشوف الرقم
#: نضيف: «‎1,500.00» مش float، فأي محرك كان هيرفض جدول فيه أرقام معروضة.
_INVISIBLE = dict.fromkeys(
    map(ord, "\u200e\u200f\u061c\u202a\u202b\u202c\u2066\u2067\u2068\u2069"), None
)


def as_number(text: str) -> Any:
    """النص المعروض كرقم لو ينفع، وإلا النص زي ما هو."""
    cleaned = text.translate(_INVISIBLE).replace("\xa0", " ").strip().replace(",", "")
    # Decimal مش float: محركات الحساب بترفض الـfloat عشان الأرقام تفضل مضبوطة.
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return text


def shown(value: Any) -> str:
    """الرقم كما يتعرض: خانتين للكسور، والعدد الصحيح بلا كسور.

    العرض بس — التصدير بيحتفظ بالدقة الكاملة اللي المحرك طلعها.
    """
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)
    if number == number.to_integral_value():
        return f"{number:,.0f}"
    return f"{number:,.2f}"


#: كام صف نقراه من الجدول المفتوح للمحرك. المحرك بيشتغل على عيّنة مقروءة،
#: والصفوف اللي بعد كده مش محتاجة تتحمّل عشان رقم يطلع.
SAMPLE_ROWS = 500

#: أقل ارتفاع لجدول النتيجة — أقل من كده آخر صف بيتقص.
RESULT_MINIMUM_HEIGHT = 264


class EnginesPanel(QWidget):
    """محركات تحليلية على الجدول المفتوح، وكروت حالة للباقي."""

    def __init__(  # noqa: PLR0915 - التبويب بيبني أجزاءه في مكان واحد
        self, model: Any, theme_name: str = "light", parent: QWidget | None = None
    ) -> None:
        """يبني التبويب: اختيار المحرك، نتيجة، وكروت الحالة."""
        super().__init__(parent)
        self.setObjectName("enginesPanel")
        self._model = model
        self._tokens = load_tokens(theme_name)
        self._result: EngineResult | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(
            self._tokens.space["lg"],
            self._tokens.space["lg"],
            self._tokens.space["lg"],
            self._tokens.space["lg"],
        )
        outer.setSpacing(self._tokens.space["md"])

        heading = QLabel("المحرّكات", self)
        heading.setObjectName("type-headline")
        outer.addWidget(heading)

        self.card = Card("محرك على الجدول المفتوح", theme_name, header=True, stretch=True)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(self._tokens.space["sm"])
        self.picker = QComboBox(self.card)
        for key, entry in ADAPTERS.items():
            self.picker.addItem(f"{entry.title} — {entry.pack}", key)
        self.picker.currentIndexChanged.connect(self._show_needs)
        row.addWidget(self.picker, 1)
        self.run_button = QPushButton("شغّل", self.card)
        self.run_button.setObjectName("runEngine")
        self.run_button.clicked.connect(self.run_selected)
        row.addWidget(self.run_button)
        self.export_button = QPushButton("صدّر النتيجة", self.card)
        self.export_button.setObjectName("exportEngineResult")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_result)
        row.addWidget(self.export_button)
        holder = QWidget(self.card)
        holder.setLayout(row)
        self.card.add(holder)

        self.needs = QLabel("", self.card)
        self.needs.setObjectName("muted")
        self.card.add(self.needs)
        self.notes = QLabel("", self.card)
        self.notes.setObjectName("muted")
        self.notes.setWordWrap(True)
        self.card.add(self.notes)
        self.table = QTableWidget(0, 0, self.card)
        self.table.setObjectName("engineResults")
        self.table.verticalHeader().setVisible(False)
        self.table.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # نتيجة من ٦ صفوف كانت بتتقص عند آخر صف في نافذة 1366×768: الجدول
        # بياخد ارتفاعه من الكارت، والكارت بياخده من المساحة الفاضلة.
        self.table.setMinimumHeight(RESULT_MINIMUM_HEIGHT)
        self.card.add(self.table)
        outer.addWidget(self.card, 1)

        self.bank_card = Card("كشف بنك", theme_name, header=True, stretch=False)
        bank_row = QHBoxLayout()
        bank_row.setContentsMargins(0, 0, 0, 0)
        bank_row.setSpacing(self._tokens.space["sm"])
        self.bank_button = QPushButton("حمّل كشف", self.bank_card)
        self.bank_button.setObjectName("loadStatement")
        self.bank_button.clicked.connect(self.load_statement)
        bank_row.addWidget(self.bank_button)
        self.bank_notes = QLabel(
            "MT940 · CAMT.053 · OFX — بيطابق حركات الكشف على الجدول المفتوح بالمبلغ والتاريخ.",
            self.bank_card,
        )
        self.bank_notes.setObjectName("muted")
        self.bank_notes.setWordWrap(True)
        bank_row.addWidget(self.bank_notes, 1)
        bank_holder = QWidget(self.bank_card)
        bank_holder.setLayout(bank_row)
        self.bank_card.add(bank_holder)
        outer.addWidget(self.bank_card, 0)

        self.cards_card = Card("مش موصول للواجهة", theme_name, header=True, stretch=False)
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
        model = self._model
        limit = min(model.rowCount(), SAMPLE_ROWS)
        positions = self._positions()
        rows: list[list[Any]] = []
        for row in range(limit):
            values: list[Any] = []
            for column in positions:
                value = model.data(model.index(row, column), Qt.ItemDataRole.DisplayRole)
                text = "" if value is None else str(value)
                values.append(as_number(text))
            rows.append(values)
        return rows

    # --- العرض ----------------------------------------------------------
    def _show_needs(self) -> None:
        key = self.picker.currentData()
        entry = ADAPTERS.get(str(key))
        self.needs.setText(f"محتاجه: {entry.needs}" if entry is not None else "")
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
            result = run(key, self._columns(), self._rows())
        except EngineError as error:
            self._result = None
            self.export_button.setEnabled(False)
            self.table.setRowCount(0)
            self.table.setColumnCount(0)
            self.notes.setText(f"مش قادر يشتغل: {error}")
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
                self, "اختار كشف البنك", "", "كشوف (*.sta *.txt *.xml *.ofx);;كل الملفات (*)"
            )
            if not chosen:
                return None
            target = chosen
        try:
            transactions = read_statement_file(target)
            result = reconcile(self._rows(), transactions)
        except EngineError as error:
            self.notes.setText(f"مش قادر يشتغل: {error}")
            self.bank_notes.setText(str(error))
            return None
        self._result = result
        self.export_button.setEnabled(True)
        self._fill(result)
        self.bank_notes.setText(result.notes[0])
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
        self.notes.setText(" · ".join(result.notes))

    def export_result(self, path: str | None = None) -> Path | None:
        """صدّر النتيجة كـCSV بجوار المشروع."""
        if self._result is None:
            return None
        target = path
        if target is None:
            chosen, _ = QFileDialog.getSaveFileName(
                self, "صدّر النتيجة", "نتيجة-المحرك.csv", "CSV (*.csv)"
            )
            if not chosen:
                return None
            target = chosen
        destination = Path(target)
        lines = [",".join(self._result.columns)]
        lines.extend(",".join(f'"{value}"' for value in row) for row in self._result.rows)
        destination.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
        return destination
