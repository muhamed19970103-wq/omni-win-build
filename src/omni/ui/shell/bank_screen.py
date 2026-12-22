"""شاشة كشف البنك: الأرقام اللي المراجع بيدور عليها فوق، والحركات تحت.

المراجع ما بيدورش على قايمة، بيدور على: كام بند في الكشف ملهوش مقابل، وكام بند
في الدفاتر ملهوش مقابل، والفرق كام. الأربع أرقام دول فوق، والجدول تحت.

وفيه حالة خطيرة الشاشة لازم تقولها بالصريح: الرصيد مش متطابق. `p19` كان بيوري
كشف مضروب على إنه مطابق؛ هنا العكس — الفرق بيتعرض بكام، ولو الملف مفيهوش رصيد
ختامي الشاشة بتقول «مفيش رصيد للمقارنة» بدل ما تسكت ويبقى شكلها تمام.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, cast

import polars as pl
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from omni.analysis.bank_statement import BankStatementReport, analyse_bank_statement
from omni.branding.catalog import t
from omni.branding.money import number_text
from omni.core.exceptions import OmniError
from omni.fiscal.bank import (
    BookLine,
    Reconciliation,
    parse_book_rows,
    parse_statement_rows,
    reconcile,
)
from omni.fiscal.money import as_decimal
from omni.format.reasons import arabic_reason
from omni.imports.statement import (
    STATEMENT_COLUMNS,
    STATEMENT_FIELDS,
    read_statement_table,
    statement_rows_from_blocks,
)
from omni.ingest import ingest
from omni.ui.components.base import TokenWidget
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.components.data_table import Column, DataTable
from omni.ui.components.kpi import Kpi, KpiStrip
from omni.ui.components.labels import rows_word
from omni.ui.jobs import TaskRunner

#: الأعمدة اللي بتتعرض في جدول الكشف، بترتيبها، بمفاتيح الكتالوج وبس.
#: المدين والدائن منفصلين — طريقة المراجعين.
_SHOWN: tuple[str, ...] = (
    "shell.bank.columns.date",
    "shell.bank.columns.reference",
    "shell.bank.columns.debit",
    "shell.bank.columns.credit",
    "shell.bank.columns.description",
    "shell.bank.columns.balance",
)

#: الأعمدة اللي بتتحسب فلوس: نفس مفاتيح `_SHOWN`، فمفيش مفتاح مكتوب مرتين.
_MONEY = frozenset(
    {
        "shell.bank.columns.debit",
        "shell.bank.columns.credit",
        "shell.bank.columns.balance",
    }
)


class BankScreen(TokenWidget):
    """كشف بنك كجدول، ومطابقة مع الدفاتر المفتوحة، وأرقام الفرق فوق."""

    #: عدد البنود اللي ملهاش مقابل بعد كل مطابقة.
    reconcile_finished = Signal(int)

    def __init__(self, theme_name: str = "light", parent: QWidget | None = None) -> None:
        """شاشة فاضية تقول تفتح كشف، لحد ما `open_statement` تتنده."""
        super().__init__(theme_name, parent)
        self.setObjectName("bankScreen")
        self._rows: list[tuple[Any, ...]] = []
        self._format = ""
        self._book: list[BookLine] = []
        self._book_balance: Decimal | None = None
        self._line_count: int | None = None
        self._result: Reconciliation | None = None
        #: آخر كشف اتقرا من إكسل/CSV، ومعاه نتيجة التحقق من تتابع الرصيد.
        self._walk: BankStatementReport | None = None

        self._card = Card(t("shell.bank.title"), theme_name, self, stretch=False)
        self._summary = QLabel(t("shell.bank.empty"), self._card)
        self._summary.setObjectName("CardSub")
        self._card.body.addWidget(self._summary, 0)
        self._summary.setWordWrap(True)

        self._open = Button(t("shell.bank.open"), "primary", parent=self._card)
        self._open.clicked.connect(self.choose_statement)
        self._open_table = Button(t("shell.bank.open_table"), "secondary", parent=self._card)
        self._open_table.clicked.connect(self.choose_table_statement)
        #: قراءة كشف PDF على خيط تاني: كشف ١١ صفحة بياخد ~٢٠ ثانية، وعلى خيط
        #: الواجهة الشاشة بتتجمّد والزرار بيبان ميت.
        self._reader = TaskRunner(self)
        self._reader.finished.connect(self._on_pdf_read)
        self._reader.failed.connect(self._on_pdf_failed)
        self._run = Button(t("shell.bank.reconcile"), "secondary", parent=self._card)
        self._run.setEnabled(False)
        self._run.clicked.connect(self.run_reconcile)
        tools = QWidget(self._card)
        row = QHBoxLayout(tools)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(self.tokens.space["sm"])
        row.addWidget(self._open)
        row.addWidget(self._open_table)
        row.addWidget(self._run)
        row.addStretch(1)
        self._card.body.addWidget(tools, 0)
        # سطر الحالة أهم سطر في الشاشة، فبياخد صف لوحده تحت الزراير بدل ما
        # يتزنق جانبهم ويلفّ على سطرين.
        self._status_label = QLabel("", self._card)
        self._status_label.setObjectName("CardSub")
        self._status_label.setWordWrap(True)
        self._card.body.addWidget(self._status_label, 0)

        self._stats = KpiStrip(self._stat_cards(), mode=theme_name, parent=self._card)
        self._card.body.addWidget(self._stats, 0)
        # الكروت الأربعة بتبان لما تبقى فيه مطابقة اتعملت. قبل كده بتعرض «—»
        # على أربع كروت، وده شكل الزرار الميت اللي محمد رفضه.
        self._stats_note = QLabel(t("shell.bank.no_reconcile"), self._card)
        self._stats_note.setObjectName("CardSub")
        self._stats_note.setWordWrap(True)
        self._card.body.addWidget(self._stats_note, 0)

        self._table = DataTable(
            columns=[
                Column(
                    key,
                    t(key),
                    kind="number" if key in _MONEY else "text",
                    align="end" if key in _MONEY else "start",
                )
                for key in _SHOWN
            ],
            mode=theme_name,
            page_size=25,
            parent=self._card,
        )
        self._table.setObjectName("BankStatementTable")
        self._card.body.addWidget(self._table, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(
            self.tokens.space["md"],
            self.tokens.space["md"],
            self.tokens.space["md"],
            self.tokens.space["md"],
        )
        layout.addWidget(self._card)

    # ------------------------------------------------------------------ المدخل

    def choose_statement(self) -> None:
        """اختار ملف كشف من القرص، واعرضه."""
        chosen, _filter = QFileDialog.getOpenFileName(
            self,
            t("shell.bank.open"),
            "",
            # PDF كمان: كشوف البنوك المصرية بتوصل PDF، والحوار من غير PDF كان
            # بيخلي ملف محمد مايظهرش خالص — «الزرار مابيفتحش».
            "*.pdf *.ofx *.qfx *.mt940 *.sta *.camt *.xml",
        )
        if chosen:
            path = Path(chosen)
            if path.suffix.lower() == ".pdf":
                self.open_pdf_statement(path)
                return
            self.open_statement(path)

    def choose_table_statement(self) -> None:
        """اختار كشف إكسل/CSV من القرص، واعرضه مع التحقق من الرصيد."""
        chosen, _filter = QFileDialog.getOpenFileName(
            self, t("shell.bank.open_table"), "", "*.xlsx *.xlsm *.csv"
        )
        if chosen:
            self.open_table_statement(Path(chosen))

    def open_table_statement(self, path: Path) -> bool:
        """كشف من إكسل أو CSV: الحركة، والرصيد، وتتابع الرصيد صف بصف.

        ملف البنك بيوصل من المكتب غالبًا تصدير إكسل، مش OFX. نفس الجدول اللي
        تحت بياخد الصفوف، وسطر الحالة بيقول الرصيد متتابع ولا مكسور وفي أي صف.
        """
        try:
            result = ingest(path)
            [table] = result.tables
        except (OmniError, ValueError) as error:
            self._walk = None
            self._rows = []
            self._table.set_rows([])
            self._summary.setText(
                t(
                    "shell.bank.refused",
                    reason=arabic_reason(error, doing=t("shell.doing.read_statement")),
                )
            )
            self._status_label.setText("")
            return False
        # `ingest` بيرجّع جدول pyarrow، والتحليل بيتكلم polars.
        raw: Any = table.table
        frame = cast("pl.DataFrame", raw if isinstance(raw, pl.DataFrame) else pl.from_arrow(raw))
        report = analyse_bank_statement(frame)
        return self.show_statement_report(report)

    def set_statement_from_table(self, connection: Any, source: str) -> int:
        """الكشف من **الجدول المفتوح نفسه**: الحركة وتتابع الرصيد من غير استيراد تاني.

        الملف اللي بيتعرف عليه إنه «كشف بنك» بيتحلل هنا على طول — نفس الجدول
        اللي المستخدم فاتحه، مش ملف تاني يختاره من القرص. بيرجّع عدد الحركات،
        وصفر معناه «الجدول ده مش كشف» فالشاشة تفضل على حالها.
        """
        try:
            import polars as pl  # noqa: PLC0415 - عند الحاجة بس

            table = str(source).replace('"', '""')
            query = f'SELECT * FROM "{table}"'  # noqa: S608 - اسم الجدول من الشبكة ومهروب
            frame = pl.from_arrow(connection.execute(query).arrow())
            if not isinstance(frame, pl.DataFrame):
                return 0
            report = analyse_bank_statement(frame)
        except Exception:
            return 0
        if not report.usable:
            return 0
        self.show_statement_report(report)
        return int(report.counted)

    def show_statement_report(self, report: BankStatementReport) -> bool:
        """اعرض كشف متحلّل: الحركة، والحكم على تتابع الرصيد، والأرقام."""
        self._walk = report
        self._rows = []
        self._format = "table"
        self._table.set_rows(
            [
                {
                    "shell.bank.columns.date": line.when,
                    "shell.bank.columns.reference": "",
                    "shell.bank.columns.debit": line.debit or "",
                    "shell.bank.columns.credit": line.credit or "",
                    "shell.bank.columns.description": line.description,
                    "shell.bank.columns.balance": ("" if line.balance is None else line.balance),
                }
                for line in report.lines
            ]
        )
        # السطرين مش نسخة من بعض: فوق الحركة، وتحت الحكم على تتابع الرصيد —
        # تكرار نفس الجملة مرتين في نفس الشاشة بيلخبط القارئ.
        self._summary.setText(report.movements_sentence())
        self._status_label.setText(report.walk_sentence().strip())
        self._line_count = report.counted
        self._set_stats(lines=report.counted)
        self._run.setEnabled(bool(self._book))
        return True

    def open_pdf_statement(self, path: Path) -> bool:
        """كشف PDF: اقرا جداوله وحوّلها لحركات (تاريخ · بيان · مدين · دائن · رصيد).

        كشوف PDF مش نص OFX، فبنتعامل معاها كجدول: نقرا الجداول، نختار الجدول
        اللي شكله كشف (عمود تاريخ + عمود مبلغ/مدين/دائن)، ونحوّله لصفوف
        الحركة اللي الشاشة بتعرضها. لو مفيش جدول بالشكل ده، الشاشة بتقول
        السبب وبتدّي طريق «PDF → إكسل» بدل ما تسيب الشاشة فاضية.
        """
        if self._reader.is_running():
            return False
        self._open.setEnabled(False)
        self._summary.setText(t("shell.bank.pdf_reading", name=path.name))
        started = self._reader.start(lambda _report, _cancelled: self._read_pdf_rows(path))
        if not started:
            self._open.setEnabled(True)
            return False
        return True

    def _read_pdf_rows(self, path: Path) -> list[tuple[object, ...]]:
        """على الخيط التاني: قراءة جداول الـPDF وتحويلها لصفوف حركة."""
        from omni.export.pdf_workbook import read_tables  # noqa: PLC0415 - وقت الحاجة

        return statement_rows_from_blocks(read_tables(path))

    def _on_pdf_read(self, rows: list[tuple[object, ...]]) -> None:
        """على خيط الواجهة: صفوف الكشف وصلت، اعرضها أو قول ليه مفيش."""
        self._open.setEnabled(True)
        if not rows:
            self._show_no_pdf_table()
            return
        self._rows = list(rows)
        self._format = "PDF"
        self._result = None
        self._table.set_rows([self._shown(row) for row in self._rows])
        self._summary.setText(t("shell.bank.loaded", format="PDF", rows=rows_word(len(self._rows))))
        self._line_count = len(self._rows)
        self._status_label.setText("")
        self._set_stats()
        self._run.setEnabled(bool(self._book))

    def _on_pdf_failed(self, error: str) -> None:
        """على خيط الواجهة: القراءة سقطت، قول السبب."""
        self._open.setEnabled(True)
        self._show_no_pdf_table(reason=error)

    def _show_no_pdf_table(self, reason: str = "") -> None:
        """مفيش جدول حركات في الـPDF: الشاشة تقول السبب والطريق البديل."""
        self._rows = []
        self._line_count = None
        self._format = ""
        self._result = None
        self._table.set_rows([])
        self._set_stats()
        message = t("shell.bank.pdf_no_table")
        if reason:
            message = f"{message} ({reason})"
        self._summary.setText(message)
        self._status_label.setText("")
        self._run.setEnabled(bool(self._book))

    def _refuse_statement(self, error: Exception) -> bool:
        """كشف ماتقراش: الشاشة تقول السبب، والجدول يفضل فاضي."""
        self._rows = []
        self._line_count = None
        self._format = ""
        self._result = None
        self._table.set_rows([])
        self._set_stats()
        self._summary.setText(
            t(
                "shell.bank.refused",
                reason=arabic_reason(error, doing=t("shell.doing.read_statement")),
            )
        )
        self._status_label.setText("")
        self._run.setEnabled(bool(self._book))
        return False

    def open_statement(self, path: Path) -> bool:
        """اقرا كشف من مسار. الرفض بيتقال على الشاشة، والجدول بيفضل فاضي."""
        try:
            fmt, rows = read_statement_table(path)
        except Exception as error:  # الرفض من القارئ رسالة للمستخدم، مش انهيار
            self._rows = []
            self._line_count = None
            self._format = ""
            self._result = None
            self._table.set_rows([])
            self._set_stats()
            self._summary.setText(
                t(
                    "shell.bank.refused",
                    reason=arabic_reason(error, doing=t("shell.doing.read_statement")),
                )
            )
            self._status_label.setText("")
            self._run.setEnabled(bool(self._book))
            return False
        self._rows = list(rows)
        self._format = fmt
        self._result = None
        self._table.set_rows([self._shown(row) for row in self._rows])
        self._summary.setText(t("shell.bank.loaded", format=fmt, rows=rows_word(len(self._rows))))
        self._line_count = len(self._rows)
        self._status_label.setText("")
        self._set_stats()
        self._run.setEnabled(bool(self._book))
        return True

    def set_book_rows(
        self, rows: list[dict[str, Any]], *, balance: Decimal | str | None = None
    ) -> None:
        """حدّد صفوف الدفاتر اللي هيتطابق عليها الكشف، ورصيد الدفاتر لو معروف.

        `balance` هو رصيد الحساب في الدفاتر (بما فيه الافتتاحي). من غيره بنجمع
        الحركات، والفرق ساعتها بيقيس الحركة مش الرصيد — وده بيبان في الشاشة
        لأن الرقم بيتحسب من اللي اتدفع.
        """
        self._book = parse_book_rows(rows)
        self._book_balance = (
            as_decimal(balance, field="book balance") if balance is not None else None
        )
        self._run.setEnabled(bool(self._book) and bool(self._rows))
        if not self._book:
            self._status_label.setText(t("shell.bank.no_book"))

    def set_book_from_table(self, connection: Any, source: str) -> int:
        """خُد الدفاتر من الجدول المفتوح بدل ملف تاني.

        الكشف بيجي من ملف بنك (OFX/MT940) — ده مستند تاني بطبيعته. لكن
        الدفاتر هي نفس الجدول اللي محمد فاتحه، فمفيش سبب إنه يستوردها تاني.
        بيرجّع عدد بنود الدفاتر اللي اتحمّلت، وصفر لو الجدول مش دفاتر.
        """
        try:
            frame = connection.execute(f"SELECT * FROM {source}").pl()  # noqa: S608
        except Exception:
            self.set_book_rows([])
            return 0
        rows = frame.to_dicts()
        try:
            self.set_book_rows(rows)
        except (ValueError, KeyError):
            self.set_book_rows([])
            self._status_label.setText(t("shell.bank.table_not_book"))
            return 0
        return len(self._book)

    # ---------------------------------------------------------------- المطابقة

    def run_reconcile(self) -> Reconciliation | None:
        """طابق الكشف مع الدفاتر، واملأ الأرقام والحالة."""
        if not self._rows or not self._book:
            self._status_label.setText(t("shell.bank.no_book"))
            return None
        movements, balances = parse_statement_rows(self._statement_rows())
        closing = next((item.balance for item in balances if item.kind == "closing"), None)
        book_balance = (
            self._book_balance
            if self._book_balance is not None
            else sum((line.signed for line in self._book), Decimal("0"))
        )
        result = reconcile(
            movements,
            self._book,
            book_balance=book_balance,
            balances=balances,
        )
        self._result = result
        self._set_stats(result=result)
        self._status_label.setText(self._status(result, closing))
        self.reconcile_finished.emit(len(result.statement_only))
        return result

    def _status(self, result: Reconciliation, closing: Decimal | None) -> str:
        """الحالة بكلمة واحدة واضحة: مطابق، ولا مش مطابق بالفرق، ولا مفيش رصيد."""
        if closing is None or result.closing is None:
            return t("shell.bank.status.no_balance")
        if result.difference == Decimal("0"):
            return t("shell.bank.status.matched")
        return t("shell.bank.status.mismatch", difference=_money(result.difference))

    # ------------------------------------------------------------------ مساعد

    def _shown(self, row: tuple[Any, ...]) -> list[Any]:
        """الصف بالأعمدة المعروضة بس، بنفس ترتيبها."""
        index = {name: position for position, name in enumerate(STATEMENT_COLUMNS)}
        return [row[index[STATEMENT_FIELDS[_field(key)]]] for key in _SHOWN]

    def _statement_rows(self) -> list[dict[str, Any]]:
        """الصفوف بمفاتيح `fiscal.bank` يفهمها."""
        return [dict(zip(STATEMENT_COLUMNS, row, strict=True)) for row in self._rows]

    @property
    def walk(self) -> BankStatementReport | None:
        """آخر كشف اتقرا من إكسل، ومعاه كسور الرصيد لو فيه."""
        return self._walk

    def result(self) -> Reconciliation | None:
        """آخر مطابقة اتعملت."""
        return self._result

    def summary_text(self) -> str:
        """سطر الحالة: مطابق، مش مطابق بالفرق، أو مفيش رصيد للمقارنة."""
        return self._status_label.text()

    def info_text(self) -> str:
        """السطر اللي فوق: اسم الملف وصيغته وعدد صفوفه، أو سبب الرفض."""
        return self._summary.text()

    def _stat_cards(
        self, *, lines: int | None = None, result: Reconciliation | None = None
    ) -> list[Kpi]:
        """الأربع أرقام اللي المراجع بيدور عليها، بترتيب القراءة."""
        dash = "—"
        count = self._line_count if lines is None else lines
        return [
            Kpi(t("shell.bank.stat.lines"), dash if count is None else str(count)),
            Kpi(
                t("shell.bank.stat.statement_only"),
                dash if result is None else str(len(result.statement_only)),
            ),
            Kpi(
                t("shell.bank.stat.book_only"),
                dash if result is None else str(len(result.book_only)),
            ),
            Kpi(
                t("shell.bank.stat.difference"),
                dash if result is None or result.closing is None else _money(result.difference),
            ),
        ]

    def _set_stats(self, *, lines: int | None = None, result: Reconciliation | None = None) -> None:
        """حدّث الأربع أرقام من غير ما تعيد بناء الشريط.

        مفيش مطابقة = مفيش أربع أرقام: الكروت بتختفي، وسطر واحد بيقول إن
        المطابقة ما اتعملتش. كارت بيعرض «—» بيوعد برقم مش موجود.
        """
        self._stats.set_cards(self._stat_cards(lines=lines, result=result))
        self._stats.setVisible(result is not None)
        self._stats_note.setVisible(result is None)

    def stat_texts(self) -> list[str]:
        """نصوص الأربع أرقام، للاختبار وللصورة."""
        return [card.value_text for card in self._stats.cards]


def _field(key: str) -> str:
    """اسم الحقل من مفتاح الكتالوج: آخر جزء من `shell.bank.columns.debit`."""
    return key.rsplit(".", 1)[-1]


def _money(value: Decimal) -> str:
    """رقم بفاصلتين وعلامة السالب قدامه، بنفس صيغة باقي الشاشة."""
    return number_text(value, column="balance")
