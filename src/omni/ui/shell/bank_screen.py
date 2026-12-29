"""شاشة كشف البنك: الأرقام اللي المراجع بيدور عليها فوق، والحركات تحت.

المراجع ما بيدورش على قايمة، بيدور على: كام بند في الكشف ملهوش مقابل، وكام بند
في الدفاتر ملهوش مقابل، والفرق كام. الأربع أرقام دول فوق، والجدول تحت.

وفيه حالة خطيرة الشاشة لازم تقولها بالصريح: الرصيد مش متطابق. `p19` كان بيوري
كشف مضروب على إنه مطابق؛ هنا العكس — الفرق بيتعرض بكام، ولو الملف مفيهوش رصيد
ختامي الشاشة بتقول «مفيش رصيد للمقارنة» بدل ما تسكت ويبقى شكلها تمام.
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path
from queue import Empty, SimpleQueue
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
from omni.imports.pdf_statement import PdfReviewIssue, PdfStatementReview, review_pdf_statement
from omni.imports.pdf_summary import statement_rows_from_pdf
from omni.imports.statement import (
    STATEMENT_COLUMNS,
    STATEMENT_FIELDS,
    read_statement_details,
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

    def __init__(  # noqa: PLR0915 - بناء الشاشة كلها في مكان واحد أوضح من تقسيمه
        self, theme_name: str = "light", parent: QWidget | None = None
    ) -> None:
        """شاشة فاضية تقول تفتح كشف، لحد ما `open_statement` تتنده."""
        super().__init__(theme_name, parent)
        self.setObjectName("bankScreen")
        self._rows: list[tuple[Any, ...]] = []
        self._pdf_boundaries: Any = None
        self._pdf_boundary_check: Any = None
        self._pdf_coverage: Any = None
        self._pdf_beside: Any = {}
        self._pdf_account: str | None = None
        self._format = ""
        self._book: list[BookLine] = []
        self._book_balance: Decimal | None = None
        self._line_count: int | None = None
        self._result: Reconciliation | None = None
        #: آخر كشف اتقرا من إكسل/CSV، ومعاه نتيجة التحقق من تتابع الرصيد.
        self._walk: BankStatementReport | None = None
        #: نص آخر فشل في قراءة PDF — للوج، مش للشاشة.
        self._last_pdf_error: str | None = None
        self._pdf_preview: SimpleQueue[PdfStatementReview] = SimpleQueue()
        self._pdf_issues: tuple[PdfReviewIssue, ...] = ()
        self._pdf_issue_index = 0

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
        self._reader.progress.connect(self._on_pdf_preview)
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
        self._pdf_jump = Button(t("shell.bank.pdf_jump"), "secondary", parent=self._card)
        self._pdf_jump.clicked.connect(self._jump_pdf_issue)
        self._pdf_jump.hide()
        row.addWidget(self._pdf_jump)
        row.addStretch(1)
        self._card.body.addWidget(tools, 0)
        # سطر الحالة أهم سطر في الشاشة، فبياخد صف لوحده تحت الزراير بدل ما
        # يتزنق جانبهم ويلفّ على سطرين.
        self._status_label = QLabel("", self._card)
        self._status_label.setObjectName("CardSub")
        self._status_label.setWordWrap(True)
        self._card.body.addWidget(self._status_label, 0)

        # سطر «تفاصيل الحساب»: الرصيد الافتتاحي (رقم محسوب من الملف)، ورقم
        # الحساب **بس لو الملف قاله**. مفيش «—» ولا نص وهمي: رقم الحساب اللي
        # بيتقري غلط أسوأ من إنه ما يظهرش — ده رقم بيحدد كشف مين ده.
        self._details = QLabel("", self._card)
        self._details.setObjectName("CardSub")
        self._details.setWordWrap(True)
        self._details.hide()
        self._card.body.addWidget(self._details, 0)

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
        self._reset_pdf_preview()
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
        self._details_from_report(report)
        self._run.setEnabled(bool(self._book))
        return True

    def _show_details(
        self, *, account: str | None = None, opening: Decimal | None = None
    ) -> None:
        """سطر تفاصيل الحساب: الرصيد الافتتاحي ورقم الحساب لو الملف قالهم.

        مفيش تخمين ومفيش «—»: اللي مش في الملف مايتعرضش خالص. رقم الحساب اللي
        بيتقري غلط أسوأ من إنه ما يظهرش — ده رقم بيحدد كشف مين ده.
        """
        parts: list[str] = []
        if account:
            parts.append(t("shell.bank.account", account=account))
        if opening is not None:
            parts.append(t("shell.bank.opening", amount=_money(opening)))
        self._details.setText(" · ".join(parts))
        self._details.setVisible(bool(parts))

    def _details_from_report(self, report: BankStatementReport) -> None:
        """الرصيد الافتتاحي بيتعرض بس لما يكون فيه عمود رصيد اتحسب منه.

        كشف من غير عمود رصيد معناه «مش عارف»، مش «صفر» — فالسطر بيختفي.
        """
        opening = Decimal(str(report.opening)) if report.checked else None
        self._show_details(account=report.account, opening=opening)

    def details_text(self) -> str:
        """نص سطر التفاصيل — للاختبار وللصورة."""
        return self._details.text() if self._details.isVisibleTo(self) else ""

    def open_pdf_statement(self, path: Path) -> bool:
        """كشف PDF: اقرا جداوله وحوّلها لحركات (تاريخ · بيان · مدين · دائن · رصيد).

        بنراجع كل الجداول وبنقول إيه اللي اتقرا وإيه اللي محتاج مراجعة.
        مش بنعرض جزء من الكشف كأنه جاهز للمطابقة.
        """
        if self._reader.is_running():
            return False
        self._show_no_pdf_table()
        self._open.setEnabled(False)
        self._open_table.setEnabled(False)
        self._summary.setText(t("shell.bank.pdf_reading", name=path.name))
        started = self._reader.start(lambda report, _cancelled: self._read_pdf_rows(path, report))
        if not started:
            self._open.setEnabled(True)
            self._open_table.setEnabled(True)
            return False
        return True

    def _pdf_account_number(self, path: Path) -> str | None:
        """رقم الحساب من ترويسة الصفحة الأولى، أو `None` لو مش واضح.

        القواعد في `omni.imports.account_number`: الترويسة بس، لافتة من قايمة
        مكتوبة، والقيمة لازم تكون رقم حساب صحيح الشكل. أي شك = مفيش رقم —
        رقم الحساب اللي بيتقري غلط أسوأ من إنه ما يظهرش (DF-306).
        """
        from omni.imports.account_number import account_number_in, header_lines  # noqa: PLC0415
        from omni.reporting.pdf_reader import page_texts  # noqa: PLC0415

        try:
            pages = page_texts(path)
        except Exception:  # ملف مش مقروء: مفيش رقم، والشاشة بتقول إنه مش مقروء
            return None
        if not pages:
            return None
        return account_number_in(header_lines(pages[0]))

    def _read_pdf_rows(self, path: Path, report: Callable[[int], None]) -> PdfStatementReview:
        """Send the first page ahead, then review the full document on the worker."""
        from omni.export.pdf_workbook import preview_first_page_tables, read_tables  # noqa: PLC0415
        from omni.extract.pdf import open_document  # noqa: PLC0415

        document = open_document(path)
        try:
            pages = document.page_count
        finally:
            document.close()
        preview = review_pdf_statement(preview_first_page_tables(path))
        if preview.rows:
            self._pdf_preview.put(preview)
            report(1)
        blocks = read_tables(path)
        from omni.imports.pdf_summary import beside_row_dates  # noqa: PLC0415

        self._pdf_beside = beside_row_dates(path)
        self._pdf_account = self._pdf_account_number(path)
        review = review_pdf_statement(blocks, beside=self._pdf_beside)
        # الرصيدان المطبوعان بيتقروا من عنوانيهما هنا، على نفس الخيط، لأن ده
        # بيفتح الملف تاني. لو القراية نفسها سقطت، البند بيتقال غير مثبت.
        from omni.imports.pdf_summary import (  # noqa: PLC0415
            check_boundaries,
            read_page_coverage,
            read_statement_boundaries,
        )

        try:
            self._pdf_boundaries = read_statement_boundaries(path)
        except Exception:  # القراية اللي بتفشل مش دليل إن الرصيدين مطابقين
            self._pdf_boundaries = None
        self._pdf_boundary_check = (
            check_boundaries(self._pdf_boundaries, review) if self._pdf_boundaries else None
        )
        try:
            self._pdf_coverage = read_page_coverage(blocks, review, page_count=pages)
        except Exception:
            self._pdf_coverage = None
        return review

    def _on_pdf_preview(self, _progress: int) -> None:
        """Expose the first readable page while the rest of the file is checked."""
        try:
            preview = self._pdf_preview.get_nowait()
        except Empty:
            return
        self._fill_pdf_preview(preview)
        self._summary.setText(t("shell.bank.pdf_first_page", count=len(preview.rows)))

    def _fill_pdf_preview(self, review: PdfStatementReview) -> None:
        """Preview data never enters the underlying rows used for reconciliation."""
        flagged = {issue.position for issue in review.issues} | set(review.beside)
        rows = []
        for position, movement in enumerate(review.entries):
            row: dict[str, Any] = {
                "shell.bank.columns.reference": t("shell.bank.pdf_mark")
                if position in flagged
                else "",
                "_tone": "statement-review" if position in flagged else "",
            }
            if movement is not None:
                row.update(
                    {
                        "shell.bank.columns.date": movement.day.isoformat(),
                        "shell.bank.columns.description": movement.description,
                        "shell.bank.columns.debit": movement.debit or "",
                        "shell.bank.columns.credit": movement.credit or "",
                        "shell.bank.columns.balance": movement.balance,
                    }
                )
            rows.append(row)
        self._table.view.horizontalHeader().setSectionsClickable(False)
        self._table.set_rows(rows)

    def _on_pdf_read(self, review: PdfStatementReview) -> None:
        """Show what was read, but do not make PDF candidates matchable."""
        self._open.setEnabled(True)
        self._open_table.setEnabled(True)
        self._show_no_pdf_table()
        if not review.movement_tables:
            return
        self._fill_pdf_preview(review)
        self._show_details(account=self._pdf_account)
        self._pdf_issues = review.issues
        self._pdf_issue_index = 0
        self._pdf_jump.setVisible(bool(self._pdf_issues))
        key = "shell.bank.pdf_check_issues" if self._pdf_issues else "shell.bank.pdf_check_clean"
        self._summary.setText(t(key, count=len(review.rows), issues=len(self._pdf_issues)))
        lines = [
            t(
                "shell.bank.pdf_details",
                tables=review.tables,
                movement_tables=review.movement_tables,
            )
        ]
        lines.extend(self._pdf_boundary_lines())
        if self._pdf_gate_open(review):
            self._rows = statement_rows_from_pdf(self._pdf_boundaries, review)
            lines.append(
                t(
                    "shell.bank.pdf_gate_open",
                    pages=len(self._pdf_coverage.per_page),
                    rows=len(self._rows),
                )
            )
        elif self._pdf_coverage is not None and self._pdf_coverage.problems:
            lines.append(
                t("shell.bank.pdf_coverage", reasons=" · ".join(self._pdf_coverage.problems))
            )
        self._stats_note.setText("\n".join(lines))
        self._run.setEnabled(bool(self._book) and bool(self._rows))

    def _pdf_gate_open(self, review: Any) -> bool:
        """المطابقة تتفتح لما: رصيدان مطابقان + تغطية كل الصفحات + مفيش صف مشكوك."""
        boundaries, check, coverage = (
            self._pdf_boundaries,
            self._pdf_boundary_check,
            self._pdf_coverage,
        )
        if boundaries is None or check is None or coverage is None:
            return False
        if not (boundaries.complete and check.matches and coverage.complete):
            return False
        if boundaries.outside:
            return False
        return review.unreadable == 0 and review.balance_breaks == 0 and not review.beside

    def _pdf_boundary_lines(self) -> list[str]:
        """سطر الرصيدين المطبوعين وسطر السطور اللي بره الشبكة — بلا أي ادعاء زايد."""
        boundaries = self._pdf_boundaries
        check = self._pdf_boundary_check
        reasons = " · ".join(boundaries.problems) if boundaries is not None else ""
        lines: list[str] = []
        if (
            boundaries is None
            or not boundaries.complete
            or boundaries.opening is None
            or boundaries.closing is None
            or check is None
        ):
            lines.append(
                t(
                    "shell.bank.pdf_boundaries_unproven",
                    reasons=reasons or t("shell.bank.pdf_boundaries_noreason"),
                )
            )
        elif check.matches:
            lines.append(
                t(
                    "shell.bank.pdf_boundaries_match",
                    opening=_money(boundaries.opening.value),
                    closing=_money(boundaries.closing.value),
                )
            )
        else:
            lines.append(
                t(
                    "shell.bank.pdf_boundaries_mismatch",
                    opening=_money(boundaries.opening.value),
                    closing=_money(boundaries.closing.value),
                    expected_opening=_money(check.opening_expected),
                    expected_closing=_money(check.closing_expected),
                )
            )
        if boundaries is not None and boundaries.outside:
            lines.append(t("shell.bank.pdf_outside", count=len(boundaries.outside)))
        return lines

    def _jump_pdf_issue(self) -> None:
        """Jump to the next marked row, and show the three figures used for review."""
        if not self._pdf_issues:
            return
        issue = self._pdf_issues[self._pdf_issue_index]
        self._pdf_issue_index = (self._pdf_issue_index + 1) % len(self._pdf_issues)
        page, local_row = divmod(issue.position, self._table.page_size)
        self._table.set_page(page + 1)
        self._table.view.selectRow(local_row)
        if issue.expected is None or issue.read is None or issue.previous is None:
            self._status_label.setText(t("shell.bank.pdf_unreadable", row=issue.position + 1))
        else:
            self._status_label.setText(
                t(
                    "shell.bank.pdf_break",
                    row=issue.position + 1,
                    previous=issue.previous + 1,
                    expected=_money(issue.expected),
                    read=_money(issue.read),
                )
            )

    def _reset_pdf_preview(self) -> None:
        """Restore the ordinary bank table after switching away from PDF."""
        self._pdf_issues = ()
        self._pdf_jump.hide()
        self._table.view.horizontalHeader().setSectionsClickable(True)
        self._stats_note.setText(t("shell.bank.no_reconcile"))

    def _on_pdf_failed(self, error: str) -> None:
        """على خيط الواجهة: القراءة سقطت، قول السبب بالعربي من غير كود داخلي."""
        self._open.setEnabled(True)
        # نص الاستثناء الخام (`TypeError: …` أو كود `OMNI-…`) مكانه اللوج،
        # مش شاشة المستخدم؛ اللي بيتقال هو إن مفيش جدول حركات في الملف
        # والطريق البديل.
        self._open_table.setEnabled(True)
        self._last_pdf_error = error
        self._show_no_pdf_table()

    def _show_no_pdf_table(self) -> None:
        """مفيش جدول حركات في الـPDF: الشاشة تقول السبب والطريق البديل."""
        self._reset_pdf_preview()
        self._pdf_account = None
        self._rows = []
        self._line_count = None
        self._format = ""
        self._result = None
        self._walk = None
        self._table.set_rows([])
        self._set_stats()
        message = t("shell.bank.pdf_no_table")
        self._summary.setText(message)
        self._status_label.setText("")
        self._show_details()
        self._run.setEnabled(False)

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
        self._show_details()
        self._run.setEnabled(bool(self._book))
        return False

    def open_statement(self, path: Path) -> bool:
        """اقرا كشف من مسار. الرفض بيتقال على الشاشة، والجدول بيفضل فاضي."""
        self._reset_pdf_preview()
        try:
            fmt, rows, account, opening = read_statement_details(path)
        except Exception as error:  # الرفض من القارئ رسالة للمستخدم، مش انهيار
            # فرع واحد للرفض، مش نسختين: النسخة اللي كانت هنا كانت بينها وبين
            # `_refuse_statement` سطر `_show_details()` ناقص، فكشف مرفوض بعد كشف
            # سليم كان بيسيب رقم حساب الكشف اللي قبله على الشاشة (مراجعة ٢٩ ديسمبر).
            return self._refuse_statement(error)
        self._rows = list(rows)
        self._format = fmt
        self._result = None
        self._show_details(account=account, opening=opening)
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
