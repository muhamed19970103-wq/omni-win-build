"""شاشة قفل الشهر: الإهلاك والاستحقاقات في مكان واحد، من الملفات اللي المستورد جابها.

المحاسب بيفتح البرنامج ويشوف، مش بيكتب أوامر. الشاشة دي بتقرأ سجل الأصول وملف
المصاريف/الاستحقاقات بـ`omni.ingest`، وبتنادي `check_depreciation` و
`check_accruals`، وبتعرض الفروق بس — الأصل أو المستند، والقاعدة، والمحسوب،
والمسجّل، والفرق.

الأساس هنا **دفتري**: النسبة والعمر من سجل الأصل اللي المستخدم كتبه، مش نسب
المادة 25. الإهلاك الضريبي بنسب المادة 25 مساره `omni.fiscal.depreciation`،
وشاشته شاشة الضرائب — والسطر على الكارت بيقول كده، عشان الرقم ميتاخدش في فحص
ضريبي كأنه جدول القانون (DF-75).

الشغلين دول شهر واحد: إهلاك الفترة واستحقاقات آخر الشهر. عشان كده هما كارتين
جنب بعض، مش شاشتين يلف بينهم.

الرقم اللي مش متأكد منه ما بيتكتبش: ملف ناقص عمود لازم بتطلع رسالته وكوده على
الشاشة، والجدول بيفضل فاضي بدل ما يعرض «تمام» وهو مش تمام.
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QLabel, QScrollArea, QVBoxLayout, QWidget

from omni.analysis.trial_balance import TrialBalanceReport, analyse_trial_balance
from omni.assurance.accruals import (
    AccrualReport,
    accruals_from_table,
    check_accruals,
    expenses_from_table,
    looks_like_accruals,
    looks_like_expenses,
)
from omni.assurance.depreciation import (
    DepreciationReport,
    check_depreciation,
    register_from_table,
)
from omni.assurance.signoff import SignoffError, is_reviewed
from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.core.exceptions import OmniError
from omni.format.numbers import number_text
from omni.ingest import ingest
from omni.reporting.balance_xlsx import write_balance_xlsx
from omni.ui.components.base import TokenWidget
from omni.ui.components.buttons import Button
from omni.ui.components.cards import Card
from omni.ui.components.data_table import Column, DataTable

__all__ = ["MonthEndScreen"]

#: عرض الكارت اللي تحته الأعمدة المهمة بس بتظهر: رقم الحساب · الحساب · الرصيد.
#: المدين والدائن مكانهم التصدير والسطر اللي فوق، مش القص عند حافة الشاشة.
BALANCE_NARROW_WIDTH = 620

#: أعمدة الميزان كاملة، بترتيبها في الشاشة والتصدير.
BALANCE_COLUMN_KEYS = ("code", "account", "debit", "credit", "balance")

#: الأعمدة اللي تفضل لما الكارت يبقى ضيق.
BALANCE_NARROW_KEYS = ("code", "account", "balance")

#: أكبر عدد أسباب بتتكتب تحت الجدول.
REASONS_SHOWN = 3

#: الأعمدة اللي بتفضل نص في الإكسل (كود الحساب بأصفاره، والاسم).
BALANCE_TEXT_COLUMNS = (0, 1)

#: عناوين ملف الإكسل: نفس ترتيب أعمدة الشاشة بالحرف.
BALANCE_EXPORT_HEADERS = (
    "shell.balance.columns.code",
    "shell.balance.columns.account",
    "shell.balance.columns.debit",
    "shell.balance.columns.credit",
    "shell.balance.columns.balance",
)


class _FrameTable:
    """إطار polars بشكل الجدول اللي قارئ سجل الأصول بيفهمه.

    `register_from_table` بيتكلم على `column_names` و`num_rows` وعمود بيرجّع
    `to_pylist`. الإطار اللي في الشبكة عنده نفس البيانات بأسماء تانية، والوصلة
    دي بتخلي الشاشة تقرا من الجدول المفتوح بنفس القارئ بالظبط.
    """

    def __init__(self, frame: Any) -> None:
        """Wrap one polars frame in the reader's table shape."""
        self._frame = frame
        self.column_names = [str(name) for name in frame.columns]
        self.num_rows = int(frame.height)

    def __getitem__(self, name: str) -> Any:
        """One column, exposing ``to_pylist`` like the ingest table does."""
        return _FrameColumn(self._frame[name])


