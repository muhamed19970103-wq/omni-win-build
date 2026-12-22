"""شاشة المراجعة: طابور حقيقي، وكل قرار له سبب ومكتوب في سجل.

الطابور هو كل بند محتاج عين بشر، من `omni.ui.review.review_queue`: قيد غير مرحّل،
خلية ناقصة، تاريخ خارج الفترة، مبلغ شاذ، وتكرار محتمل. كل بند بيقول سببه، والفلتر
بيقسّم الطابور بالأسباب. الشاشة ما بتخمّنش ثقة ولا بتقترح قيمة: بتعرض الصف والعمود
والسبب، وتطلب من المراجع قرارًا وسببًا، وتكتب الاتنين في سجل.

قرار بلا سبب مرفوض: سجل بيقول «رُفض» بلا سبب مش بيثبت حاجة، والقرار اللي مش
مثبت ما ينفعش يُبنى عليه تقرير.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.format.numbers import number_text
from omni.ui.components.base import TokenWidget
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.fields import Field
from omni.ui.review import (
    OUTLIER_MULTIPLE,
    REASONS,
    ReviewItem,
    outlier_rules,
    review_queue,
)

__all__ = ["ReviewDecision", "ReviewScreen"]

#: طول أقل سبب مقبول؛ سطر من كلمة واحدة لا يشرح قرارًا.
MIN_REASON_LENGTH = 4


@dataclass(frozen=True, slots=True)
class ReviewDecision:
    """قرار واحد: أي بند، ماذا كان، ولماذا، ومتى."""

    row: int
    column: str
    reason: str
    accepted: bool
    decided_at: str

    def line(self) -> str:
        """سطر السجل كما يُقرأ في الشاشة."""
        verdict = t("shell.review.accepted") if self.accepted else t("shell.review.rejected")
        return t(
            "shell.review.decision_line",
            verdict=verdict,
            row=f"{self.row + 1:,}",
            column=self.column,
            reason=self.reason,
        )


class ReviewScreen(TokenWidget):
    """طابور المراجعة: بند واحد في المرة، بسبب مكتوب."""

    #: الصف، العمود، هل قُبل. يُبَث حتى تتبع النسخة الأخرى من الطابور نفس القرار.
    decision_made = Signal(int, str, bool)
    #: رسالة للمستخدم لما القرار مايتمّش: الشاشة بتقول السبب بصوت مسموع،
    #: مش بتسيب الزرار يبان ميت.
    refused = Signal(str)
    #: طلب الانتقال لشاشة الفحص: الطابور الفاضي بيقول منين البنود بتيجي.
    open_assurance = Signal()

    def __init__(self, model: Any = None, theme_name: str = "light", parent: Any = None) -> None:
        """شاشة فارغة تقول إنها تنتظر جدولًا، ثم تُملأ بـ`set_model`."""
        super().__init__(theme_name, parent)
        self.setObjectName("reviewScreen")
        self._theme = theme_name
        self._model = model
        self._items: list[ReviewItem] = []
        self._queue: list[tuple[int, str, str]] = []
        self._log: list[ReviewDecision] = []
        self._period: tuple[Any, Any] | None = None
        self._multiple = OUTLIER_MULTIPLE

        self._card = Card(t("shell.review.title"), theme_name, self, stretch=False)
        self._summary = QLabel(t("shell.review.empty"), self._card)
        self._summary.setObjectName("CardSub")
        self._table = DataTable(
            columns=[
                Column("row", t("shell.review.columns.row"), kind="number", decimals=0),
                Column("column", t("shell.review.columns.column"), kind="text", align="start"),
                Column(
                    "why", t("shell.review.columns.why"), kind="text", align="start", prose=True
                ),
            ],
            rows=[],
            mode=theme_name,
            page_size=50,
            parent=self._card,
            label=t("shell.review.title"),
        )
        self._filter = QComboBox(self._card)
        self._filter.setObjectName("SearchBox")
        # الفلتر بيعرض «كل الأسباب» من أول لحظة: كومبو فاضي مالوش اسم مقروء
        # وقارئ الشاشة بيقف عليه، وكمان المستخدم مش بيلاقي حاجة يختارها.
        self._filter.setAccessibleName(t("shell.review.reasons.all"))
        self._filter.addItem(t("shell.review.reasons.all"), "all")
        self._filter.currentIndexChanged.connect(lambda _index: self._rebuild_table())
        self._threshold = QLabel("", self._card)
        self._threshold.setObjectName("CardSub")
        self._threshold.setWordWrap(True)
        self._reason = Field(
            t("shell.review.reason"), t("shell.review.reason_placeholder"), theme_name, self._card
        )
        self._accept = Button(t("shell.review.accept"), "primary", parent=self._card)
        self._reject = Button(t("shell.review.reject"), "danger", parent=self._card)
        buttons = QWidget(self._card)
        self._buttons_row_widget = buttons
        buttons_row = QHBoxLayout(buttons)
        buttons_row.setContentsMargins(0, 0, 0, 0)
        buttons_row.setSpacing(self.tokens.space["sm"])
        # في واجهة من اليمين للشمال، الأساسي (قبول) أقصى اليمين والثانوي على شماله.
        buttons_row.addWidget(self._reject)
        buttons_row.addWidget(self._accept)
        buttons_row.addStretch(1)
        self._build_log_label()
        self._build_screen_layout()
        self._build_empty_block()
        self._card.add(self._summary)
        self._card.add(self._filter)
        self._card.add(self._threshold)
        self._threshold_index = self._card.body.indexOf(self._threshold)
        self._card.add(self._table)
        self._mount_empty_block()
        self._card.add(self._reason)
        self._card.add(buttons)
        self._card.add(self._log_label)
        self._wire_decisions()
        if model is not None:
            self.set_model(model)

    # -- ما تعرضه الشاشة، للاختبار وللقراءة -------------------------------

    def queue(self) -> list[tuple[int, str, str]]:
        """الباقي في الطابور: الصف، العمود، السبب."""
        return list(self._queue)

    def log(self) -> list[ReviewDecision]:
        """القرارات المتخذة، بالترتيب."""
        return list(self._log)

    def summary(self) -> str:
        """سطر الحصيلة: كم بندًا في الطابور وكم قرارًا اتاخد."""
        return self._summary.text()

    # -- العمل ------------------------------------------------------------

    def has_source(self) -> bool:
        """هل شاشة المراجعة مربوطة بجدول مفتوح."""
        return self._model is not None

    def set_model(
        self,
        model: Any,
        period: tuple[Any, Any] | None = None,
        multiple: float = OUTLIER_MULTIPLE,
    ) -> int:
        """أعد بناء الطابور من الجدول، وأرجع عدد بنوده."""
        self._model = model
        self._period = period
        self._multiple = multiple
        self._items = [] if model is None else review_queue(model, period=period, multiple=multiple)
        self._queue = [(item.row, item.column, item.why) for item in self._items]
        self._fill_filter()
        self._show_thresholds()
        self._rebuild_table()
        self._show_queue_state()
        self._refresh_summary()
        return len(self._items)

    def _reason_label(self, code: str) -> str:
        """اسم السبب كما يُقرأ على الشاشة."""
        return t(f"shell.review.reasons.{code}")

    def _fill_filter(self) -> None:
        """فلتر الأسباب: كل الأسباب، ثم كل سبب موجود بعدده، والمش موجود ما يظهرش."""
        self._filter.blockSignals(True)
        self._filter.clear()
        self._filter.addItem(t("shell.review.reasons.all"), "all")
        for code in REASONS:
            count = sum(1 for item in self._items if item.code == code)
            if not count:
                continue
            self._filter.addItem(f"{self._reason_label(code)} ({count})", code)
        self._filter.setCurrentIndex(0)
        self._filter.blockSignals(False)

    def _show_thresholds(self) -> None:
        """حد الشذوذ كما حُسب: المتوسط والحد والمعامل، على الشاشة لا في الكود."""
        rules = [] if self._model is None else outlier_rules(self._model, self._multiple)
        if not rules:
            self._threshold.setText(t("shell.review.threshold.none"))
            return
        self._threshold.setText(
            " · ".join(
                t(
                    "shell.review.threshold",
                    column=rule.column,
                    mean=number_text(rule.mean, "money"),
                    limit=number_text(rule.limit, "money"),
                    multiple=f"{rule.multiple:g}",
                )
                for rule in rules
            )
        )

    def _visible_items(self) -> list[ReviewItem]:
        """البنود اللي الفلتر الحالي بيسمح بعرضها."""
        chosen = self._filter.currentData() if self._filter.count() else "all"
        if chosen in (None, "all"):
            return list(self._items)
        return [item for item in self._items if item.code == chosen]

    def _build_log_label(self) -> None:
        """سطر القرارات المسجّلة، تحت الزرارين."""
        self._log_label = QLabel("", self._card)
        self._log_label.setObjectName("CardSub")
        self._log_label.setWordWrap(True)

    def _wire_decisions(self) -> None:
        """زرارَي القرار: قبول ورفض، وكل واحد بيسجّل سبب الحقل اللي مكتوب."""
        self._accept.clicked.connect(lambda: self.decide(True, self._reason.edit.text()))
        self._reject.clicked.connect(lambda: self.decide(False, self._reason.edit.text()))

    def _build_screen_layout(self) -> None:
        """كارت واحد على الشاشة، وفراغ بعده بيمتص الزيادة لما الطابور فاضي."""
        layout = QVBoxLayout(self)
        pad = self.tokens.space["md"]
        layout.setContentsMargins(pad, pad, pad, pad)
        # فراغ فوق الكارت وفراغ تحته: الكارت الفاضي بيتوسّط الشاشة بدل ما يقف
        # فوق ويسيب نص الشاشة فاضي. لما تبقى فيه بنود، الفراغين بيتصفّروا.
        layout.addStretch(0)
        layout.addWidget(self._card)
        layout.addStretch(0)
        self._screen_layout = layout

    def _build_empty_block(self) -> None:
        """بلوك الطابور الفاضي: عنوان، سطر بيقول منين البنود بتيجي، وطريق للفحص.

        الشاشة الفاضية كانت بتسيب رأس جدول وسطر صغير في النص فوق فراغ كبير،
        والقارئ ما كانش يعرف هل الشاشة بايظة ولا مستنية منه حاجة.
        """
        self._empty = QWidget(self._card)
        empty_column = QVBoxLayout(self._empty)
        self._empty_column = empty_column
        empty_column.setContentsMargins(0, 0, 0, 0)
        empty_column.setSpacing(self.tokens.space["sm"])
        self._empty_title = QLabel(t("shell.review.empty_title"), self._empty)
        self._empty_title.setObjectName("DialogHeading")
        self._empty_body = QLabel(t("shell.review.empty_body"), self._empty)
        self._empty_body.setObjectName("CardSub")
        self._empty_body.setWordWrap(True)
        self._empty_action = Button(t("shell.review.empty_action"), "secondary", parent=self._empty)
        self._empty_action.clicked.connect(self.open_assurance.emit)
        self._empty_buttons = QWidget(self._empty)
        empty_buttons_row = QHBoxLayout(self._empty_buttons)
        empty_buttons_row.setContentsMargins(0, 0, 0, 0)
        empty_buttons_row.addWidget(self._empty_action)
        empty_buttons_row.addStretch(1)
        empty_column.addStretch(1)
        empty_column.addWidget(self._empty_title)
        empty_column.addWidget(self._empty_body)
        # سطر الحد بيتحط هنا (فوق الزرار) لما الطابور فاضي، فيبقى البلوك تركيبة
        # واحدة بدل ما يبقى سطر سايب فوق وفراغ بعده.
        self._empty_column.addWidget(self._empty_buttons)
        empty_column.addStretch(1)

    def _mount_empty_block(self) -> None:
        """ركّب بلوك الطابور الفاضي بعد الجدول، واضبط الحالة الظاهرة.

        الترتيب مقصود: البلوك تحت سطر الحصيلة، عشان العنوان وسطره يفضلوا فوق
        على طول مهما كانت الحالة.
        """
        self._card.add(self._empty)
        self._show_queue_state()

    def _show_queue_state(self) -> None:
        """الجدول وأدوات القرار لما فيه بنود، وبلوك الشرح لما الطابور فاضي.

        الحالة بتتقرا من ``self._queue`` نفسها، مش من رقم بيتعدّي من برّه، فالجدول
        الفاضي وبلوك الشرح ما يقدروش يظهروا مع بعض ولا يغيبوا الاتنين.
        """
        has_items = bool(self._queue)
        for widget in (self._filter, self._table, self._reason, self._buttons_row_widget):
            widget.setVisible(has_items)
        self._empty.setVisible(not has_items)
        # سطر الحد بيبدأ بـ«amount» اللاتيني، فQt بيحاذيه شمال لوحده ويبان
        # برّه عمود النص العربي. المحاذاة بتتفرض مع اتجاه الشاشة.
        rtl = self.layoutDirection() == Qt.LayoutDirection.RightToLeft
        self._threshold.setAlignment(
            (Qt.AlignmentFlag.AlignRight if rtl else Qt.AlignmentFlag.AlignLeft)
            | Qt.AlignmentFlag.AlignVCenter
        )
        # سطر الحد ملك الشاشة في الحالتين: مع البنود بيقف فوق الجدول، وفي الطابور
        # الفاضي بيدخل جوه البلوك فوق الزرار — تركيبة واحدة، ومفيش سطر سايب لوحده.
        if has_items:
            if self._threshold.parent() is not self._card:
                self._card.body.insertWidget(self._threshold_index, self._threshold)
                self._threshold.show()
        else:
            if self._threshold.parent() is not self._empty:
                self._empty_column.insertWidget(2, self._threshold)
            # سطر الحد بلا معنى لما مفيش أعمدة مبالغ: بيتشال بدل ما يبان فاضي.
            self._threshold.setVisible(bool(self._threshold.text().strip()))
        # الكارت بيتمدد مع البنود، وبيقف على قد محتواه لما الطابور فاضي.
        self._screen_layout.setStretch(0, 0 if has_items else 1)
        self._screen_layout.setStretch(1, 1 if has_items else 0)
        self._screen_layout.setStretch(2, 0 if has_items else 1)

    def _rebuild_table(self) -> None:
        """ارسم البنود الظاهرة تحت الفلتر الحالي."""
        rows = self._visible_items()
        self._table.set_rows(
            [
                {
                    "index": position,
                    "row": item.row + 1,
                    "column": item.column,
                    "why": self._why_text(item),
                }
                for position, item in enumerate(rows, start=1)
            ]
        )

    def _why_text(self, item: ReviewItem) -> str:
        """السبب مكتوب مرة واحدة.

        كل سبب بيكتب اسمه في أول جملته («مبلغ شاذ: 125,000.00 والحد…»)،
        فلما الشاشة كانت بتحطّ اسم السبب قبله كانت الجملة تبدأ بنفس الكلمتين
        مرتين. الاسم بيتحطّ بس لو الجملة مش بادئة بيه.
        """
        label = self._reason_label(item.code)
        why = item.why.strip()
        if not label or why.startswith(label):
            return why
        # بعض الأسباب بتكتب نفس العنوان بصيغة تانية («قيد غير مرحّل» و«غير
        # مرحّل: …»)، فبدل ما الكلمتين يتكرروا بنشيل الجزء اللي اتقال.
        head, _, rest = why.partition(":")
        head = head.strip()
        if rest and head and (head in label or label in head):
            return f"{label} — {rest.strip()}"
        return f"{label} — {why}"

    def restore(self, decisions: list[ReviewDecision]) -> int:
        """Put decisions a saved project holds back into the log they came from.

        They come back as records, in the order they were made, so the reader
        keeps the reasons they wrote; the queue is untouched, because the rows
        themselves were already decided.
        """
        restored = [
            decision
            for decision in decisions
            if (decision.row, decision.column, decision.reason, decision.accepted)
            not in {(entry.row, entry.column, entry.reason, entry.accepted) for entry in self._log}
        ]
        self._log.extend(restored)
        self._log_label.setText(" · ".join(entry.line() for entry in self._log[-3:]))
        self._refresh_summary()
        return len(restored)

    def show_saved(self, lines: list[str]) -> int:
        """Put saved decisions on screen as text, with no row behind them.

        A project opened against a data file that has changed still has its
        decisions, and the reader still has to see them; what they must not get
        is a decision attached to a row that may be a different row now.
        """
        self._log_label.setText(" · ".join(lines[-3:]) if lines else "")
        self._saved_lines = list(lines)
        self._summary.setText(t("shell.project.saved_decisions", count=len(lines)))
        return len(lines)

    def saved_lines(self) -> list[str]:
        """The saved decisions on screen, if a project was opened read-only."""
        return list(getattr(self, "_saved_lines", []))

    def items(self) -> list[ReviewItem]:
        """الطابور كامل، بأسسبابه."""
        return list(self._items)

    def last_decided_row(self) -> int:
        """رقم آخر صف اتقرر عليه (رقم المستخدم، يبدأ من 1)، أو صفر لو مفيش قرار."""
        if not self._log:
            return 0
        return int(self._log[-1].row) + 1

    def reason_text(self) -> str:
        """السبب المكتوب في الحقل الآن."""
        return str(self._reason.edit.text())

    def decide(self, accepted: bool, reason: str) -> bool:
        """سجّل قرارًا على البند المختار، ولو مفيش اختيار قول للمستخدم يختار.

        التلات رفض كلهم بيقولوا سببهم: طابور فاضي، ولا صف مختار، ولا سبب
        مكتوب. قبل كده كان الصف بيتاخد تلقائي (أول صف) لو مفيش اختيار،
        والحقل الفاضي كان بيكتب سطر صغير — فمحمد داس «قبول» والطابور مااتغيّرش
        والشاشة مااتحركتش، وده اللي خلّى الزرار يبان ميت.
        """
        cleaned = reason.strip()
        visible = self._visible_items()
        if not visible:
            message = t("shell.review.queue_empty")
            self._summary.setText(message)
            self.refused.emit(message)
            return False
        index = self._table.view.currentIndex().row()
        if index < 0 or index >= len(visible):
            message = t("shell.review.pick_row")
            self._summary.setText(message)
            self.refused.emit(message)
            self._table.view.setFocus()
            return False
        # القبول مش محتاج سبب: المحاسب بيقبل ٨ صفوف من ٨، وإجباره يكتب سبب
        # لكل قبول هو نفس الاحتكاك اللي خلّى الزرار يبان ميت. الرفض لازم سبب
        # لأنه قرار له أثر لازم يتوثّق. السبب لو مكتوب بيتسجّل مع القرار.
        if not accepted and (not cleaned or len(cleaned) < MIN_REASON_LENGTH):
            message = t("shell.review.reject_reason_required")
            self._summary.setText(message)
            self.refused.emit(message)
            self._reason.edit.setFocus()
            return False
        chosen = visible[index]
        row, column = chosen.row, chosen.column
        self._items = [item for item in self._items if item is not chosen]
        self._queue = [(item.row, item.column, item.why) for item in self._items]
        self._fill_filter()
        self._rebuild_table()
        self._show_queue_state()
        self._log.append(
            ReviewDecision(
                row=row,
                column=column,
                reason=cleaned or t("shell.review.accepted"),
                accepted=accepted,
                decided_at=datetime.now(UTC).isoformat(timespec="seconds"),
            )
        )
        self.decision_made.emit(row, column, accepted)
        self._reason.edit.clear()
        self._log_label.setText(" · ".join(decision.line() for decision in self._log[-3:]))
        self._refresh_summary()
        return True

    def _refresh_summary(self) -> None:
        """اكتب عدد الباقي وعدد القرارات، ومقسمًا بالأسباب."""
        counts = " · ".join(
            f"{self._reason_label(code)} {sum(1 for item in self._items if item.code == code)}"
            for code in REASONS
            if any(item.code == code for item in self._items)
        )
        # العدّاد بيقول اسمه بصيغته: «بند واحد» · «بندان» · «3 بنود» · «11 بندًا».
        line = t(
            "shell.review.summary",
            queue=count_of(len(self._items), "shell.review.queue", latin=True),
            decisions=count_of(len(self._log), "shell.review.decisions", latin=True),
        )
        self._summary.setText(f"{line} · {counts}" if counts else line)