class _FrameColumn:
    """عمود واحد من الإطار، بشكل العمود اللي القارئ بيطلبه."""

    def __init__(self, series: Any) -> None:
        """Hold the series and nothing else."""
        self._series = series

    def to_pylist(self) -> list[Any]:
        """The column as a plain list."""
        return list(self._series.to_list())


class MonthEndScreen(TokenWidget):
    """الإهلاك والاستحقاقات جنب بعض، كل واحد بكارت وجدول من نظام التصميم."""

    #: مجموع الملاحظات بعد كل فحص، حتى تُحدَّث بطاقات الأرقام في الشِل.
    scan_finished = Signal(int)

    def __init__(  # noqa: PLR0915 - الشاشة بتضم تلات كارتين في مكان واحد
        self, theme_name: str = "light", parent: Any = None
    ) -> None:
        """شاشتين فاضيتين تقولان إنهما مستنيتين ملف، ثم تُملآن بـ`load_*`."""
        super().__init__(theme_name, parent)
        self.setObjectName("monthEndScreen")
        self._depreciation: DepreciationReport | None = None
        self._accruals: AccrualReport | None = None
        self._balance: TrialBalanceReport | None = None
        #: الصفوف اللي على الجدول بالحرف: التصدير بيكتبها هي نفسها بنفس الترتيب.
        self._balance_rows: list[list[Any]] = []
        #: الكارت ضيق؟ ساعتها الأعمدة المهمة بس (رقم الحساب · الحساب · الرصيد).
        self._balance_narrow = False
        self._balance_source = ""

        self._assets_card = Card(
            t("shell.depreciation.title"), theme_name, self, stretch=False, header=True
        )
        self._assets_summary = QLabel(t("shell.depreciation.empty"), self._assets_card)
        self._assets_summary.setObjectName("CardSub")
        # «الإهلاك» كان عنوان مابيقولش على أي أساس الرقم: عمر الأصل ونسبته
        # اللي المستخدم كتبهم، ولا نسب المادة 25. السطر ده بيقول «دفتري» صريح،
        # والعمود في الجدول بيكرّرها على كل صف (DF-75).
        self._assets_basis = QLabel(t("shell.depreciation.basis_note"), self._assets_card)
        self._assets_basis.setObjectName("CardSub")
        self._assets_basis.setWordWrap(True)
        self._assets_open = Button(
            t("shell.depreciation.open"), "primary", parent=self._assets_card
        )
        self._assets_open.clicked.connect(self.choose_assets)
        self._assets_card.add_header_widget(self._assets_open)
        self._assets_table = DataTable(
            columns=[
                Column("index", "", kind="index", align="center"),
                Column("asset", t("shell.depreciation.columns.asset"), kind="text", align="start"),
                Column("rule", t("shell.depreciation.columns.rule"), kind="text", align="start"),
                Column(
                    "basis",
                    t("shell.depreciation.basis_column"),
                    kind="text",
                    align="center",
                ),
                Column(
                    "expected", t("shell.depreciation.columns.expected"), kind="number", align="end"
                ),
                Column(
                    "booked", t("shell.depreciation.columns.booked"), kind="number", align="end"
                ),
                Column(
                    "difference",
                    t("shell.depreciation.columns.difference"),
                    kind="number",
                    align="end",
                ),
            ],
            rows=[],
            mode=theme_name,
            page_size=50,
            parent=self._assets_card,
        )
        self._assets_signoff = QLabel("", self._assets_card)
        self._assets_signoff.setObjectName("CardSub")
        self._assets_signoff.setWordWrap(True)
        self._assets_card.body.addWidget(self._assets_summary, 0)
        self._assets_card.body.addWidget(self._assets_basis, 0)
        self._assets_card.body.addWidget(self._assets_signoff, 0)
        self._assets_card.body.addWidget(self._assets_table, 1)

        self._accruals_card = Card(
            t("shell.accruals.title"), theme_name, self, stretch=False, header=True
        )
        self._accruals_summary = QLabel(t("shell.accruals.empty"), self._accruals_card)
        self._accruals_summary.setObjectName("CardSub")
        self._accruals_open = Button(
            t("shell.accruals.open"), "primary", parent=self._accruals_card
        )
        self._accruals_open.clicked.connect(self.choose_accruals)
        self._accruals_card.add_header_widget(self._accruals_open)
        self._accruals_table = DataTable(
            columns=[
                Column("index", "", kind="index", align="center"),
                Column(
                    "reference", t("shell.accruals.columns.reference"), kind="text", align="start"
                ),
                Column("account", t("shell.accruals.columns.account"), kind="text", align="start"),
                Column("period", t("shell.accruals.columns.period"), kind="text", align="center"),
                Column("rule", t("shell.accruals.columns.rule"), kind="text", align="start"),
                Column(
                    "expected", t("shell.accruals.columns.expected"), kind="number", align="end"
                ),
                Column("actual", t("shell.accruals.columns.actual"), kind="number", align="end"),
                Column(
                    "difference",
                    t("shell.accruals.columns.difference"),
                    kind="number",
                    align="end",
                ),
            ],
            rows=[],
            mode=theme_name,
            page_size=50,
            parent=self._accruals_card,
        )
        self._accruals_signoff = QLabel("", self._accruals_card)
        self._accruals_signoff.setObjectName("CardSub")
        self._accruals_signoff.setWordWrap(True)
        self._accruals_card.body.addWidget(self._accruals_summary, 0)
        self._accruals_card.body.addWidget(self._accruals_signoff, 0)
        self._accruals_card.body.addWidget(self._accruals_table, 1)

        # ميزان المراجعة تالت كارت في نفس التاب: الإهلاك والاستحقاقات أرصدة
        # آخر الشهر، والميزان هو اللي بيتقفل بيه الشهر. تاب جديد كان هيزوّد
        # تاب على محمد وهو طالب أقل تابات، فالكارت هنا.
        self._balance_card = Card(
            t("shell.balance.title"), theme_name, self, stretch=False, header=True
        )
        self._balance_summary = QLabel(t("shell.balance.empty"), self._balance_card)
        self._balance_summary.setObjectName("CardSub")
        self._balance_summary.setWordWrap(True)
        self._balance_note = QLabel("", self._balance_card)
        self._balance_note.setObjectName("CardSub")
        self._balance_note.setWordWrap(True)
        self._balance_open = Button(t("shell.balance.open"), "primary", parent=self._balance_card)
        self._balance_open.clicked.connect(self.choose_balance)
        self._balance_card.add_header_widget(self._balance_open)
        self._balance_table = DataTable(
            columns=[
                Column("code", t("shell.balance.columns.code"), kind="text", align="start"),
                # اسم الحساب بيتاخد مساحة أكبر: «ضريبة القيمة المضافة» مقصوصة
                # نص كلمة في ميزان مراجعة مش مقبولة.
                Column(
                    "account",
                    t("shell.balance.columns.account"),
                    kind="text",
                    align="start",
                    prose=True,
                ),
                # المبالغ أرقام مش نصوص: الصيغة الوحيدة في `omni.format.numbers`
                # بتكتب فاصلة آلاف ونقطة عشرية، والسالب بإشارة على الشمال.
                Column(
                    "debit",
                    t("shell.balance.columns.debit"),
                    kind="number",
                    align="end",
                    money=True,
                ),
                Column(
                    "credit",
                    t("shell.balance.columns.credit"),
                    kind="number",
                    align="end",
                    money=True,
                ),
                Column(
                    "balance",
                    t("shell.balance.columns.balance"),
                    kind="number",
                    align="end",
                    money=True,
                ),
            ],
            rows=[],
            mode=theme_name,
            page_size=50,
            parent=self._balance_card,
            # الصفحة بقت بتمرّر، فالجدول بياخد ارتفاع صفوفه كلها بدل ما يقصّها.
            fit_content=True,
        )
        self._balance_export = Button(
            t("shell.balance.export"), "secondary", parent=self._balance_card
        )
        self._balance_export.clicked.connect(self.choose_balance_export)
        self._balance_card.add_header_widget(self._balance_export)
        # أسباب البنود غير العادية سطر تحت الجدول، مش عمود: عمود السبب كان
        # بياخد عرض من الأرقام فيتقصّ الاسم أو المبلغ، والقارئ محتاج الاتنين
        # كاملين. السطر بيقول صاحب السبب وسببه.
        self._balance_reasons = QLabel("", self._balance_card)
        self._balance_reasons.setObjectName("CardSub")
        self._balance_reasons.setWordWrap(True)
        self._balance_card.body.addWidget(self._balance_summary, 0)
        self._balance_card.body.addWidget(self._balance_note, 0)
        self._balance_card.body.addWidget(self._balance_table, 1)
        self._balance_card.body.addWidget(self._balance_reasons, 0)

        # الجداول بتظهر أول ما يبقى فيها صفوف: كارت مستني ملف بيعرض سطره
        # وزراره، مش منطقة جدول فاضية بشريط صفحات.
        for table in (self._assets_table, self._accruals_table, self._balance_table):
            table.setVisible(False)

        # قرار محمد (١٩ ديسمبر): الميزان أول التاب، والكارتين التانيين تحته
        # بتمرير. التاب ده وظيفته الأساسية الميزان، واللي فوق مكانه مش منطقي.
        page = QWidget(self)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(self.tokens.space["md"])
        layout.addWidget(self._balance_card, 0)
        layout.addWidget(self._assets_card, 0)
        layout.addWidget(self._accruals_card, 0)
        layout.addStretch(1)
        self._page = page
        self._scroll = QScrollArea(self)
        self._scroll.setObjectName("monthEndScroll")
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self._scroll.setWidget(page)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._scroll)
        self.show_signoff_notes()

    # --------------------------------------------------------------- sign-off

    def show_signoff_notes(self) -> None:
        """سطر هادي جنب الأرقام لما قواعد الحزمة لسه ما اتراجعتش من خبير.

        المصدر سجل `docs/signoff` بتاع كل حزمة (`omni.assurance.signoff`)، مش
        علامة على الحزمة نفسها: الأرقام دي بتتحسب في الكود، والسجل هو اللي
        بيقول مين راجعه.
        """
        self._set_signoff(self._assets_signoff, "audit-depreciation")
        self._set_signoff(self._accruals_signoff, "audit-accruals")

    def _set_signoff(self, label: QLabel, pack_id: str) -> None:
        """السطر بيظهر لما التسجيل يقول «غير مراجَع»، وبيختفي أول ما حد يوقّع."""
        try:
            reviewed = is_reviewed(pack_id)
        except SignoffError:
            reviewed = False  # تسجيل مش مقروء = مش مثبت، فالسطر يفضل
        label.setText("" if reviewed else t("shell.signoff.unreviewed"))
        label.setVisible(not reviewed)

    # ------------------------------------------------------------------ reading

    def choose_assets(self) -> None:
        """اسأل عن ملف سجل الأصول، وافحصه لو اختار."""
        path = self._ask(t("shell.depreciation.open"))
        if path is not None:
            self.load_assets(path)

    def choose_accruals(self) -> None:
        """اسأل عن ملف المصاريف والاستحقاقات، وافحصه لو اختار."""
        path = self._ask(t("shell.accruals.open"))
        if path is not None:
            self.load_accruals(path)

    def _show_error(self, error: OmniError, *, assets: bool = False) -> None:
        """اكتب سبب الرفض على الكارت اللي جربه، وسيّب جدوله فاضي."""
        label = self._assets_summary if assets else self._accruals_summary
        table = self._assets_table if assets else self._accruals_table
        # كود الرفض (`OMNI-…`) داخلي: مكانه اللوج، مش شاشة المستخدم.
        label.setText(error.message)
        self._fill_table(table, [])
        self.scan_finished.emit(self._finding_count())

    def _ask(self, title: str) -> Path | None:
        path, _filter = QFileDialog.getOpenFileName(self, title, "", "*.xlsx *.xlsm *.csv")
        return Path(path) if path else None

    def load_assets(self, path: Path, period_end: date | None = None) -> DepreciationReport | None:
        """اقرأ سجل الأصول من `path` واعرض فروق الإهلاك حتى `period_end`."""
        try:
            result = ingest(path)
            [table] = result.tables
            assets = register_from_table(table.table)
        except OmniError as error:
            self._show_error(error, assets=True)
            return None
        report = check_depreciation(assets, period_end=period_end or self._today())
        self.set_depreciation(report, source=path.name)
        return report

    def load_assets_from_table(
        self, connection: Any, source: str, period_end: date | None = None
    ) -> DepreciationReport | None:
        """اقرا سجل الأصول من الجدول المفتوح بدل ملف تاني.

        نفس قارئ سجل الأصول اللي الملف بيمر عليه (`register_from_table`)، بس
        على الإطار اللي في الشبكة. لو الجدول مش سجل أصول بيرجّع None ويسيب
        الشاشة زي ما هي، عشان سطر النطاق يقول إنها محتاجة الملف.
        """
        try:
            frame = connection.execute(f"SELECT * FROM {source}").pl()  # noqa: S608
            assets = register_from_table(_FrameTable(frame))
        except (OmniError, ValueError, KeyError, AttributeError, TypeError):
            return None
        if not assets:
            return None
        report = check_depreciation(assets, period_end=period_end or self._today())
        self.set_depreciation(report, source=source)
        return report

    def load_accruals(self, path: Path, period_end: date | None = None) -> AccrualReport | None:
        """اقرأ المصاريف والاستحقاقات من `path` واعرض الملاحظات."""
        del period_end  # الفترات مكتوبة في الملف نفسه، مش محسوبة من تاريخ
        try:
            result = ingest(path)
            expenses: list[Any] = []
            accruals: list[Any] = []
            for table in result.tables:
                if looks_like_accruals(table.table):
                    accruals.extend(accruals_from_table(table.table))
                elif looks_like_expenses(table.table):
                    expenses.extend(expenses_from_table(table.table))
            if not expenses and not accruals:
                self._show_error(
                    OmniError(
                        "the file holds no expense list and no accrual register",
                        code="OMNI-ASS-015",
                        context={"sheets": [table.sheet for table in result.tables]},
                    )
                )
                return None
        except OmniError as error:
            self._show_error(error)
            return None
        report = check_accruals(expenses, accruals)
        self.set_accruals(report, source=path.name)
        return report

    @staticmethod
    def _fill_table(table: Any, rows: list[dict[str, Any]]) -> None:
        """املأ الجدول، واخفيه وهو فاضي: كارت مستني ملف مش محتاج منطقة جدول.

        التذييل بيقول اللي على الشاشة فعلًا، فبعد ما الجدول يظهر وياخد مساحته
        بيتنادى تحديث المدى: من غير النداء ده كان التذييل يقول «١٠ من ١٠»
        والصفوف المرسومة ٦، أو العكس.
        """
        table.setVisible(bool(rows))
        table.set_rows(rows)
        if rows:
            table.set_page_size(table.footer.page_size.currentData())

    # ------------------------------------------------------- trial balance

    def choose_balance(self) -> None:
        """اسأل عن ملف ميزان المراجعة، واعرضه لو اختار."""
        path = self._ask(t("shell.balance.open"))
        if path is not None:
            self.load_balance(path)

    def choose_balance_export(self) -> None:
        """اسأل عن مكان ملف الإكسل، واكتب الصفوف اللي على الشاشة."""
        path, _filter = QFileDialog.getSaveFileName(
            self, t("shell.balance.export"), "trial-balance.xlsx", "*.xlsx"
        )
        if path:
            self.export_balance(Path(path))

    def load_balance(self, path: Path) -> TrialBalanceReport | None:
        """اقرأ ميزان المراجعة من ملف إكسل أو CSV واعرض المطابقة."""
        if path.suffix.lower() == ".pdf":
            self.clear_balance()
            self._balance_summary.setText(t("shell.balance.pdf_unsupported"))
            return None
        try:
            result = ingest(path)
            [table] = result.tables
        except (OmniError, ValueError) as error:
            self._show_balance_error(error)
            return None
        report = analyse_trial_balance(table.table)
        self.set_balance(report, source=path.name)
        return report

    def load_balance_from_frame(self, frame: Any, *, source: str = "") -> TrialBalanceReport:
        """اعرض ميزان المراجعة من الجدول المفتوح في البرنامج."""
        report = analyse_trial_balance(frame)
        self.set_balance(report, source=source)
        return report

    def clear_balance(self) -> None:
        """رجّع البطاقة لحالة «افتح ملف» لما الجدول المفتوح مش ميزان مراجعة."""
        self._balance = None
        self._balance_rows = []
        self._balance_export.setEnabled(False)
        self._fill_table(self._balance_table, [])
        self._balance_summary.setText(t("shell.balance.empty"))
        self._balance_note.setText("")

    def _show_balance_error(self, error: Any) -> None:
        """الملف اللي مش مقروء بيقول سببه، وجدوله بيفضل فاضي."""
        self.clear_balance()
        # كود الرفض داخلي: بيتكتب في اللوج مش على الشاشة.
        self._balance_summary.setText(getattr(error, "message", str(error)))

    def set_balance_pending(self) -> None:
        """الشاشة بتقول إن الميزان بيتحسب دلوقتي، مش إن مفيش ملف.

        التحليل بيمشي على خيط عامل على الجداول الكبيرة؛ من غير السطر ده الشاشة
        كانت بتفضل على «افتح ملف» لحد ما التحليل يخلص، والمستخدم يفتكر إن مفيش
        حاجة اتحمّلت.
        """
        self._balance = None
        self._balance_rows = []
        self._fill_table(self._balance_table, [])
        self._balance_summary.setText(t("shell.balance.working"))
        self._balance_note.setText("")

    def set_balance(self, report: TrialBalanceReport, *, source: str = "") -> None:
        """اعرض تقرير ميزان المراجعة: سطر المطابقة، وسطر الملاحظات، والجدول."""
        self._balance = report
        self._balance_source = source
        if not report.usable:
            self._balance_summary.setText(t("shell.balance.not_a_balance"))
            self._balance_note.setText(
                t("shell.balance.found_columns", columns=" · ".join(report.columns))
            )
            self._balance_rows = []
            self._fill_table(self._balance_table, [])
            return
        self._balance_rows = [
            [
                line.code,
                line.name,
                line.debit,
                line.credit,
                line.balance,
            ]
            for line in report.lines
        ]
        self._balance_summary.setText(report.headline())
        self._balance_summary.setToolTip(source)
        self._fit_balance_columns()
        self._fill_balance_table()
        self._balance_note.setText(self._balance_notes(report))
        self._balance_reasons.setText(self._balance_reason_text(report))
        self._balance_reasons.setVisible(bool(report.lines and self._balance_reason_text(report)))
        self._balance_export.setEnabled(True)

    @staticmethod
    def _balance_columns(keys: tuple[str, ...], *, narrow: bool = False) -> list[Column]:
        """أعمدة الميزان بالمفاتيح المطلوبة، بنفس الترتيب.

        المبالغ أرقام مش نصوص: الصيغة الوحيدة في `omni.format.numbers` بتكتب
        فاصلة آلاف ونقطة عشرية، والسالب بإشارة على الشمال.
        """
        titles = {
            "code": "shell.balance.columns.code",
            "account": "shell.balance.columns.account",
            "debit": "shell.balance.columns.debit",
            "credit": "shell.balance.columns.credit",
            "balance": "shell.balance.columns.balance",
        }
        columns: list[Column] = []
        for key in keys:
            if key == "account":
                # اسم الحساب بيتاخد مساحة أكبر: «ضريبة القيمة المضافة» مقصوصة
                # نص كلمة في ميزان مراجعة مش مقبولة.
                columns.append(Column(key, t(titles[key]), kind="text", align="start", prose=True))
            elif key == "code":
                # عمود ضيق: «رقم الحساب» كاملة بتتقص، و«رقم» بتقول نفس الحاجة.
                title = t("shell.balance.columns.code_short") if narrow else t(titles[key])
                columns.append(Column(key, title, kind="text", align="start"))
            else:
                columns.append(Column(key, t(titles[key]), kind="number", align="end", money=True))
        return columns

    def resizeEvent(self, event: Any) -> None:  # noqa: N802 - اسم Qt
        """الكارت الضيق بيعرض الأعمدة المهمة بس، بدل ما يمرّر أفقيًا ويقصّها."""
        super().resizeEvent(event)
        self._fit_balance_columns()

    def _fit_balance_columns(self) -> None:
        """اختار أعمدة الميزان على قد عرض الكارت، وبطّل الاختيار لو ما اتغيّرش."""
        narrow = self._balance_card.width() < BALANCE_NARROW_WIDTH
        if narrow == self._balance_narrow:
            return
        self._balance_narrow = narrow
        keys = BALANCE_NARROW_KEYS if narrow else BALANCE_COLUMN_KEYS
        self._balance_table.set_columns(self._balance_columns(keys, narrow=narrow))
        self._fill_balance_table()

    def _fill_balance_table(self) -> None:
        """املأ الجدول من الصفوف الكاملة، بالأعمدة اللي ظاهرة دلوقتي."""
        keys = BALANCE_NARROW_KEYS if self._balance_narrow else BALANCE_COLUMN_KEYS
        positions = [BALANCE_COLUMN_KEYS.index(key) for key in keys]
        rows = [
            {key: row[position] for key, position in zip(keys, positions, strict=True)}
            for row in self._balance_rows
        ]
        self._fill_table(self._balance_table, rows)

    @staticmethod
    def _balance_reason_text(report: TrialBalanceReport) -> str:
        """أسباب البنود غير العادية: أول تلاتة، كل واحد باسمه وسببه."""
        lines = [line for line in report.lines if line.reasons]
        if not lines:
            return ""
        shown = [
            f"{line.code + ' ' if line.code else ''}{line.name}: {' · '.join(line.reasons)}"
            for line in lines[:REASONS_SHOWN]
        ]
        more = len(lines) - len(shown)
        text = " · ".join(shown)
        return f"{text} · +{more}" if more > 0 else text

    def _balance_notes(self, report: TrialBalanceReport) -> str:
        """سطر الملاحظات: صف الإجمالي، الخلايا اللي مش أرقام، ومقارنة الفترة."""
        parts: list[str] = []
        if report.excluded_rows:
            parts.append(t("shell.balance.total_row", rows=report.excluded_rows))
        if report.unreadable:
            parts.append(t("shell.balance.unreadable", cells=report.unreadable))
        if report.period:
            parts.append(
                t(
                    "shell.balance.period",
                    change=f"{number_text(report.period['change'], 'money')}",
                    moved=report.period["moved_rows"],
                )
            )
        if report.unusual:
            parts.append(report.unusual[0])
        return " · ".join(parts)

    def export_balance(self, path: str | Path) -> Path | None:
        """اكتب نفس صفوف الشاشة بنفس ترتيبها في ملف إكسل."""
        if self._balance is None or not self._balance_rows:
            self._balance_note.setText(t("shell.balance.export_empty"))
            return None
        written = write_balance_xlsx(
            [t(key) for key in BALANCE_EXPORT_HEADERS],
            self._balance_rows,
            path,
            caption=t("shell.balance.sheet"),
            # كود الحساب واسمه والنوع والجانب والسبب نصوص؛ المدين والدائن
            # والرصيد أرقام يقدر العميل يجمّعها.
            text_columns=BALANCE_TEXT_COLUMNS,
        )
        self._balance_note.setText(t("shell.balance.export_done", name=written.name))
        return written

    # ----------------------------------------------------------------- display

    def set_depreciation(self, report: DepreciationReport, *, source: str = "") -> None:
        """اعرض تقرير إهلاك جاهزًا — نفس المسار اللي `load_assets` بيستخدمه."""
        self._depreciation = report
        self._fill_table(
            self._assets_table,
            [
                {
                    "index": position,
                    "asset": finding.asset_id,
                    "rule": finding.title_ar,
                    "basis": t("shell.depreciation.basis_book"),
                    # سطر طويل: القيمة من وحدة التنسيق، والتقسيم للقراءة بس.
                    "expected": ""
                    if finding.expected is None
                    else f"{number_text(finding.expected, 'money')}",
                    "booked": ""
                    if finding.booked is None
                    else f"{number_text(finding.booked, 'money')}",
                    "difference": (
                        ""
                        if finding.difference is None
                        else f"{number_text(finding.difference, 'money')}"
                    ),
                }
                for position, finding in enumerate(report.findings, start=1)
            ],
        )
        self._assets_summary.setToolTip(source)
        if report.clean:
            self._assets_summary.setText(
                t(
                    "shell.depreciation.clean",
                    assets=count_of(report.checked, "shell.depreciation.assets", latin=True),
                )
            )
        else:
            self._assets_summary.setText(
                t(
                    "shell.depreciation.summary",
                    assets=report.checked,
                    findings=len(report.findings),
                    total=f"{number_text(report.total_difference, 'money')}",
                )
            )
        self.scan_finished.emit(self._finding_count())

    def set_accruals(self, report: AccrualReport, *, source: str = "") -> None:
        """اعرض تقرير استحقاقات جاهزًا — نفس المسار اللي `load_accruals` بيستخدمه."""
        self._accruals = report
        self._fill_table(
            self._accruals_table,
            [
                {
                    "index": position,
                    "reference": finding.reference,
                    "account": finding.account,
                    "period": finding.period,
                    "rule": finding.title_ar,
                    # سطر طويل: القيمة من وحدة التنسيق، والتقسيم للقراءة بس.
                    "expected": ""
                    if finding.expected is None
                    else f"{number_text(finding.expected, 'money')}",
                    "actual": ""
                    if finding.actual is None
                    else f"{number_text(finding.actual, 'money')}",
                    "difference": (
                        ""
                        if finding.difference is None
                        else f"{number_text(finding.difference, 'money')}"
                    ),
                }
                for position, finding in enumerate(report.findings, start=1)
            ],
        )
        self._accruals_summary.setToolTip(source)
        if report.clean:
            self._accruals_summary.setText(
                t(
                    "shell.accruals.clean",
                    expenses=count_of(
                        report.expenses_checked, "shell.accruals.expenses", latin=True
                    ),
                    accruals=count_of(report.accruals_checked, "shell.accruals.items", latin=True),
                )
            )
        else:
            self._accruals_summary.setText(
                t(
                    "shell.accruals.summary",
                    findings=len(report.findings),
                    missing=f"{number_text(report.missing_total, 'money')}",
                    unreversed=f"{number_text(report.unreversed_total, 'money')}",
                    mismatch=f"{number_text(report.mismatch_total, 'money')}",
                )
            )
        self.scan_finished.emit(self._finding_count())

    def _finding_count(self) -> int:
        return len(self._depreciation.findings if self._depreciation else ()) + len(
            self._accruals.findings if self._accruals else ()
        )

    @staticmethod
    def _today() -> date:
        return datetime.now(UTC).date()

    @property
    def depreciation(self) -> DepreciationReport | None:
        """آخر تقرير إهلاك اتعرض، أو `None` قبل أول فحص."""
        return self._depreciation

    @property
    def balance(self) -> TrialBalanceReport | None:
        """آخر ميزان مراجعة اتعرض، أو `None` قبل أول فتح."""
        return self._balance

    @property
    def balance_rows(self) -> list[list[Any]]:
        """الصفوف اللي على الجدول، بالترتيب — للتصدير وللاختبار."""
        return self._balance_rows

    @property
    def accruals(self) -> AccrualReport | None:
        """آخر تقرير استحقاقات اتعرض، أو `None` قبل أول فحص."""
        return self._accruals
