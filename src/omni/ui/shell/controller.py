"""Assembling the shell around a window it does not own."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
import re
from typing import Any, Final, cast

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDockWidget,
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QStatusBar,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from omni.analysis.error_finder import find_errors
from omni.analysis.find_rows import count_rows, search_table
from omni.analysis.sort_rows import SortKey, grouped_table, sorted_table
from omni.assurance.engine import Severity, summarise
from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.commercial.demo import DemoSession
from omni.format.numbers import number_text
from omni.format.reasons import arabic_reason
from omni.imports.service import (
    ImportRequest,
    preview_measurement,
    supported_file_patterns,
)
from omni.reporting.statements_from_table import (
    customer_statement_from_table,
    trial_balance_from_table,
)
from omni.reporting.table_report import VatEvidence, build_from_table, write_report
from omni.reporting.templates import PROFESSIONS
from omni.samples import materialise
from omni.samples.projects import app_data_dir
from omni.trust import Provenance, kind_from_origin
from omni.ui.components.badges import Badge
from omni.ui.components.buttons import Button
from omni.ui.components.kpi import Kpi, KpiStrip
from omni.ui.components.labels import text as label_text
from omni.ui.components.qss import sheet_switcher_rules
from omni.ui.jobs import JobCancelledError, TaskRunner
from omni.ui.project_file import (
    Decision,
    ProjectFile,
    file_sha256,
    load_project,
    reviewer,
    save_project,
    verify_source,
)
from omni.ui.shell.analysis import AnalysisScreen
from omni.ui.shell.assurance_screen import AssuranceScreen
from omni.ui.shell.b_shell import (
    ACCOUNT_GROUPS,
    NAV_ITEMS,
    STEPS,
    SideNav,
    StepBar,
)
from omni.ui.shell.bank_screen import BankScreen
from omni.ui.shell.breadcrumbs import Breadcrumbs
from omni.ui.shell.clean_screen import CleanDialog
from omni.ui.shell.cross_source_screen import CrossSourceScreen
from omni.ui.shell.dashboard import DashboardScreen
from omni.ui.shell.dashboard_export import export_html
from omni.ui.shell.failures import user_reason
from omni.ui.shell.home import PREVIEW_ROWS as HOME_PREVIEW_ROWS
from omni.ui.shell.home import HomeScreen
from omni.ui.shell.import_screen import ImportScreen
from omni.ui.shell.jobs_center import JobCenter
from omni.ui.shell.month_end_screen import MonthEndScreen
from omni.ui.shell.notifications import NotificationCenter
from omni.ui.shell.palette import CommandPalette
from omni.ui.shell.pdf_excel_screen import PdfExcelScreen
from omni.ui.shell.review_screen import ReviewScreen
from omni.ui.shell.reviewers_screen import ReviewersScreen
from omni.ui.shell.ribbon import Ribbon
from omni.ui.shell.scope_note import refresh_scope_note
from omni.ui.shell.search import GlobalSearch, Hit
from omni.ui.shell.tab_policy import (
    PDF_TO_EXCEL_ENABLED,
    content_kind_label,
    layout_for_choice,
    nav_order,
    page_order,
)
from omni.ui.shell.table_columns_dialog import TableColumnsDialog
from omni.ui.shell.table_group_dialog import TableGroupDialog
from omni.ui.shell.table_search_dialog import TableSearchDialog
from omni.ui.shell.tax_screen import TaxScreen, ltr
from omni.ui.shell.templates_gallery import TemplateGallery
from omni.ui.shell.tour import GuidedTour
from omni.ui.shell.trust import ProvenancePopover
from omni.ui.widgets.chrome import Chip, ProjectBar
from omni.viz.aggregate import identifier
from omni.viz.models import MarkType

#: مطابقة ض.ق.م بتقارن تلات مصادر بالظبط.
_VAT_SOURCES = ("ledger", "filed", "invoices")


__all__ = ["Shell"]


#: Under this many seconds the elapsed figure keeps two decimals: "0.0" reads as unmeasured.
TENTH_DECIMAL_BELOW_S = 10.0


def report_filters(pdf_available: bool) -> str:
    """The save filter, with PDF only where a converter can actually make one.

    PDF is written by converting the Word file through LibreOffice. Offering the choice
    where `soffice` is missing would hand the reader a button that fails at the end, so
    the filter follows the machine (P12-03, DF-10).
    """
    filters = t("shell.controller.report_filters")
    if pdf_available:
        filters += ";;" + t("shell.controller.report_filter_pdf")
    return filters


def report_suffixes(pdf_available: bool) -> set[str]:
    """The extensions this machine can write a report as."""
    suffixes = {".docx", ".html", ".htm"}
    if pdf_available:
        suffixes.add(".pdf")
    return suffixes


def pdf_export_available() -> bool:
    """Whether this machine can turn the Word report into a PDF.

    The conversion is LibreOffice's; a machine without it cannot make a PDF, and the
    interface must not offer one there.
    """
    from omni.reporting.pdf import find_converter  # noqa: PLC0415 - one place decides

    return find_converter() is not None


def ask_dashboard_format(parent: Any) -> str | None:
    """اسأل عن صيغة اللوحة. PowerPoint معروض ومعلَّم إنه لسه، مش مخفي."""
    html_word = t("shell.dashboard_export.html")
    pptx_word = t("shell.dashboard_export.pptx") + " — " + t("shell.dashboard_export.pptx_soon")
    dialog = QInputDialog(parent)
    dialog.setWindowTitle(t("shell.controller.dashboard_title"))
    dialog.setLabelText(t("shell.controller.dashboard_pick"))
    dialog.setComboBoxItems([html_word, pptx_word])
    dialog.setComboBoxEditable(False)
    dialog.setOkButtonText(t("shell.controller.dashboard_ok"))
    dialog.setCancelButtonText(t("shell.controller.dashboard_cancel"))
    if not dialog.exec():
        return None
    chosen = str(dialog.textValue())
    if chosen == html_word:
        return chosen
    return None


def ask_template(parent: Any, titles: list[str]) -> str | None:
    """اسأل عن نوع التقرير في قايمة، وزراراتها عربي زي باقي الشاشة."""
    dialog = QInputDialog(parent)
    dialog.setWindowTitle(t("shell.controller.report_title"))
    dialog.setLabelText(t("shell.controller.report_pick"))
    dialog.setComboBoxItems(titles)
    dialog.setComboBoxEditable(False)
    dialog.setOkButtonText(t("shell.controller.report_ok"))
    dialog.setCancelButtonText(t("shell.controller.report_cancel"))
    if not dialog.exec():
        return None
    return str(dialog.textValue())


class _KindChip(Chip):
    """شيب نوع الملف: بيقول النوع، وبضغطة بيفتح اختيار النوع."""

    chosen = Signal(str)

    def __init__(self, parent: Any = None) -> None:
        """شيب فاضي بمينو فيه الأنواع الخمسة."""
        super().__init__("", "info", parent)
        self.setObjectName("ContentKindChip")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._menu = QMenu(self)
        for kind in ("accounting", "engineering", "text", "text_numbers", "unsure"):
            action = self._menu.addAction(content_kind_label(kind))
            action.triggered.connect(lambda _checked=False, choice=kind: self.chosen.emit(choice))

    def mousePressEvent(self, event: Any) -> None:  # noqa: N802 - اسم Qt
        """ضغطة واحدة تفتح اختيار النوع."""
        self._menu.popup(event.globalPosition().toPoint())


#: تبديل الشيت من القايمة مسلَّم: التحميل التاني اتقاس 0.07 ثانية على مصنف
#: تلات شيتات، والعيب اللي كان بيوقفه (`apply_load` بتستقبل Arrow وتقيس
#: `num_rows`) اتصلّح في `window.py`.
#: أكبر جدول بيتحلّل ميزانه وقت الفتح؛ الأكبر بيتحلّل عند فتح الشاشة.
BALANCE_EAGER_ROWS: Final[int] = 50_000

#: أقل عدد شيتات يخلي «صدّر كل الشيتات» متاح.
MIN_SHEETS_FOR_EXPORT: Final[int] = 2

SHEET_SWITCH_READY: Final = True

#: مفتاح كل شاشة وعنوانها في «كل التابات» — نفس عناوين الشريط بالحرف.
_TAB_TITLES: tuple[tuple[str, str], ...] = (
    ("dashboards", t("shell.tabs.dashboards")),
    ("analysis", t("shell.nav.analysis")),
    ("review", t("shell.nav.review")),
    ("assurance", t("shell.assurance.title")),
    ("bank", t("shell.bank.title")),
    ("cross_source", t("shell.cross_source.title")),
    ("reviewers", t("shell.reviewers.title")),
    ("month_end", t("shell.month_end.title")),
    ("tax", t("shell.tax.title")),
    # «PDF → إكسل» كان بيظهر في «كل التابات» بمفتاحه الخام (`pdf_excel`):
    # التاب موجود في `TABS` ومش في الخريطة دي، فالقايمة كانت بتكتب المفتاح.
    ("pdf_excel", t("shell.pdf_excel.title")),
)


class Shell(QObject):
    """Home tab, command palette, search, breadcrumbs, jobs and notices.

    ``install`` only adds things to the window it is given: a tab, a toolbar,
    two docks and one shortcut. It changes no existing widget and no
    signature, so a window without a shell behaves exactly as before.
    """

    #: The saved project's data file changed since the save: the reader chooses.
    changed_source = Signal(str)

    def __init__(
        self,
        window: QMainWindow,
        dataset_label: str,
        *,
        theme_name: str = "light",
        templates: list[dict[str, Any]] | None = None,
        previewer: Any = None,
        samples: list[dict[str, Any]] | None = None,
    ) -> None:
        """Remember the window and the project it shows."""
        super().__init__(window)
        self.window = window
        self.dataset_label = dataset_label
        #: اسم المستخدم لكل جدول داخلي (`src_2` → «ميزان 2025.xlsx»)، عشان
        #: القوايم ما تعرضش أسماء داخلية.
        self.table_labels: dict[str, str] = {}
        self.theme_name = theme_name
        self.templates_payload = list(templates or [])
        self.previewer = previewer
        self.samples = list(samples or [])
        self.home: HomeScreen | None = None
        self.search: GlobalSearch | None = None
        self.breadcrumbs: Breadcrumbs | None = None
        self.jobs: JobCenter | None = None
        self.notifications: NotificationCenter | None = None
        self.palette: CommandPalette | None = None
        self.templates: TemplateGallery | None = None
        self.import_screen: ImportScreen | None = None
        self.tour: GuidedTour | None = None
        self.provenance: ProvenancePopover | None = None
        self.toolbar: QToolBar | None = None
        self.notifications_dock: QDockWidget | None = None
        self.home_index: int = -1
        self.demo: DemoSession | None = None
        self._project_path: Path | None = None
        self._pending_project: ProjectFile | None = None
        self.demo_banner: Badge | None = None
        self.screens: dict[str, Any] = {}
        self.loader: TaskRunner | None = None
        self.load_state: dict[str, Any] = {}
        # الملف اللي طلب كلمة سر، مستني المستخدم يكتبها: (الملف، الجدول،
        # الورقة، البلوك).
        self._pending_password: tuple[Path, str, str | None, int] | None = None

    def _wire_grid_sort(self) -> int:
        """ضغطة رأس العمود بتروح لترتيب في الخيط الخلفي، مش لترتيب في الواجهة."""
        grid = getattr(self.window, "grid", None)
        signal = getattr(grid, "sort_requested", None)
        if signal is None:
            return 0
        signal.connect(self.sort_open_table)
        return 1

    def install(self) -> Shell:  # noqa: PLR0915,PLR0912 - one method builds the whole shell
        """Add the shell's parts to the window and wire them to each other."""
        self.home = HomeScreen(self.dataset_label, self.theme_name, self.window, self.samples)
        self.breadcrumbs = Breadcrumbs(self.theme_name, self.window)
        self.search = GlobalSearch(self.search_hits, self.theme_name, self.window)
        self.jobs = JobCenter(self.theme_name, self.window)
        self.notifications = NotificationCenter(self.theme_name, self.window)

        tabs = getattr(self.window, "tabs", None)
        if tabs is not None:
            self.home_index = tabs.insertTab(0, self.home, t("shell.common.home"))
            tabs.setCurrentIndex(self.home_index)
            self.import_screen = ImportScreen(
                self.previewer,
                self.theme_name,
                self.window,
                measurement_previewer=self._measurement_preview,
            )
            self.import_screen.import_requested.connect(self._on_import_requested)
            # الملف المقفول بكلمة سر: الحقل في الشاشة هو اللي بيرجّع الكلمة،
            # وبعدها بنحاول نفتح تاني — مفيش رسالة «تالف» على ملف سليم مقفول.
            self.import_screen.password_submitted.connect(self._on_password_submitted)
            # تاب «جداول المستند» بيتعمر لحظة المعاينة كمان، مش بعد التحميل بس:
            # محمد بيفتح الوورد ويشوف الفقرات، فكان لازم يشوف جداوله في نفس
            # اللحظة بدل ما يستنى استيراد.
            self.import_screen.preview_requested.connect(self._on_preview_requested)
            tabs.insertTab(1, self.import_screen, t("shell.common.import"))
            if self.templates_payload:
                self.templates = TemplateGallery(
                    self.templates_payload, self.theme_name, self.window
                )
                self.templates.template_chosen.connect(self.apply_template)
                tabs.insertTab(1, self.templates, t("shell.common.templates"))

        self.dashboard = DashboardScreen(self._grid_model(), self.theme_name, self.window)
        # The analysis screen answers a different question from the dashboard: what
        # the open table holds, column by column, with its anomalies and ranking. It
        # used to be the dashboard under another name, which is the defect this
        # screen and its own tab exist to end.
        self.analysis = AnalysisScreen(None, self.theme_name, self.window)
        # The review tab was a dock with a list and no record of why anything was
        # decided. It is now its own screen: a queue from the data itself, a reason
        # required for every decision, and a log of what was decided and why.
        self.review_screen = ReviewScreen(None, self.theme_name, self.window)
        # «الفحص والضمان» runs the assurance engine over the open table; it was a
        # nav entry with no screen behind it.
        self.assurance = AssuranceScreen(self.theme_name, self.window)
        # كشف البنك: المكتبة كانت مكتوبة ومسجّلة ومحدش بيوصلها. التاب ده هو الطريق.
        self.bank = BankScreen(self.theme_name, self.window)
        # «مقارنة المصادر» كانت محرك جاهز ومش موصول: نفس الرقم من إكسل ومن PDF،
        # والفرق بينهم صف بسطر.
        self.cross_source = CrossSourceScreen(self.theme_name, self.window)
        # «الخبراء المعتمدون»: قائمة الخبراء اللي بتتطبع على تسجيل الحزمة،
        # بتتقرا وتتعدّل من هنا مش من ملف على القرص.
        self.reviewers = ReviewersScreen(theme_name=self.theme_name, parent=self.window)
        # «الإهلاك» كان دالة في المكتبة ومش موصولة بأي شاشة: سجل الأصول بيتقرأ
        # من الملف، والفروق بتتعرض للمحاسب بدل ما يعيد الحساب بإيده.
        self.month_end = MonthEndScreen(self.theme_name, self.window)
        # «الضرائب»: الحساب الضريبي كان في المكتبة بس ومحمد ماكانش يوصله (DF-74).
        # الشاشة دي بتاخد البند والمبلغ والتاريخ، وبتعرض الناتج بمصدره — أو
        # بتقول «مش محسوب — محتاج قرار» بدل ما تعرض صفر.
        self.tax = TaxScreen(self.theme_name, self.window)
        # «PDF → إكسل»: محمد طلبها بالصوت — جداول من PDF لمصنف إكسل. الشاشة
        # بتعرض اللي اتلقى قبل ما تكتب حرف واحد في إكسل.
        self.pdf_excel = PdfExcelScreen(self.theme_name, self.window)
        self.pdf_excel.written.connect(lambda message: self.notify(message, "success"))
        # «تنظيف» في شريط المراحل: ثلاث أدوات بتعدّل الجدول، وكل واحدة منها
        # بتعرض خطتها قبل التنفيذ. الحوار مش تاب: تاب عاشر كان بيضيّق شريط
        # التابات ويقصّ أول الشاشة.
        self._clean_dialog: Any = None
        # بطاقات الأرقام فوق بتعدّ نتائج الضمان، فلازم تتحدّث بعد كل فحص.
        self.assurance.scan_finished.connect(lambda _count: self.update_kpis())
        # The dock's list and the screen show one queue: a decision on the screen
        # takes the item out of the dock too, so nothing is queued twice.
        drop = getattr(self.window, "drop_review_item", None)
        if drop is not None:
            self.review_screen.decision_made.connect(drop)
        # الطابور الفاضي بيدّي طريق حقيقي لشاشة الفحص، مش زرار بيفتح فراغ.
        self.review_screen.open_assurance.connect(
            lambda: self.show_tab(getattr(self, "assurance", None))
        )
        # القرار اللي مااتمّش بيقول سببه في نوتِس، مش في سطر صغير جوه الكارت.
        self.review_screen.refused.connect(lambda message: self.notify(message, "warning"))
        # القرار اللي بيتم من زرار الكارت بيقول إنه اتسجّل كمان: قبل كده كان
        # بيسيب أثر صغير في الكارت، واللي داس ماكانش متأكد إنه حصل حاجة.
        self.review_screen.decision_made.connect(
            lambda row, _column, accepted: self.notify(
                t(
                    "shell.review.decided",
                    verdict=t("shell.review.accepted" if accepted else "shell.review.rejected"),
                    row=row + 1,
                ),
                "success",
            )
        )
        # نفس القاعدة على شاشة الفحص: زرار الفحص بيقول ليه ماتشغّلش.
        self.assurance.refused.connect(lambda message: self.notify(message, "warning"))
        if self.import_screen is not None:
            self.import_screen.refused.connect(lambda message: self.notify(message, "warning"))
        self.cross_source.refused.connect(lambda message: self.notify(message, "warning"))
        engines = getattr(self.window, "engines", None)
        if engines is not None:
            engines.refused.connect(lambda message: self.notify(message, "warning"))
        if tabs is not None:
            tabs.addTab(self.dashboard, t("shell.tabs.dashboards"))
            tabs.addTab(self.analysis, t("shell.nav.analysis"))
            tabs.addTab(self.review_screen, t("shell.nav.review"))
            tabs.addTab(self.assurance, t("shell.assurance.title"))
            tabs.addTab(self.bank, t("shell.bank.title"))
            tabs.addTab(self.cross_source, t("shell.cross_source.title"))
            tabs.addTab(self.reviewers, t("shell.reviewers.title"))
            tabs.addTab(self.month_end, t("shell.month_end.title"))
            tabs.addTab(self.tax, t("shell.tax.title"))
            # «PDF → إكسل» مقفول لحد ما يبقى موثوق: الكود موجود، والعرض مش.
            if PDF_TO_EXCEL_ENABLED:
                tabs.addTab(self.pdf_excel, t("shell.pdf_excel.title"))
            # مفتاح كل شاشة في الشريط: التصنيف بيرتّب دي، و«كل التابات» بتوصلها.
            self._tabs = tabs
            self._tab_widgets = {
                "dashboards": self.dashboard,
                "analysis": self.analysis,
                "review": self.review_screen,
                "assurance": self.assurance,
                "bank": self.bank,
                "cross_source": self.cross_source,
                "reviewers": self.reviewers,
                "month_end": self.month_end,
                "tax": self.tax,
                "pdf_excel": self.pdf_excel,
            }
            self._needs_navigation_tabs = True
            # «اللوحات» opens the dashboard that reads the open table. The
            # design mock's own screen (views.dashboards.DashboardsScreen) is
            # not in this strip: it carried four figures written into the code,
            # and a reader takes a figure on that screen for their own books.
            # It comes back when it draws from the engine, not before.
            tabs.currentChanged.connect(self._apply_focus_mode)

        # لوحة «بعد الاستيراد»: كل زرار بيروح لأداة موجودة فعلًا. اللي لسه
        # مش مبني بيقول إنه مش متاح بدل ما يفتح فراغ.
        panel = getattr(self.window, "post_import", None)
        if panel is not None:
            panel.action.connect(self._on_post_import_action)

        self.side_nav = SideNav(self.window)
        self.side_nav.set_account_rows(self._account_rows())
        self.side_nav.account_filter.connect(self.side_nav.filter_accounts)
        self.side_nav.navigate.connect(self.navigate_side)
        # Its own toolbar rather than a dock: a dock in the right area gets
        # tabified behind the jobs and provenance panels, and the design's side
        # bar is always visible at the edge.
        nav_bar = QToolBar(t("shell.controller.sidebar_toolbar"), self.window)
        nav_bar.setObjectName("sideNavBar")
        nav_bar.setMovable(False)
        nav_bar.setOrientation(Qt.Orientation.Vertical)
        nav_bar.addWidget(self.side_nav)
        self.window.addToolBar(Qt.ToolBarArea.RightToolBarArea, nav_bar)
        self.side_nav_bar = nav_bar

        self.steps = StepBar(self.window)
        # شريط المراحل بيوصل لشاشات حقيقية، مش زينة.
        # الشريط مؤشر تقدّم: الضغط عليه مابيودّيش حتة، عشان مايبقاش مدخل تالت
        # لنفس الشاشتين اللي في الشريط والقائمة.
        step_row = QToolBar(t("shell.controller.steps_toolbar"), self.window)
        step_row.setObjectName("stepBarRow")
        step_row.setMovable(False)
        step_row.addWidget(self.steps)
        self.window.addToolBar(Qt.ToolBarArea.TopToolBarArea, step_row)
        self.step_row = step_row

        # The KPI strip belongs to the shell, not to the home screen: the design
        # carries it on every screen, and a strip that disappears with the tab
        # leaves the screens below it looking bare. It is the component
        # library's strip, so its cards, spacing and type come from the design.
        self.kpi = KpiStrip([], self.theme_name, self.window)
        # The home screen still builds its own strip for its own layout; the
        # shell shows the one strip, so the second one stays out of sight.
        home_strip = getattr(self.home, "kpi", None)
        if home_strip is not None:
            home_strip.setVisible(False)
        # رأس العمود بيطلب ترتيب، والتنفيذ في الخيط الخلفي.
        self._wire_grid_sort()

        # شريط المشروع من التصميم: كان مبنيًا من Phase 13B وعمره ما اتضاف لنافذة،
        # فالقارئ كان شايف عنوان وبريد كرامب ومفيش مشروع. بيتحط في صفّه الخاص فوق
        # شريط العنوان عشان ما يزاحمش البريد كرامب على نفس السطر.
        self.project_bar = ProjectBar(
            self.dataset_label, t("shell.project.ready"), "project", self.window
        )
        self.project_bar.setObjectName("ProjectBar")
        project_row = QToolBar(t("shell.controller.project_toolbar"), self.window)
        project_row.setObjectName("projectBarRow")
        project_row.setMovable(False)
        project_row.addWidget(self.project_bar)
        self.window.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        self.window.addToolBar(Qt.ToolBarArea.TopToolBarArea, project_row)
        self.project_row = project_row

        self.toolbar = QToolBar(t("shell.controller.shell_title"), self.window)
        self.toolbar.setObjectName("shellBar")
        self.toolbar.setMovable(False)
        self.toolbar.addWidget(self.breadcrumbs)
        # The search box belongs on the command row: alone on the bar below the
        # breadcrumbs it looked like a field floating in the middle of the page.
        command_bar = self.window.findChild(QToolBar, "commandBar")
        self.command_bar = command_bar
        if command_bar is not None:
            command_bar.addSeparator()
            command_bar.addWidget(self.search)
        else:
            self.toolbar.addSeparator()
            self.toolbar.addWidget(self.search)
        # Its own row: sharing one row with the command bar squeezed both
        # toolbars until the left-hand items were cut off mid-word.
        self.window.addToolBarBreak(Qt.ToolBarArea.TopToolBarArea)
        self.window.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.toolbar)

        tour_action = QAction(t("shell.common.tour"), self.window)
        tour_action.setShortcut(QKeySequence("F1"))
        tour_action.triggered.connect(self.start_tour)
        self.window.addAction(tour_action)

        next_tab = QAction(t("shell.common.next_tab"), self.window)
        next_tab.setShortcut(QKeySequence("Ctrl+Tab"))
        next_tab.triggered.connect(lambda: self.cycle_tab(1))
        self.window.addAction(next_tab)
        previous_tab = QAction(t("shell.common.previous_tab"), self.window)
        previous_tab.setShortcut(QKeySequence("Ctrl+Shift+Tab"))
        previous_tab.triggered.connect(lambda: self.cycle_tab(-1))
        self.window.addAction(previous_tab)

        palette_action = QAction(t("shell.common.command_palette"), self.window)
        palette_action.setShortcut(QKeySequence("Ctrl+K"))
        palette_action.triggered.connect(self.open_palette)
        self.window.addAction(palette_action)

        # Both right-hand panels are asked for, not shown at start: open, they
        # took 600 of the window's 1440 pixels and squeezed every screen into a
        # narrow column with the empty area beside it.
        self.jobs_dock = self._add_dock(
            t("shell.common.jobs_center"), self.jobs, Qt.DockWidgetArea.RightDockWidgetArea
        )
        self.jobs_dock.setVisible(False)
        self._add_left_column()
        self.provenance = ProvenancePopover(self.theme_name, self.window)
        self.provenance_dock = self._add_dock(
            t("shell.common.source_of_number"),
            self.provenance,
            Qt.DockWidgetArea.RightDockWidgetArea,
        )
        self.provenance_dock.setVisible(False)

        self.provenance.heading.setVisible(False)
        self.update_kpis()
        provenance_action = QAction(t("shell.common.source_of_number"), self.window)
        provenance_action.setShortcut(QKeySequence("Ctrl+Shift+P"))
        provenance_action.triggered.connect(
            lambda: self.show_provenance(self.provenance_for_selection())
        )
        self.window.addAction(provenance_action)

        self.ribbon = self._install_ribbon()
        self._add_data_card_tools()
        # رقم واحد للصفوف: بطاقة «الصفوف المحمّلة» بتتبع الفلتر زي شريط الحالة
        # وزي سطر المدى، وإلا بيفضل على ١٤٨ والفلتر شايل ١٩.
        filter_row = getattr(getattr(self.window, "grid", None), "filter_row", None)
        if filter_row is not None:
            filter_row.filter_changed.connect(lambda *_: self.update_kpis())
        if tabs is not None:
            # The ribbon carries the tabs now, and two strips of tabs on one
            # screen printed the same words twice. The tabs themselves stay: the
            # screens are still there and the ribbon reaches every one of them.
            tabs.tabBar().setVisible(False)
        if getattr(self, "_needs_navigation_tabs", False):
            # بعد ما شريط الملف اتبنى: الشيب بيسكن جواه.
            self._build_navigation_tabs()
        self.home.action_chosen.connect(self._on_home_action)
        self.home.sample_chosen.connect(self._on_sample_chosen)
        self.breadcrumbs.segment_clicked.connect(self._on_segment)
        self.search.hit_chosen.connect(self._on_hit)
        self.refresh_breadcrumbs()
        # One row of notifications should not own half the column: capped, the
        # panel stops at its content and the queue below it is reachable.
        return self

    def _build_navigation_tabs(self) -> None:
        """الشيب اللي بيقول نوع الملف — ظاهر على كل الصفحات.

        «كل التابات» اتشال بقرار محمد (2026-12-22): القائمة اليمين للشاشات
        والشريط للصفحات، والقائمة اللي كانت بتسرد كل الشاشات كانت بتلبّس عليه.
        كل شاشة في ``TABS`` ليها مدخل واحد واضح: عنصر في القائمة، أو صفحة في
        الشريط، أو «اللوحات»/«المحرّكات» جوه صفحة التحليل.
        """
        # الشيب في صف شريط الملف، وبيظهر لما يكون فيه ملف مفتوح بس.
        bar = getattr(self, "project_bar", None)
        if bar is not None:
            self.kind_chip = _KindChip(bar)
            self.kind_chip.chosen.connect(self.apply_content_kind)
            bar.chip_row.addWidget(self.kind_chip)
        self.kind_chip.setVisible(False)
        self.apply_content_kind("unsure")

    def file_display_name(self) -> str:
        """اسم الملف اللي البرنامج شغال عليه، أو اسم الجدول لو مش من ملف.

        «جدول داخلي» كانت بتتقال على أي جدول مش من ملف، وسطر النطاق كان بيقول
        «على الملف المفتوح: جدول داخلي» والمستخدم مش عارف الشاشة بتقرا إيه.
        اسم الجدول موجود، فبيتقال.
        """
        name = getattr(self, "_loaded_file_name", "")
        if name:
            return str(name)
        table = str((getattr(self, "load_state", {}) or {}).get("table") or "")
        if not table:
            model = getattr(getattr(self, "window", None), "_model", None)
            table = str(getattr(model, "source", "") or getattr(model, "_source", "") or "")
        return table or t("shell.file_context.internal")

    def classify_open_document(self, model: Any) -> Any:
        """نوع المستند المحاسبي من نفس الجدول المفتوح (أعمدة + أرقام)."""
        try:
            import polars as pl  # noqa: PLC0415 - عند الحاجة بس

            from omni.analysis.derived import without_derived  # noqa: PLC0415
            from omni.analysis.document_kind import classify_document  # noqa: PLC0415

            source = str(getattr(model, "source", "") or "")
            if not source:
                return None
            query = 'SELECT * FROM "{}" LIMIT 500'.format(source.replace('"', '""'))  # noqa: S608
            frame = pl.from_arrow(model.connection.execute(query).arrow())
            if not isinstance(frame, pl.DataFrame):
                return None
            return classify_document(without_derived(frame))
        except Exception:
            return None

    def apply_document_kind(self, classification: Any) -> str:
        """اكتب نوع المستند في شيب الملف، أو سيب شيب النوع العام لو مش متأكد."""
        chip = getattr(self, "kind_chip", None)
        if chip is None:
            return ""
        self._document_kind = classification
        if classification is None or not getattr(classification, "sure", False):
            layout = getattr(self, "_content_layout", None)
            if layout is not None:
                chip.setText(layout.chip)
            return str(chip.text())
        from omni.analysis.document_kind import label_for  # noqa: PLC0415

        chip.setText(t("shell.controller.chip_prefix", label=label_for(classification)))
        return str(chip.text())

    def apply_kind_analysis(self, model: Any, classification: Any) -> str:
        """تحليل نوع المستند على الجدول المستورد: كارت للنوع، واتجاه للفلوس.

        الترتيب مقصود: الفاتورة والعقد ليهم حساباتهم الخاصة مهما كان عدد
        الصفوف؛ وبعدهم الجدول اللي فيه **سطر واحد** مستند مفرد (شيك/إذن صرف/
        إيصال) مش دفتر بنود؛ وبعدهم البنود. النوع اللي مش متأكد منه ما بيعملش
        حاجة: الكارت بيتخفي بدل ما يعرض تحليل غلط.
        """
        analysis = getattr(self, "analysis", None)
        if analysis is None:
            return ""
        sure = classification is not None and getattr(classification, "sure", False)
        kind = str(getattr(classification, "kind", "")) if sure else ""
        if kind in {"expenses", "revenues"}:
            analysis.set_money_direction("expense" if kind == "expenses" else "revenue")
            analysis.clear_kind_report()
            return kind
        from omni.analysis.document_kind import DOCUMENT_LABELS  # noqa: PLC0415

        frame = self._open_frame(model)
        if frame is None:
            analysis.clear_kind_report()
            return ""
        report: Any = None
        label = ""
        chosen = ""
        from omni.analysis.single_document import MAX_DOCUMENT_ROWS  # noqa: PLC0415

        if kind == "invoice":
            from omni.analysis.invoice_table import analyse_invoice_table  # noqa: PLC0415

            report, label, chosen = analyse_invoice_table(frame), DOCUMENT_LABELS[kind], kind
        elif kind == "contract":
            from omni.analysis.contract_table import analyse_contract_table  # noqa: PLC0415

            report, label, chosen = analyse_contract_table(frame), DOCUMENT_LABELS[kind], kind
        elif frame.height <= MAX_DOCUMENT_ROWS:
            from omni.analysis.single_document import analyse_single_document  # noqa: PLC0415

            report = analyse_single_document(frame)
            label, chosen = t("shell.kind_card.single"), "single_document"
        elif kind == "line_items":
            from omni.analysis.line_items_table import (  # noqa: PLC0415
                analyse_line_items_table,
            )

            report = analyse_line_items_table(frame)
            label, chosen = DOCUMENT_LABELS[kind], kind
        if report is None or not getattr(report, "usable", False):
            analysis.clear_kind_report()
            return ""
        analysis.show_kind_report(chosen, label, report)
        if chosen == "single_document":
            # المستند المفرد نوعه مش معروف للمصنّف، فالشاشة بتفتح على «البيانات»
            # والكارت مستخبي في تاب تاني. الكارت هو التحليل، فبياخد الشاشة.
            self.promote_tab("analysis")
        return chosen

    def _open_frame(self, model: Any) -> Any:
        """الجدول المفتوح كإطار polars، أو None لو مقدرناش نقراه."""
        try:
            import polars as pl  # noqa: PLC0415 - عند الحاجة بس

            from omni.analysis.derived import without_derived  # noqa: PLC0415

            source = str(getattr(model, "source", "") or "")
            if not source:
                return None
            query = 'SELECT * FROM "{}"'.format(source.replace('"', '""'))  # noqa: S608
            frame = pl.from_arrow(model.connection.execute(query).arrow())
            if not isinstance(frame, pl.DataFrame):
                return None
            return without_derived(frame)
        except Exception:
            return None

    def promote_tab(self, key: str) -> str:
        """افتح تاب من غير ما تنقله.

        كان اسمه «قدّم تاب لأول الشريط»، و`moveTab` كانت بتنقل الشاشة لأول
        الشريط على كل ملف بيتفتح — فاللي اتعوّد على مكان تاب كان بيلاقيه اتنقل
        (DF-285). اللي بيتغيّر بقى التحديد بس.
        """
        tabs = getattr(self, "_tabs", None)
        widgets = getattr(self, "_tab_widgets", {})
        widget = widgets.get(key) if isinstance(widgets, dict) else None
        if tabs is None or widget is None:
            return ""
        index = tabs.indexOf(widget)
        if index < 0:
            return ""
        tabs.setCurrentIndex(index)
        return key

    def apply_document_tab(self, classification: Any) -> str:
        """افتح تاب التحليل اللي نوع المستند بيطلبه — من غير ما تنقله.

        القاعدة: مفيش تاب بيتشال، ومفيش تاب بيتنقل، والتصنيف اللي مش متأكد ما
        بيفتحش حاجة. اللي بيتغيّر: التاب اللي بيفتح (DF-285). التحليل نفسه
        بيتحسب من الجدول المستورد (`_point_balance_at_model` للميزان)، فمفيش
        استيراد تاني.
        """
        if classification is None or not getattr(classification, "sure", False):
            return ""
        from omni.ui.shell.tab_policy import document_tab_for  # noqa: PLC0415

        key = document_tab_for(getattr(classification, "kind", None))
        if key is None:
            return ""
        tabs = getattr(self, "_tabs", None)
        widgets = getattr(self, "_tab_widgets", {})
        widget = widgets.get(key) if isinstance(widgets, dict) else None
        if tabs is None or widget is None:
            return ""
        index = tabs.indexOf(widget)
        if index < 0:
            return ""
        tabs.setCurrentIndex(index)
        return key

    def open_table_profile(self, model: Any) -> tuple[Any, Any]:
        """نوع الجدول المفتوح وتوصيف أعمدته، من صفوفه نفسها.

        بيقرا عيّنة (٥٠٠ صف) مرة واحدة، والتصنيف والافتراضيات بيقروا منها
        الاتنين. أي فشل قراية معناه «مش متأكد» وتوصيف فاضي — مفيش تخمين،
        ومفيش تعطيل للفتح عشان التصنيف.
        """
        try:
            import polars as pl  # noqa: PLC0415 - عند الحاجة بس

            from omni.analysis.content_kind import classify_frame  # noqa: PLC0415
            from omni.analysis.derived import without_derived  # noqa: PLC0415
            from omni.analysis.profile import profile_frame  # noqa: PLC0415

            source = str(getattr(model, "source", "") or "")
            if not source:
                return "unsure", None
            # اسم الجدول جاي من الشبكة نفسها، ومهروب بالتنصيص.
            query = 'SELECT * FROM "{}" LIMIT 500'.format(source.replace('"', '""'))  # noqa: S608
            frame = pl.from_arrow(model.connection.execute(query).arrow())
            if not isinstance(frame, pl.DataFrame):
                return "unsure", None
            # النوع بيتقال على أعمدة الملف، مش على العمود المشتق اللي إحنا ضفناه.
            original = without_derived(frame)
            return classify_frame(original).kind, profile_frame(original)
        except Exception:
            return "unsure", None

    def apply_screen_defaults(self, model: Any, kind: Any, profile: Any) -> None:
        """كل تاب يفتح على الحاجة المفيدة لنوع الملف، مش نفس الحاجة للكل."""
        from omni.ui.shell.tab_policy import defaults_for  # noqa: PLC0415

        priority = defaults_for(kind).get("priority", ())
        analysis = getattr(self, "analysis", None)
        if analysis is not None and priority and hasattr(analysis, "set_priority"):
            analysis.set_priority(priority)
        dashboard = getattr(self, "dashboard", None)
        if dashboard is None or not hasattr(dashboard, "set_defaults"):
            return
        money = [item.name for item in getattr(profile, "profiles", ()) if item.kind == "money"]
        numeric = [str(name) for name in getattr(model, "numeric_columns", lambda: [])()]
        texts = [str(name) for name in getattr(model, "columns", []) if str(name) not in numeric]
        measure = (money or numeric or [""])[0]
        dashboard.set_defaults(texts[0] if texts else "", measure)

    def classify_open_table(self, model: Any) -> str:
        """نوع محتوى الجدول المفتوح، من صفوفه نفسها.

        بيقرا عيّنة من الجدول (٥٠٠ صف) ويصنّفها. أي فشل قراية معناه «مش
        متأكد» — مفيش تخمين، ومفيش تعطيل للفتح عشان التصنيف.
        """
        try:
            import polars as pl  # noqa: PLC0415 - عند الحاجة بس

            from omni.analysis.content_kind import classify_frame  # noqa: PLC0415
            from omni.analysis.derived import without_derived  # noqa: PLC0415

            source = str(getattr(model, "source", "") or "")
            if not source:
                return "unsure"
            # الاسم بتيجي من الجدول اللي الشبكة بتقرا منه، ومتحاط بين علامتي
            # تنصيص عشان أي مسافة في الاسم ما تتقراش كأمر.

            query = 'SELECT * FROM "{}" LIMIT 500'.format(source.replace('"', '""'))  # noqa: S608
            frame = pl.from_arrow(model.connection.execute(query).arrow())
            if not isinstance(frame, pl.DataFrame):
                return "unsure"
            return classify_frame(without_derived(frame)).kind
        except Exception:
            return "unsure"

    def open_screen(self, key: str) -> bool:
        """افتح شاشة بمفتاحها من التسعة، من أي مكان."""
        screen = getattr(self, "_tab_widgets", {}).get(key)
        if screen is None:
            return False
        return bool(self.show_tab(screen))

    def apply_content_kind(self, kind: Any) -> None:
        """رتّب الشاشات على نوع الملف — ومفيش تاب بيتشال."""
        layout = layout_for_choice(kind)
        self._content_layout = layout
        chip = getattr(self, "kind_chip", None)
        if chip is not None:
            chip.setText(layout.chip)
            # النوع بيتقال لما يكون فيه ملف مفتوح: شريط بيقول «مفيش ملف مفتوح»
            # وجنبه «الملف ده: محاسبي» تناقض.
            bar = getattr(self.window, "file_context", None)
            chip.setVisible(bool(getattr(bar, "_loaded", False)))
        # الصف الظاهر والقائمة الشمال: نفس ترتيب النوع، مش قائمة مخفية.
        ribbon = getattr(self, "ribbon", None)
        if ribbon is not None:
            ribbon.set_page_order(page_order(layout.kind))
        side = getattr(self, "side_nav", None)
        if side is not None:
            side.set_order(nav_order(layout.kind))
        self._tab_layout = layout
        tabs = getattr(self, "_tabs", None)
        widgets = getattr(self, "_tab_widgets", {})
        if tabs is None or not widgets:
            return
        # الترتيب ثابت (DF-285): الشريط ما بيعيدش ترتيب نفسه تحت إيد المستخدم.
        # اللي بيتغيّر مع نوع الملف هو التاب اللي بيفتح، مش مكان التابات.
        # كان فيه هنا حلقة `moveTab` بتعيد ترتيب الشاشات على كل فتح ملف،
        # فاللي اتعوّد على مكان تاب معيّن كان بيلاقيه اتنقل.
        # مفيش تغيير للتحديد هنا: التاب اللي بيفتح بيتحدد مع فتح الملف
        # (`apply_document_tab`)، والشل بيفتح على «الرئيسية» من غير ما يقفز.
        self._tab_layout = layout

    def _install_ribbon(self) -> Ribbon:  # noqa: PLR0915 - one method builds the strip
        """The design's top strip: five tabs, each with its own row of commands.

        Every button carries a key, and ``_on_ribbon_command`` answers it with an
        operation the window already has. A key with nothing behind it would put
        a button on the screen that does nothing when it is pressed.
        """
        ribbon = Ribbon(self.window)
        for key, title in (
            ("home", t("shell.nav.home")),
            ("data", t("shell.nav.data_short")),
            ("analysis", t("shell.nav.analysis")),
            ("review", t("shell.nav.review")),
            ("reports", t("shell.nav.report")),
        ):
            ribbon.add_page(key, title)

        screens = ribbon.add_group("home", t("shell.ribbon.screens"))
        screens.add_button("home_screen", t("shell.nav.home"), t("shell.ribbon.screens_tip"))
        screens.add_button(
            "templates_screen", t("shell.common.templates"), t("shell.ribbon.templates_tip")
        )
        screens.add_button("import_screen", t("shell.steps.import"), t("shell.ribbon.import_tip"))
        project = ribbon.add_group("home", t("shell.common.project"))
        project.add_button("import", t("shell.import.title"), t("shell.ribbon.import_file_tip"))
        project.add_button("refresh", t("shell.ribbon.refresh"), t("shell.ribbon.refresh_tip"))
        project.add_button("last_row", t("shell.ribbon.last_row"), t("shell.ribbon.last_row_tip"))
        view = ribbon.add_group("home", t("shell.ribbon.view"))
        view.add_button("theme", t("shell.ribbon.theme"), t("shell.ribbon.theme_tip"))
        view.add_button("copy", t("shell.ribbon.copy_cell"), t("shell.ribbon.copy_cell_tip"))
        view.add_button("search", t("shell.ribbon.search"), t("shell.ribbon.search_tip"))
        # الكتالوج بيتقفل لوحده تحت ١١٠٠px؛ الزرار بيرجّعه في أي وقت.
        view.add_button("catalog", t("shell.ribbon.catalog"), t("shell.ribbon.catalog_tip"))

        table = ribbon.add_group("data", t("shell.ribbon.table"))
        table.add_button("filter", t("shell.ribbon.filter"), t("shell.ribbon.filter_tip"))
        table.add_button("pin", t("shell.ribbon.pin"), t("shell.ribbon.pin_tip"))
        table.add_button(
            "clear_filters", t("shell.ribbon.clear_filters"), t("shell.ribbon.clear_filters_tip")
        )
        # «حدّد وصدّر»: تحديد بالشرط، و«صدّر المحدد»: الصفوف اللي بالماوس.
        # الاتنين بيفتحوا جدول جديد، والجدول اللي محمد شغال عليه ما بيتغيّرش.
        table.add_button(
            "select_export",
            t("shell.ribbon.select_export"),
            t("shell.ribbon.select_export_tip"),
        )
        table.add_button(
            "export_selected",
            t("shell.ribbon.export_selected"),
            t("shell.ribbon.export_selected_tip"),
        )
        # فصل/دمج: النتيجة بترجع لنفس مساحة الشغل، مش ملف على الرصيف.
        table.add_button("split", t("shell.ribbon.split"), t("shell.ribbon.split_tip"))
        table.add_button("merge", t("shell.ribbon.merge"), t("shell.ribbon.merge_tip"))
        table.add_button(
            "export", t("shell.ribbon.export_excel"), t("shell.ribbon.export_excel_tip")
        )
        table.add_button(
            "export_all_sheets",
            t("shell.ribbon.export_all_sheets"),
            t("shell.ribbon.export_all_sheets_tip"),
        )
        table.add_button(
            "export_report",
            t("shell.ribbon.export_report"),
            t("shell.ribbon.export_report_tip"),
        )

        # تقريرين محاسبين من نفس الجدول المفتوح: `reporting/statements.py` كان
        # بيسيب الأرقام جاهزة على الرف ومحمد مش قادر يوصله من الشاشة.
        # الأوامر الأقل استخدامًا في «المزيد»: الشريط ثابت العرض، والقائمة
        # بتخلّي كل حاجة متاحة من غير شريط تمرير ومن غير ما الشريط يوسّع النافذة.
        more = table.add_menu(t("shell.ribbon.more"))
        more.add_button(
            "trial_balance",
            t("shell.ribbon.trial_balance"),
            t("shell.ribbon.trial_balance_tip"),
        )
        more.add_button(
            "account_statement",
            t("shell.ribbon.account_statement"),
            t("shell.ribbon.account_statement_tip"),
        )
        more.add_button(
            "cross_source",
            t("shell.ribbon.cross_source"),
            t("shell.ribbon.cross_source_tip"),
        )
        more.add_button(
            "dashboard_export",
            t("shell.ribbon.dashboard_export"),
            t("shell.ribbon.dashboard_export_tip"),
        )
        # PDF → إكسل: مش على الملف المفتوح — بياخد ملفه من نفسه. مكانه في
        # «المزيد» عشان شريط 1366 ما يوسّعش؛ والتاب والقايمة الجانبية بيوصلوه.
        if PDF_TO_EXCEL_ENABLED:
            more.add_button(
                "pdf_excel",
                t("shell.ribbon.pdf_excel"),
                t("shell.ribbon.pdf_excel_tip"),
            )
        move = ribbon.add_group("data", t("shell.ribbon.move"))
        move.add_button(
            "clean",
            t("shell.ribbon.clean"),
            t("shell.ribbon.clean_tip"),
        )
        move.add_button(
            "find_errors",
            t("shell.ribbon.find_errors"),
            t("shell.ribbon.find_errors_tip"),
        )
        move.add_button(
            "dedup",
            t("shell.ribbon.dedup"),
            t("shell.ribbon.dedup_tip"),
        )
        move.add_button(
            "find_rows",
            t("shell.ribbon.find_rows"),
            t("shell.ribbon.find_rows_tip"),
        )
        move.add_button(
            "group",
            t("shell.ribbon.group"),
            t("shell.ribbon.group_tip"),
        )
        move.add_button(
            "columns",
            t("shell.ribbon.columns"),
            t("shell.ribbon.columns_tip"),
        )
        move.add_button(
            "sort",
            t("shell.ribbon.sort"),
            t("shell.ribbon.sort_tip"),
        )
        move.add_button(
            "cancel_sort",
            t("shell.ribbon.cancel_sort"),
            t("shell.ribbon.cancel_sort_tip"),
        )
        move.add_button(
            "restore_order",
            t("shell.ribbon.restore_order"),
            t("shell.ribbon.restore_order_tip"),
        )
        # الشريط على سقفه (1000px على لابتوب)، فأربعة من الخمسة في «المزيد»
        # في نفس المجموعة، و«ترتيب» ظاهر لأن محمد طلبه زرار. القياس: 906px.
        # «شيل التكرار» مدخل مباشر في «المزيد» جنب «نظّف»: قبل كده كان جوه
        # حوار «نظّف» بس، فاللي بيدوّر عليه ما كانش بيلاقيه.
        # «نظّف» ظاهر، وأقل أمرين استخدامًا (أول/آخر الصف) نزلوا «المزيد» عشان
        # الشريط يفضل تحت سقف اللابتوب (1000px). القياس: 941px.
        for key in (
            "find_errors",
            "dedup",
            "find_rows",
            "group",
            "columns",
            "cancel_sort",
            "restore_order",
        ):
            move.park(key, t("shell.ribbon.more"))
        move.add_button("top", t("shell.ribbon.first_row"), t("shell.ribbon.first_row_tip"))
        move.add_button("bottom", t("shell.ribbon.last_row"), t("shell.ribbon.bottom_tip"))
        # تصدير المحدد بندّين (اختيار وتصدير) نزلوا «المزيد» عشان «نظّف» يقعد
        # ظاهر والشريط يفضل تحت سقف اللابتوب (1000px). الاتنين لسه متاحين.
        for key in ("select_export", "export_selected"):
            table.park(key, t("shell.ribbon.more"))
        # «قارن نسختين» قعد في «المزيد» جوه مجموعة الجدول: مجموعة سابعة في
        # الشريط كانت بتوسّعه لـ1046px على لابتوب 1000px، والحارس منعها.
        table.add_button(
            "compare_versions",
            t("shell.ribbon.compare_versions"),
            t("shell.ribbon.compare_versions_tip"),
        )
        table.park("compare_versions", t("shell.ribbon.more"))
        table.add_button(
            "explain_values",
            t("shell.ribbon.explain_values"),
            t("shell.ribbon.explain_values_tip"),
        )
        table.park("explain_values", t("shell.ribbon.more"))
        # على خط ١٢px الصفحة بقت ١٠٢٣px والسقف ١٠٠٠: «صدّر كل الشيتات» أطول
        # زرار فيها (١٠٢px) وبينزل «المزيد». المساحة بتتحل بالنقل مش بالتصغير.
        table.park("export_all_sheets", t("shell.ribbon.more"))

        views = ribbon.add_group("analysis", t("shell.ribbon.views"))
        # «اللوحات» زرار واحد جوه صفحة التحليل، بدل ما كانت صفحة في القائمة.
        views.add_button("dashboard", t("shell.nav.dashboards"), t("shell.ribbon.dashboard_tip"))
        # «المحرّكات» تاب كان موجود في النافذة ومفيش أي طريق ظاهر ليه غير
        # Ctrl+Tab. مكانه الطبيعي جنب التحليل: بيشتغل على نفس الجدول.
        views.add_button("engines", t("shell.ribbon.engines"), t("shell.ribbon.engines_tip"))
        views.add_button("design", t("shell.ribbon.design"), t("shell.ribbon.design_tip"))
        # «المسار» زرار بلا شاشة لما النافذة تتبني من غير رسم: مايتضافش أصلًا.
        if getattr(self.window, "pipeline", None) is not None:
            views.add_button("pipeline", t("shell.ribbon.pipeline"), t("shell.ribbon.pipeline_tip"))

        queue = ribbon.add_group("review", t("shell.nav.review"))
        queue.add_button(
            "review_queue", t("shell.common.review_queue"), t("shell.ribbon.review_queue_tip")
        )
        queue.add_button("accept", t("shell.ribbon.accept"), t("shell.ribbon.accept_tip"))
        queue.add_button("reject", t("shell.ribbon.reject"), t("shell.ribbon.reject_tip"))

        tax = ribbon.add_group("reports", t("shell.ribbon.tax_group"))
        tax.add_button("tax_screen", t("shell.ribbon.tax_screen"), t("shell.ribbon.tax_screen_tip"))
        tax.add_button("tax_export", t("shell.ribbon.tax_export"), t("shell.ribbon.tax_export_tip"))

        # كشف الحساب كان بيطلع ملف على القرص وبس: مفيش جدول على الشاشة،
        # والرصيد الافتتاحي صفر دايمًا. الزرار ده بيفتح شاشة الكشف.
        source_statement = ribbon.add_group("reports", t("shell.ribbon.statement_group"))
        source_statement.add_button(
            "customer_statement",
            t("shell.ribbon.customer_statement"),
            t("shell.ribbon.customer_statement_tip"),
        )

        source = ribbon.add_group("reports", t("shell.ribbon.source"))
        source.add_button(
            "provenance", t("shell.common.source_of_number"), t("shell.ribbon.provenance_tip")
        )
        source.add_button("notices", t("shell.common.notifications"), t("shell.ribbon.notices_tip"))

        ribbon.command.connect(self._on_ribbon_command)
        ribbon.page_changed.connect(self._on_ribbon_page)
        for button in ribbon.buttons().values():
            button.clicked.connect(lambda _checked=False, key=button.key: ribbon.command.emit(key))
        # The ribbon sits above the screens and runs the whole width. A toolbar
        # would shrink it to the width of its own buttons, so it takes the top of
        # the central column instead, and the screens keep their place below it.
        holder = QWidget(self.window)
        holder.setObjectName("ribbonHolder")
        column = QVBoxLayout(holder)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(ribbon, 0)
        self._lift_kpi_into_shell(holder, column)
        central = self.window.centralWidget()
        if central is not None:
            column.addWidget(central, 1)
        self.window.setCentralWidget(holder)
        self.ribbon_holder = holder
        return ribbon

    def _lift_kpi_into_shell(self, holder: Any, column: Any) -> None:
        """Move the KPI strip out of the home screen and above every tab."""
        kpi = getattr(self, "kpi", None)
        if kpi is None:
            return
        owner = kpi.parentWidget()
        if owner is not None and owner.layout() is not None:
            owner.layout().removeWidget(kpi)
        kpi.setParent(holder)
        column.addWidget(kpi, 0)

    def _focus_widgets(self) -> list[Any]:
        """The chrome the dashboards screen replaces with its own bars.

        The steps bar stays: the design keeps it on every screen, so the
        dashboards screen shows it too. The list is built once, because a tab
        change should not walk the widget tree.
        """
        cached = getattr(self, "_focus_cache", None)
        if cached is not None:
            return cast("list[Any]", cached)
        widgets: list[Any] = [self.ribbon, self.toolbar]
        if self.command_bar is not None:
            widgets.append(self.command_bar)
        widgets.extend(self.window.findChildren(QDockWidget))
        widgets.append(self.window.menuBar())
        status = self.window.findChild(QStatusBar)
        if status is not None:
            widgets.append(status)
        self._focus_cache = widgets
        return widgets

    def _apply_focus_mode(self, index: int) -> None:
        """Let the dashboards screen own the window: its four bars and one status bar.

        The old chrome comes back on every other screen, so no command is lost:
        the dashboards project bar keeps a menu of the same commands.
        """
        tabs = getattr(self.window, "tabs", None)
        if tabs is None:
            return
        current = tabs.widget(index)
        # The lit nav entry follows the tab in front, whether or not the dashboards
        # screen exists: standing on the review tab with «الرئيسية» lit says the
        # wrong screen is open.
        for key, screen in self._nav_screens().items():
            if screen is current:
                self.side_nav.select(key)
                break
        else:
            # الرئيسية والبيانات والتحليل واللوحات بقوا في الشريط، فمفيش عنصر
            # في القائمة يتنوّر معاهم: القائمة بتفضل من غير تحديد.
            self.side_nav.select("")
        self._sync_step_to(current)
        # The queue panel in the left column and the review screen show the same
        # items. Only one of them is on screen at a time, or every cell is listed
        # twice; the panel steps aside while its own screen is in front.
        self.update_kpis()
        wanted = current is not getattr(self, "review_screen", None)
        for part in (getattr(self, "review_panel", None), getattr(self, "review_heading", None)):
            if part is not None:
                part.setVisible(wanted)
        dashboards = getattr(self, "dashboards", None)
        if dashboards is None:
            return
        focused = current is dashboards
        chrome = [widget for widget in self._focus_widgets() if widget is not None]
        if focused:
            # Remember which chrome the user actually had open: coming back must
            # restore that, not open every dock in the window. A dock the design
            # keeps closed (the source viewer) was being reopened here and took a
            # third of the height from every screen.
            self._chrome_before_focus: dict[Any, Any] | None = {
                widget: widget.isVisible() for widget in chrome
            }
            for widget in chrome:
                widget.setVisible(False)
            return
        before = getattr(self, "_chrome_before_focus", None)
        if before is None:
            return
        for widget in chrome:
            widget.setVisible(before.get(widget, widget.isVisible()))
        self._chrome_before_focus = None

    def _nav_screens(self) -> dict[str, Any]:
        """Which nav key each screen answers to, for the lit nav entry."""
        window = cast(Any, self.window)
        # The keys are the side nav's own (see NAV_ITEMS): «الجداول والتحليل» is
        # where the analysis screen belongs, and «الفحص والضمان» is where the
        # review queue belongs.
        # القائمة اليمين للشاشات اللي مالهاش صفحة في الشريط. الرئيسية والبيانات
        # والتحليل واللوحات بقوا في الشريط، فمش بيتكرروا هنا.
        del window
        screens: dict[str, Any] = {
            "import": getattr(self, "import_screen", None),
            "quality": getattr(self, "assurance", None),
            "tax": getattr(self, "tax", None),
            "bank": getattr(self, "bank", None),
            "month_end": getattr(self, "month_end", None),
            "cross_source": getattr(self, "cross_source", None),
            "reviewers": getattr(self, "reviewers", None),
            "pdf_excel": getattr(self, "pdf_excel", None),
        }
        return {key: screen for key, screen in screens.items() if screen is not None}

    def _add_data_card_tools(self) -> int:
        """أدوات رأس كارت الجدول، مربوطة بنفس أوامر الشريط.

        الكتالوج بيحط في رأس كارت الجدول بحثًا وأعمدة وفلترًا وتثبيتًا وتصديرًا؛
        الأزرار دي بتنده نفس الأوامر اللي في الشريط، فمفيش زرار بلا وظيفة.
        """
        card = getattr(self.window, "data_card", None)
        if card is None:
            return 0
        grid = getattr(self.window, "grid", None)
        # كتالوج الكروت بيسمّي خمس أدوات في رأس كارت الجدول: بحث، أعمدة، فلتر،
        # تثبيت، Excel. «بحث» بيوصل لمربع البحث في المتصفح، و«فلتر» لصف الفلتر.
        tools: list[tuple[str, Any]] = [
            (t("shell.ribbon.search"), lambda: self._on_ribbon_command("search")),
            (label_text("components.filter.columns"), None),
            (t("shell.ribbon.filter"), lambda: self._on_ribbon_command("filter")),
            (t("shell.ribbon.pin"), lambda: self._on_ribbon_command("pin")),
            (t("shell.ribbon.export_excel"), lambda: self._on_ribbon_command("export")),
            # «صدّر كل الشيتات» بيظهر بس لما المصنف فيه أكتر من ورقة: زرار
            # بيفتح فراغ أو بيعمل نفس الحاجة ممنوع.
            (
                t("shell.ribbon.export_all_sheets"),
                lambda: self._on_ribbon_command("export_all_sheets"),
            ),
            # «نظّف» مش هنا: زراره في صف «بعد الاستيراد» تحت الأدوات مباشرة،
            # واتنين بنفس الاسم جنب بعض كانا بيظهروا للمستخدم.
        ]
        # قايمة الشيتات: المصنف بيتقرا كله، والقايمة بتنقّل بين شيتاته من غير
        # رجوع لشاشة الاستيراد. بتظهر لما يكون فيه أكتر من شيت.
        # خانة نص عادية مش قايمة: العميل مش هيعرف إنها بتغيّر الشيت. الليبل
        # والسهم بيرفعوا الشك، والاتنين في نفس مكان أدوات الكارت.
        self.sheet_label = QLabel(t("shell.sheets.label"), card)
        self.sheet_label.setObjectName("sheetSwitcherLabel")
        self.sheet_label.setVisible(False)
        card.add_header_widget(self.sheet_label)
        self.sheet_box = QComboBox(card)
        self.sheet_box.setObjectName("sheetSwitcher")
        self.sheet_box.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.sheet_box.setMinimumWidth(150)
        self.sheet_box.setVisible(False)
        # السهم جزء من الشكل: من غيره الخانة بتقرا كـ«نص» مش كـ«اختيار».
        self.sheet_box.setStyleSheet(sheet_switcher_rules())
        self.sheet_box.activated.connect(self._on_sheet_chosen)
        card.add_header_widget(self.sheet_box)
        added = 0
        _seen_tools: set[str] = set()
        for text, handler in tools:
            button = Button(text, kind="ghost", size="sm", parent=card)
            if handler is None:
                menu = QMenu(button)
                if grid is not None:
                    table_model = grid._table_model
                    for index in range(table_model.columnCount()):
                        name = str(table_model.headerData(index, Qt.Orientation.Horizontal) or "")
                        action = menu.addAction(name)
                        action.setCheckable(True)
                        action.setChecked(True)
                        action.toggled.connect(
                            lambda checked, column=index, target=grid: target.setColumnHidden(
                                column, not checked
                            )
                        )
                button.setMenu(menu)
            else:
                button.clicked.connect(lambda _checked=False, run=handler: run())
            if text in _seen_tools:
                # زرارين بنفس الاسم في نفس الصف: واحد بس اللي بيفضل.
                button.setParent(None)
                button.deleteLater()
                continue
            _seen_tools.add(text)
            card.add_header_widget(button)
            if text == t("shell.ribbon.export_all_sheets"):
                # ظاهر بس على مصنف فيه أكتر من ورقة.
                button.setVisible(False)
                self.export_all_button = button
            added += 1
        return added

    def open_selection(self) -> Any:
        """افتح شاشة «تحديد وتصدير»: شرط، عدّاد، وجدول جديد بالمطابق."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        from omni.ui.shell.selection_dialog import SelectionDialog  # noqa: PLC0415 - وقت الحاجة

        columns = [
            str(model.headerData(position, Qt.Orientation.Horizontal))
            for position in range(int(getattr(model, "data_offset", 0)), model.columnCount())
        ]
        dialog = SelectionDialog(model.connection, model.source, columns, window)
        dialog.exec()
        self._selection_dialog = dialog
        return dialog

    def export_selected_rows(self) -> Any:
        """صدّر الصفوف المحددة بالماوس كجدول جديد، والأصل ما يتغيّرش."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        grid = getattr(window, "grid", None)
        if model is None or grid is None:
            return None
        rowids = grid.selected_rowids()
        if not rowids:
            self.notify(t("shell.selection.nothing"), "warning")
            return None
        name = f"{model.source}__selected_{int(time.time())}"
        placeholders = ", ".join("?" for _ in rowids)
        model.connection.execute(
            f'CREATE TABLE "{name}" AS SELECT * FROM "{model.source}" '  # noqa: S608
            f"WHERE rowid IN ({placeholders})",
            rowids,
        )
        counted = model.connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()  # noqa: S608
        rows = int(counted[0]) if counted else 0
        self.notify(t("shell.selection.exported", table=name, count=f"{rows:,}"), "success")
        return name

    def open_split(self) -> Any:
        """افصل صفوف بقيمة معيّنة في جدول جديد، والنتيجة تفتح في نفس المساحة."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        from omni.ui.shell.split_merge_dialog import SplitDialog  # noqa: PLC0415 - وقت الحاجة

        dialog = SplitDialog(model.connection, model.source, list(model.columns), window)
        dialog.exec()
        self._split_dialog = dialog
        if dialog.result_table:
            self.show_table(dialog.result_table)
        return dialog.result_table

    def open_merge(self) -> Any:
        """ادمج الجدول المفتوح مع جدول تاني على مفتاح، والنتيجة تفتح هنا."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        from omni.ui.shell.split_merge_dialog import MergeDialog  # noqa: PLC0415 - وقت الحاجة

        others = [
            str(row[0])
            for row in model.connection.execute("SHOW TABLES").fetchall()
            # جداول الأدوات الوسيطة (`__omni_work__…`) مش جداول المستخدم.
            if str(row[0]) != model.source and not str(row[0]).startswith("__omni")
        ]
        if not others:
            self.notify(t("shell.merge.no_tables"), "warning")
            return None
        labels = {name: self.table_labels.get(name, name) for name in others}
        dialog = MergeDialog(
            model.connection,
            model.source,
            others,
            list(model.columns),
            window,
            labels=labels,
        )
        dialog.exec()
        self._merge_dialog = dialog
        if dialog.result_table:
            self.show_table(dialog.result_table)
        return dialog.result_table

    def open_clean(self) -> Any:
        """افتح «تنظيف»: أربع أدوات، وكل واحدة بتعرض خطتها قبل التنفيذ."""
        window = cast(Any, self.window)
        dialog = CleanDialog(window)
        dialog.action.connect(self._on_clean_action)
        self._clean_dialog = dialog
        dialog.exec()
        return dialog

    def _on_clean_action(self, key: str) -> Any:
        """زرار من «تنظيف»: يفتح الأداة اللي بتعمل الشغل."""
        tools = {
            "dedup": self.open_dedup,
            "split": self.open_split,
            "merge": self.open_merge,
            "tidy": self.open_table_clean,
        }
        tool = tools.get(key)
        if tool is None:
            return None
        result = tool()
        dialog = getattr(self, "_clean_dialog", None)
        if dialog is not None:
            dialog.set_status(
                t("shell.clean.done", name=result) if result else t("shell.clean.unchanged")
            )
        return result

    def _sync_step_to(self, current: Any) -> None:
        """شريط المراحل مؤشر: يعلّم المرحلة اللي الشاشة اللي قدام بتنتمي لها.

        الشاشات اللي مالهاش مرحلة (كشف البنك، الضرائب، مقارنة المصادر…)
        مابتغيّرش المؤشر، فمايقولش «تقرير» وإنت في شاشة إعدادات.
        """
        stages: tuple[tuple[str, int], ...] = (
            ("import_screen", 0),
            ("assurance", 1),
            ("analysis", 3),
        )
        for attribute, step in stages:
            if current is getattr(self, attribute, None):
                self.steps.set_step(step)
                return

    def _on_step_selected(self, index: int) -> bool:
        """خطوة من شريط المراحل: ودّي المستخدم للشاشة اللي بتعملها فعلًا."""
        steps: dict[int, Any] = {
            0: lambda: self.show_tab(getattr(self, "import_screen", None)),
            1: lambda: self.show_tab(getattr(self, "assurance", None)),
            2: self.open_clean,
            3: lambda: self.show_tab(getattr(self, "analysis", None)),
            4: self.export_report,
        }
        step = steps.get(index)
        if step is None:
            return False
        self.steps.set_step(index)
        step()
        return True

    def show_table(self, name: str, label: str | None = None, switch: bool = True) -> int:
        """افتح جدول ناتج في نفس مساحة الشغل، وخلّي الشاشات تقرا منه.

        `label` هو اللي بيتكتب في الشريط؛ من غيره اسم الجدول الداخلي
        (`src__sorted__grouped`) كان بيوصل للمستخدم على إنه اسم الملف.
        """
        model = self._grid_model()
        if model is None:
            return 0
        model.reload(name)
        # الاسم اللي المستخدم شايفه لكل جدول: القوايم (دمج، مقارنة) بتعرض ده
        # بدل الأسماء الداخلية زي `src_2`.
        self.table_labels[name] = label or self.dataset_label or name
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        if grid is not None and hasattr(grid, "rebuild_filter_row"):
            grid.rebuild_filter_row()
        # صف الإجمالي بيتبع أعمدة الجدول اللي بيتعرض، مش أعمدة أول جدول.
        if grid is not None and hasattr(grid, "rebuild_total_row"):
            grid.rebuild_total_row()
        rows = int(model.rowCount())
        self.update_project_bar(
            {
                "dataset": label or name,
                "rows": rows,
                "columns": list(getattr(model, "columns", []) or []),
            }
        )
        self._point_screens_at_model()
        # كارت «الصفوف المحمّلة» لازم يقول صفوف الجدول اللي على الشاشة، مش
        # صفوف الملف الأصلي — وإلا السطر بيقول ١ والكارت بيقول ٨.
        self.update_kpis()
        if switch:
            self.show_tab(grid)
        self.notify(t("shell.split_merge.opened", name=label or name, rows=f"{rows:,}"), "success")
        return rows

    def sort_open_table(self, column: str, descending: bool = False) -> Any:
        """رتّب الجدول المفتوح على عمود — بره خيط الواجهة.

        الترتيب بيعمل جدول ناتج مرتّب، والشاشة بتتحوّل عليه؛ الأصل ما بيتلمسش،
        فـ«رجّع الأصلي» مش محتاج نسخة احتياطية. النسبة والإلغاء بيوصلوا من
        `TaskRunner`، والواجهة ما بتتجمّدش.
        """
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        running = getattr(self, "_sort_runner", None)
        if running is not None and running.is_running():
            self.notify(t("shell.sort.busy"), "warning")
            return None
        runner = TaskRunner(window)
        self._sort_runner = runner
        # الأصل الحقيقي بيتسجّل مرة واحدة: لو المستخدم رتّب تاني، المصدر بقى
        # الجدول المرتّب، والرجوع لازم يوصل للجدول اللي اتفتح في الأول.
        source = str(getattr(model, "source", "") or "")
        sorted_sources: set[str] = getattr(self, "_sorted_sources", set())
        if source and source not in sorted_sources:
            self._sort_origin = source
        self._sorted_sources = sorted_sources
        self._sort_column = column
        runner.finished.connect(
            lambda target: self._after_sort(str(target), t("shell.sort.label", column=column))
        )
        runner.failed.connect(lambda message: self.notify(message, "danger"))
        runner.cancelled.connect(lambda: self.notify(t("shell.sort.cancelled"), "warning"))
        started = runner.start(
            lambda report, should_cancel: sorted_table(
                model.connection,
                model.source,
                [SortKey(column, descending)],
                report=report,
                should_cancel=should_cancel,
            )
        )
        if started:
            if self.jobs is not None:
                self.track_job(t("shell.sort.job", column=column), runner)
            self.notify(t("shell.sort.running", column=column), "info")
        return started

    def sort_current_column(self) -> Any:
        """زر «ترتيب»: يرتّب على العمود اللي عليه المؤشر، والاتجاه بيتبدّل."""
        grid = getattr(self.window, "grid", None)
        ask = getattr(grid, "request_sort_here", None)
        if ask is None:
            self.notify(t("shell.sort.no_table"), "warning")
            return None
        column = str(ask() or "")
        if not column:
            self.notify(t("shell.sort.no_column"), "warning")
            return None
        return column

    def _fill_sheet_switcher(self, facts: dict[str, Any]) -> int:
        """عمر قايمة الشيتات من الحقائق، وخليها ظاهرة لما يكون فيه أكتر من شيت."""
        box = getattr(self, "sheet_box", None)
        if box is None:
            return 0
        names = [str(name) for name in (facts.get("sheets") or ())]
        hidden = {str(name) for name in (facts.get("hidden_sheets") or ())}
        current = str(facts.get("sheet") or "")
        blocks = max(1, int(facts.get("sheet_blocks") or 1))
        block = max(1, int(facts.get("sheet_block") or 1))
        # الورقة اللي فيها أكتر من جدول (شهر لكل بلوك) بتعرض بلوك واحد في المرة.
        # القايمة نفسها هي المدخل للباقي: الشيت الحالي بيتفرّع لسطور «جدول i من
        # N»، فمفيش ورقة بتفضل صامتة على أول بلوك بس.
        targets: list[tuple[str, int]] = []
        box.blockSignals(True)
        box.clear()
        wanted = 0
        cached = {str(name) for name in (facts.get("cached_sheets") or ())}
        for name in names:
            label = t("shell.sheets.hidden_item", name=name) if name in hidden else name
            if cached and name not in cached:
                # مش مقروءة بعد: بتتقرا وقت ما تتختار، والقايمة بتقول كده بدل
                # ما تسيب الاسم يوعد بورقة جاهزة.
                label = t("shell.sheets.loading_item", name=label)
            if name == current and blocks > 1:
                for number in range(1, blocks + 1):
                    box.addItem(
                        t("shell.sheets.block_item", name=label, index=number, count=blocks)
                    )
                    targets.append((name, number))
                    if number == block:
                        wanted = len(targets) - 1
            else:
                box.addItem(label)
                targets.append((name, 1))
                if name == current and wanted == 0:
                    wanted = len(targets) - 1
        if targets:
            box.setCurrentIndex(min(wanted, len(targets) - 1))
        box.blockSignals(False)
        self._sheet_targets = targets
        # القايمة بتظهر لما يكون فيه أكتر من شيت، والتبديل بيمشي على نفس مسار
        # التحميل العادي. لو التحميل مش جاهز (`SHEET_SWITCH_READY`) بتفضل مخفية:
        # زرار بيفتح فراغ ممنوع.
        shown = bool(names) and len(names) > 1 and SHEET_SWITCH_READY
        box.setVisible(shown)
        sheet_label = getattr(self, "sheet_label", None)
        if sheet_label is not None:
            sheet_label.setVisible(shown)
        export_all = getattr(self, "export_all_button", None)
        if export_all is not None:
            export_all.setVisible(shown)
        self._sheet_names = names
        self._hidden_sheets = hidden
        return len(names)

    def _on_sheet_chosen(self, index: int) -> None:
        """شيت (أو بلوك جدول) تاني من القايمة: افتحه بنفس مسار التحميل."""
        targets = list(getattr(self, "_sheet_targets", []) or [])
        if not (0 <= index < len(targets)):
            return
        name, block = targets[index]
        target = self.load_state.get("target")
        if target is None:
            return
        table = str(self.load_state.get("table") or "src")
        self.notify(t("shell.sheets.opening", name=name), "info")
        self.load_path(target, table=table, sheet=name, block=block)

    def find_errors_open_table(self) -> Any:
        """زر «كشف الأخطاء»: يفحص الجدول المفتوح ويفتح جدول الملاحظات.

        الكشف قراية بس: ما بيعدّلش صف ولا خلية، فـ«رجّع الأصلي» بيرجّع الشاشة
        للجدول اللي كان قبل الكشف.
        """
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            self.notify(t("shell.sort.no_table"), "warning")
            return None
        running = getattr(self, "_sort_runner", None)
        if running is not None and running.is_running():
            self.notify(t("shell.sort.busy"), "warning")
            return None
        source = str(getattr(model, "source", "") or "")
        sorted_sources: set[str] = getattr(self, "_sorted_sources", set())
        if source and source not in sorted_sources:
            self._sort_origin = source
        self._sorted_sources = sorted_sources
        runner = TaskRunner(window)
        self._sort_runner = runner
        runner.finished.connect(self._after_find_errors)
        runner.failed.connect(lambda message: self.notify(message, "danger"))
        runner.cancelled.connect(lambda: self.notify(t("shell.sort.cancelled"), "warning"))
        started = runner.start(
            lambda report, should_cancel: find_errors(
                model.connection,
                model.source,
                report=report,
                should_cancel=should_cancel,
            )
        )
        if started:
            if self.jobs is not None:
                self.track_job(t("shell.errors.job"), runner)
            self.notify(t("shell.errors.running"), "info")
        return started

    def _after_find_errors(self, report: Any) -> None:
        """بعد الكشف: سطر الحصيلة، وبعده جدول الملاحظات."""
        total = int(getattr(report, "total", 0) or 0)
        table = str(getattr(report, "table", "") or "")
        if not table:
            return
        if total == 0:
            self.notify(
                t("shell.errors.none", rows=f"{int(getattr(report, 'rows', 0)):,}"), "success"
            )
            return
        counts = dict(getattr(report, "counts", {}) or {})
        parts = " · ".join(f"{count:,} {kind}" for kind, count in counts.items())
        sources: set[str] = getattr(self, "_sorted_sources", set())
        sources.add(table)
        self._sorted_sources = sources
        self.show_table(table, t("shell.errors.label", total=f"{total:,}"), switch=False)
        self.notify(t("shell.errors.done", total=f"{total:,}", parts=parts), "warning")

    def search_open_table(self) -> Any:
        """زر «ابحث في الصفوف»: نص واحد، وكل الصفوف، بره خيط الواجهة."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            self.notify(t("shell.sort.no_table"), "warning")
            return None
        dialog = TableSearchDialog(window)
        if dialog.exec() != int(QDialog.DialogCode.Accepted) or not dialog.query:
            return None
        return self.run_search(dialog.query)

    def run_search(self, query: str) -> Any:
        """نفّذ البحث على الجدول كله — نفس مسار الترتيب: خيط ومركز مهام."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        running = getattr(self, "_sort_runner", None)
        if running is not None and running.is_running():
            self.notify(t("shell.sort.busy"), "warning")
            return None
        source = str(getattr(model, "source", "") or "")
        sorted_sources: set[str] = getattr(self, "_sorted_sources", set())
        if source and source not in sorted_sources:
            self._sort_origin = source
        self._sorted_sources = sorted_sources
        total = 0
        try:
            total = count_rows(model.connection, model.source)
        except Exception:
            total = 0
        runner = TaskRunner(window)
        self._sort_runner = runner
        runner.finished.connect(lambda target: self._after_search(str(target), query, total))
        runner.failed.connect(lambda message: self.notify(message, "danger"))
        runner.cancelled.connect(lambda: self.notify(t("shell.sort.cancelled"), "warning"))
        started = runner.start(
            lambda report, should_cancel: search_table(
                model.connection,
                model.source,
                query,
                report=report,
                should_cancel=should_cancel,
            )
        )
        if started:
            if self.jobs is not None:
                self.track_job(t("shell.find.job", query=query), runner)
            self.notify(t("shell.find.running", query=query), "info")
        return started

    def _after_search(self, target: str, query: str, total: int) -> None:
        """بعد البحث: اعرض النتيجة، وقول الرقم — أو قول إن مفيش نتيجة."""
        sources: set[str] = getattr(self, "_sorted_sources", set())
        sources.add(target)
        self._sorted_sources = sources
        found = 0
        model = getattr(cast(Any, self.window), "_model", None)
        if model is not None:
            try:
                found = count_rows(model.connection, target)
            except Exception:
                found = 0
        if found == 0:
            self.notify(t("shell.find.none", query=query, rows=f"{total:,}"), "warning")
            return
        self.show_table(target, t("shell.find.label", query=query), switch=False)
        self.notify(t("shell.find.done", query=query, rows=f"{found:,}"), "success")

    def group_open_table(self) -> Any:
        """زر «تجميع»: يفتح اختيار الأعمدة، وبعدها التجميع بره خيط الواجهة."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            self.notify(t("shell.sort.no_table"), "warning")
            return None
        columns = [str(column) for column in getattr(model, "columns", []) or []]
        dialog = TableGroupDialog(columns, window)
        if dialog.exec() != int(QDialog.DialogCode.Accepted) or not dialog.keys:
            return None
        return self.run_group(dialog.keys)

    def run_group(self, keys: list[str]) -> Any:
        """نفّذ التجميع على `keys` — نفس مسار الترتيب: خيط خلفي ومركز مهام."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        running = getattr(self, "_sort_runner", None)
        if running is not None and running.is_running():
            self.notify(t("shell.sort.busy"), "warning")
            return None
        source = str(getattr(model, "source", "") or "")
        sorted_sources: set[str] = getattr(self, "_sorted_sources", set())
        if source and source not in sorted_sources:
            self._sort_origin = source
        self._sorted_sources = sorted_sources
        runner = TaskRunner(window)
        self._sort_runner = runner
        names = t("shell.controller.list_separator").join(keys)
        runner.finished.connect(
            lambda target: self._after_sort(str(target), t("shell.group.label", columns=names))
        )
        runner.failed.connect(lambda message: self.notify(message, "danger"))
        runner.cancelled.connect(lambda: self.notify(t("shell.sort.cancelled"), "warning"))
        started = runner.start(
            lambda report, should_cancel: grouped_table(
                model.connection,
                model.source,
                keys,
                report=report,
                should_cancel=should_cancel,
            )
        )
        if started:
            if self.jobs is not None:
                self.track_job(t("shell.group.job", columns=names), runner)
            self.notify(t("shell.group.running", columns=names), "info")
        return started

    def choose_columns(self) -> Any:
        """زر «اختيار أعمدة»: يخفي ويظهر على الشاشة بس، والبيانات ما تتغيّرش."""
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        model = getattr(window, "_model", None)
        if grid is None or model is None:
            self.notify(t("shell.sort.no_table"), "warning")
            return None
        columns = [str(column) for column in getattr(model, "columns", []) or []]
        dialog = TableColumnsDialog(columns, grid.hidden_columns(), window)
        if dialog.exec() != int(QDialog.DialogCode.Accepted):
            return None
        shown = dialog.visible_columns()
        hidden = grid.show_only(shown)
        self.notify(
            t("shell.columns.done", hidden=f"{hidden:,}", shown=f"{len(shown):,}"), "success"
        )
        return hidden

    def cancel_sort(self) -> bool:
        """إلغاء الترتيب: الطلب + قطع الاستعلام نفسه."""
        runner = getattr(self, "_sort_runner", None)
        if runner is None or not runner.is_running():
            return False
        runner.cancel()
        model = getattr(self.window, "_model", None)
        interrupt = getattr(getattr(model, "connection", None), "interrupt", None)
        if callable(interrupt):
            interrupt()
        return True

    def restore_original_table(self) -> bool:
        """رجّع الجدول الأصلي بعد الترتيب."""
        origin = getattr(self, "_sort_origin", "")
        if not origin:
            return False
        self.show_table(origin)
        self._sorted_sources = set()
        self.notify(t("shell.sort.restored"), "success")
        return True

    def _after_sort(self, target: str, label: str = "") -> None:
        """بعد ما الترتيب يخلص: اعرض الناتج وقول إنه خلص."""
        sources: set[str] = getattr(self, "_sorted_sources", set())
        sources.add(target)
        self._sorted_sources = sources
        # الترتيب والتجميع بيحصلوا والجدول قدام المستخدم: مفيش تنقّل تلقائي.
        self.show_table(target, label or None, switch=False)
        self.notify(t("shell.sort.done"), "success")

    def open_table_clean(self) -> Any:
        """تنضيف بيانات الجدول المفتوح: معاينة، تنفيذ بعد الموافقة، وتراجع.

        «نظّف» كان بيوعد بتنضيف بيانات وهو بيمسح فلتر. مسح الفلاتر ليه زرّه في
        الشريط، والتنضيف الحقيقي بقى هنا: مسافات، أرقام مخزّنة كنص، وصفوف
        وأعمدة فاضية — وكلها بمعاينة وتراجع.
        """
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        from omni.ui.shell.table_clean_dialog import TableCleanDialog  # noqa: PLC0415

        dialog = TableCleanDialog(model.connection, model.source, window)
        dialog.exec()
        if getattr(dialog, "_backup", None) is not None:
            model.reload()
            window.grid.rebuild_filter_row()
        self._table_clean_dialog = dialog
        return dialog

    def open_dedup(self) -> Any:
        """افتح شاشة شيل التكرار على الجدول المفتوح.

        الحذف مش بيحصل غير بعد معاينة وموافقة، والنسخة الأصلية بتتحفظ قبل
        الحذف عشان «تراجع» يرجّعها.
        """
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            return None
        from omni.ui.shell.dedup_dialog import DedupDialog  # noqa: PLC0415 - وقت الحاجة

        columns = [
            str(model.headerData(position, Qt.Orientation.Horizontal))
            for position in range(int(getattr(model, "data_offset", 0)), model.columnCount())
        ]
        dialog = DedupDialog(model.connection, model.source, columns, window)
        dialog.exec()
        if getattr(dialog, "_backup", None) is not None:
            model.reload()
            window.grid.rebuild_filter_row()
        self._dedup_dialog = dialog
        return dialog

    def _on_post_import_action(self, key: str) -> Any:
        """زرار من لوحة «بعد الاستيراد»: يروح للأداة اللي بيعملها."""
        commands = {
            "clean": self.open_clean,
            "dedup": self.open_dedup,
            "select": self.open_selection,
            "compare": lambda: self.show_tab(getattr(self, "cross_source", None)),
            "check": lambda: self.show_tab(getattr(self, "assurance", None)),
            "report": self.export_report,
        }
        command = commands.get(key)
        if command is None:
            return None
        return command()

    def _ribbon_actions(self) -> dict[str, Any]:
        """The operation behind every ribbon key, in one map.

        A test reads this map against the buttons the strip actually draws, so a
        button with nothing behind it fails before it reaches a screen.
        """
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        return {
            "import": self.choose_file,
            "refresh": window.refresh_data,
            "last_row": window.go_to_last_row,
            "theme": window.toggle_theme,
            "copy": window.copy_cell,
            "search": self._open_catalog_and_focus,
            "catalog": window.toggle_catalog,
            "filter": lambda: self._focus_filter(grid),
            "pin": lambda: grid.toggle_pinned() if grid is not None else 0,
            "clear_filters": lambda: grid.clear_filters() if grid is not None else 0,
            "top": lambda: grid.scrollToTop() if grid is not None else None,
            "bottom": window.go_to_last_row,
            "dashboard": lambda: self.show_tab(getattr(self, "dashboard", None)),
            "engines": lambda: self.show_tab(getattr(window, "engines", None)),
            "design": lambda: self.show_tab(getattr(window, "designer_scroll", None)),
            "pipeline": lambda: self.show_tab(getattr(window, "pipeline", None)),
            "review_queue": self._show_left_column,
            # زرارَي الشريط بيقروا على شاشة «قرارات الصفوف» نفسها: الطابور
            # واحد، والسبب اللي المستخدم كتبه في الشاشة هو اللي بيتسجّل. قبل
            # كده كانوا بيروحوا لقايمة تانية (الطابور الجانبي) وما بيعملوش حاجة.
            "accept": lambda: self._decide_review(True),
            "reject": lambda: self._decide_review(False),
            "provenance": lambda: self.show_provenance(self.provenance_for_selection()),
            "notices": self._show_left_column,
            "export": self.export_table,
            "export_all_sheets": self.export_all_sheets,
            "export_report": self.export_report,
            "select_export": self.open_selection,
            "export_selected": self.export_selected_rows,
            "split": self.open_split,
            "merge": self.open_merge,
            "trial_balance": self.export_trial_balance,
            "account_statement": self.export_account_statement,
            "customer_statement": self.open_customer_statement,
            "compare_versions": self.open_compare,
            "explain_values": self.open_explain,
            "dashboard_export": self.export_dashboard,
            "cross_source": self.open_cross_source,
            "pdf_excel": lambda: self.show_tab(getattr(self, "pdf_excel", None)),
            "home_screen": lambda: self.show_tab(self.home),
            "templates_screen": lambda: self.show_tab(getattr(self, "templates", None)),
            "import_screen": lambda: self.show_tab(getattr(self, "import_screen", None)),
            "tax_screen": lambda: self.show_tab(getattr(self, "tax", None)),
            "tax_export": self.export_tax,
            "find_errors": self.find_errors_open_table,
            "find_rows": self.search_open_table,
            "group": self.group_open_table,
            "columns": self.choose_columns,
            "sort": self.sort_current_column,
            "cancel_sort": self.cancel_sort,
            "restore_order": self.restore_original_table,
            # «نظّف» و«شيل التكرار» كانوا في الشريط من غير أي فعل مربوط:
            # الضغط عليهم كان بيرجع None وخلاص. الفعلين موجودين أصلًا،
            # اللي كان ناقص هو الربط.
            "clean": self.open_clean,
            "dedup": self.open_dedup,
        }

    def _on_ribbon_command(self, key: str) -> Any:
        """Answer one ribbon key with the operation it stands for."""
        action = self._ribbon_actions().get(key)
        if action is None:
            return None
        return action()

    def _open_catalog_and_focus(self) -> bool:
        """«بحث»: يفتح كتالوج المشروع لو مقفول، وبعدها يحط المؤشر في مربع البحث."""
        window = cast(Any, self.window)
        catalog = getattr(window, "catalog", None)
        hidden = catalog is not None and not catalog.isVisible()
        if hidden:
            toggle = getattr(window, "toggle_catalog", None)
            if callable(toggle):
                toggle()
        focus = getattr(window, "focus_catalog_filter", None)
        if callable(focus):
            focus()
        if hidden and catalog is not None and not catalog.isVisible():
            self.notify(t("shell.search.no_catalog"), "warning")
            return False
        return True

    def _decide_review(self, accepted: bool) -> bool:
        """قرار من زرار الشريط: يروح لشاشة القرارات، ولو مفيش شاشة يقع على الطابور."""
        screen = getattr(self, "review_screen", None)
        if screen is not None:
            decided = screen.decide(accepted, screen.reason_text())
            if decided:
                self.notify(
                    t(
                        "shell.review.decided",
                        verdict=t("shell.review.accepted" if accepted else "shell.review.rejected"),
                        row=screen.last_decided_row(),
                    ),
                    "success",
                )
            return bool(decided)
        window = cast(Any, self.window)
        accept = getattr(window, "accept_review_item" if accepted else "reject_review_item", None)
        if accept is None:
            return False
        accept()
        return True

    def cycle_tab(self, step: int) -> int:
        """Move to the next or previous screen with the keyboard, and say where."""
        tabs = getattr(self.window, "tabs", None)
        if tabs is None or tabs.count() == 0:
            return -1
        index = (tabs.currentIndex() + step) % tabs.count()
        tabs.setCurrentIndex(index)
        return int(index)

    def register_screen(self, key: str, widget: Any) -> None:
        """Name a screen the ribbon's tab of that key opens.

        The ribbon is the window's one strip of tabs, so a screen that arrives
        later (a report pack, an audit) joins it by registering here instead of
        the window growing a second tab strip.
        """
        if widget is not None:
            self.screens[key] = widget

    def _on_ribbon_page(self, key: str) -> None:
        """Bring the screen that belongs to a ribbon tab to the front.

        The ribbon is the one strip of tabs on the window, so choosing a tab has
        to do what choosing a tab has always done: show that screen.
        """
        window = cast(Any, self.window)
        screens = {
            "home": self.home,
            "data": getattr(window, "data_card", None) or getattr(window, "grid", None),
            "analysis": getattr(self, "analysis", None),
            # The reports tab opens the report templates, or the report designer
            # when no template was supplied, until a report pack registers
            # itself under the same key; a tab that shows nothing is the defect
            # this map exists to prevent.
            "reports": getattr(self, "templates", None) or getattr(window, "designer_scroll", None),
        }
        if key == "review":
            self._show_left_column()
            screen = getattr(self, "review_screen", None)
            if screen is not None and self.show_tab(screen):
                return
            self._raise_review_dock()
            return
        screen = self.screens.get(key) or screens.get(key)
        if screen is None and key == "data":
            # No table is open yet, so the data tab had nothing to show and the
            # click looked dead; the import screen is where a reader starts.
            screen = getattr(self, "import_screen", None)
        if screen is None and key == "reports":
            # A window with no report templates and no designer still answers the
            # tab: it opens the findings column, which is where a report's own
            # numbers are read until a report pack registers itself here.
            self._show_left_column()
            return
        if screen is not None:
            self.show_tab(screen)

    def _raise_review_dock(self) -> None:
        """Bring the review queue in front, even when it is already open."""
        dock = getattr(self, "review_dock", None) or getattr(self, "notices_dock", None)
        if dock is None:
            return
        dock.show()
        dock.raise_()
        dock.setFocus()

    def report_filters(self) -> str:
        """The save filter, with PDF only where a converter can actually make one."""
        return report_filters(pdf_export_available())

    def report_suffixes(self) -> set[str]:
        """The extensions this machine can write a report as."""
        return report_suffixes(pdf_export_available())

    def export_table(self, writer: str = "xlsxwriter") -> Path | None:
        """Write the table as it stands to an .xlsx, and say where it went.

        The file is the rows the reader can see, filters and all, written by the
        streaming writer. With no file chosen, nothing is written.
        """
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        if grid is None:
            return None
        label = str(getattr(window, "_dataset_label", "") or t("shell.controller.dataset_fallback"))
        suggested = str(Path.home() / f"{label}.xlsx")
        chosen, _selected = QFileDialog.getSaveFileName(
            self.window, t("shell.controller.export_title"), suggested, "Excel (*.xlsx)"
        )
        if not chosen:
            return None
        target = Path(chosen)
        if target.suffix.lower() != ".xlsx":
            target = target.with_suffix(".xlsx")
        result = grid.model().export(target, writer=writer)
        rows = int(result.get("rows", 0))
        window.statusBar().showMessage(
            t("shell.controller.exported", rows=f"{rows:,}", name=target.name)
        )
        self.notify(t("shell.controller.exported", rows=f"{rows:,}", name=target.name), "success")
        from omni.analysis.derived import note  # noqa: PLC0415

        derived = getattr(window, "derived_columns", None) or []
        if derived:
            # الأصل هو اللي بيتصدّر، والمشتق جانبه؛ والجملة دي بتقول للمستخدم
            # إن العمود الزيادة محسوب، مش من الملف.
            self.notify(t("shell.controller.export_derived", columns=note(derived)), "info")
        return target

    def export_all_sheets(self) -> Path | None:
        """صدّر كل شيتات المصنف في ملف واحد، ورقة لكل شيت.

        الافتراضي في «تصدير Excel» هو الشيت المعروض بس. الخيار ده صريح:
        بيتكتب ملف واحد، ورقة لكل شيت باسمه الأصلي، والمخفي باسمه و«(مخفي)».
        مفيش دمج ومفيش ورقة «الكل» — اللي على الشاشة هو اللي بيتصدّر، إلا لما
        المستخدم يطلب ده بنفسه.
        """
        window = cast(Any, self.window)
        names = list(getattr(self, "_sheet_names", []) or [])
        target_source = self.load_state.get("target")
        # أقل من ورقتين يعني مفيش حاجة زيادة تتصدّر.
        if len(names) < MIN_SHEETS_FOR_EXPORT or target_source is None:
            # زرار مش متاح على ملف مش مصنف: بيقولها بدل ما يفتح فراغ.
            self.notify(t("shell.controller.export_all_needs_sheets"), "warning")
            return None
        label = str(getattr(window, "_dataset_label", "") or t("shell.controller.dataset_fallback"))
        suggested = str(Path.home() / t("shell.controller.export_all_suffix", label=label))
        chosen, _selected = QFileDialog.getSaveFileName(
            self.window, t("shell.controller.export_all_title"), suggested, "Excel (*.xlsx)"
        )
        if not chosen:
            return None
        target = Path(chosen)
        if target.suffix.lower() != ".xlsx":
            target = target.with_suffix(".xlsx")
        # الورقة بتتكتب زي ما هي في الملف: صفوفها الخام، مش جداول التحليل.
        # التحليل بيقسّم الورقة لبلوكات (شهر لكل بلوك)، والتصدير كان بياخد أول
        # بلوك بس — ورقة ٥٩١ صف كانت بتطلع ٣٦ صف والملف بيقول «صدّرت كل
        # الشيتات». التصدير ده بيكتب كل صف في كل ورقة، والمخفي بعلامته.
        from omni.ingest.readers import read_workbook  # noqa: PLC0415
        from omni.storage.xlsx_stream import export_sheet_rows  # noqa: PLC0415

        try:
            read_sheets = read_workbook(Path(target_source))
        except Exception:
            self.notify(t("shell.controller.export_all_needs_sheets"), "warning")
            return None
        parts: list[tuple[str, Any]] = []
        for sheet in read_sheets:
            label = str(sheet.name)
            if not getattr(sheet, "visible", True):
                label = t("shell.sheets.hidden_item", name=label)
            parts.append((label, sheet.rows))
        if not parts:
            self.notify(t("shell.controller.export_all_needs_sheets"), "warning")
            return None
        result = export_sheet_rows(parts, target)
        message = t(
            "shell.controller.exported_sheets",
            sheets=f"{int(result.sheets):,}",
            rows=f"{int(result.rows):,}",
            name=target.name,
        )
        window.statusBar().showMessage(message)
        self.notify(message, "success")
        return target

    def open_cross_source(self) -> None:
        """افتح شاشة مقارنة المصادر."""
        screen = getattr(self, "cross_source", None)
        tabs = getattr(self.window, "tabs", None)
        model = self._grid_model()
        if screen is not None and model is not None:
            # الشاشة بتقرأ من نفس العرض اللي على الشاشة دلوقتي، مش من نسخة قديمة.
            screen.set_connection(model.connection, model.source)
        if screen is not None and tabs is not None:
            tabs.setCurrentWidget(screen)

    def _report_findings(self) -> list[Any]:
        """نتائج الفحص اللي اتشغّل على الجدول، لو الشاشة شغّلت فحص."""
        screen = getattr(self, "assurance", None)
        if screen is None or not getattr(screen, "has_run", lambda: False)():
            return []
        return list(screen.findings())

    def _report_vat(self) -> VatEvidence | None:
        """نتيجة مطابقة ض.ق.م لو الشاشة طلّعتها، وإلا مفيش قسم خالص."""
        screen = getattr(self, "assurance", None)
        if screen is None:
            return None
        result = getattr(screen, "vat_result", None)
        if result is None:
            result = getattr(screen, "_vat_result", None)
        sources = getattr(screen, "_vat_sources", None)
        if result is None or sources is None or len(sources) != len(_VAT_SOURCES):
            return None
        views = cast("tuple[str, str, str]", tuple(str(item.view) for item in sources))
        return VatEvidence(result=result, views=views)

    def export_report(self) -> Path | None:
        """صدّر تقرير من الجدول المفتوح: القالب اللي يتختار، وورد أو HTML.

        PDF مش هنا بقصد: بيحتاج LibreOffice متسطّب على الجهاز، وده مش مقيس على
        ويندوز، ومحمد مش هيشوف زرار بيفشل عنده.
        """
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        if grid is None:
            return None
        model = grid.model()
        titles = [template.title_ar for template in PROFESSIONS]
        chosen = ask_template(self.window, titles)
        if not chosen:
            return None
        template = PROFESSIONS[titles.index(chosen)]
        label = str(getattr(window, "_dataset_label", "") or t("shell.controller.dataset_fallback"))
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
        suggested = str(Path.home() / f"{label} - {template.title_ar} - {stamp}.docx")
        chosen_path, _selected = QFileDialog.getSaveFileName(
            self.window,
            t("shell.controller.report_save"),
            suggested,
            self.report_filters(),
        )
        if not chosen_path:
            return None
        target = Path(chosen_path)
        if target.suffix.lower() not in self.report_suffixes():
            target = target.with_suffix(".docx")
        try:
            built = build_from_table(
                model.connection,
                model.source,
                template=template,
                out=target,
                findings=self._report_findings(),
                vat=self._report_vat(),
                # اسم المشروع/العميل على الورق: كان بيتبعت فاضي، فالتقرير
                # بيوصل للعميل من غير اسمه (DF-128).
                client=str(getattr(window, "_dataset_label", "") or ""),
                # اسم الملف اللي محمد فتحه، مش نسخة الأدلة اللي جنب التقرير.
                source_name=str(getattr(self, "_loaded_file_name", "") or ""),
            )
            written = write_report(built.report, target)
        except Exception as error:
            self.notify(
                t(
                    "shell.controller.report_failed",
                    reason=arabic_reason(error, doing=t("shell.doing.save_report")),
                ),
                "danger",
            )
            return None
        window.statusBar().showMessage(t("shell.controller.report_exported", name=written.name))
        self.notify(t("shell.controller.report_exported", name=written.name), "success")
        return written

    def _statement_target(self, title: str) -> Path | None:
        """مكان الملف اللي التقرير المحاسبي هيتكتب فيه، أو None لو اتلغى."""
        window = cast(Any, self.window)
        label = str(getattr(window, "_dataset_label", "") or t("shell.controller.dataset_fallback"))
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
        suggested = str(Path.home() / f"{label} - {title} - {stamp}.docx")
        chosen_path, _selected = QFileDialog.getSaveFileName(
            self.window,
            t("shell.controller.report_save"),
            suggested,
            self.report_filters(),
        )
        if not chosen_path:
            return None
        target = Path(chosen_path)
        if target.suffix.lower() not in self.report_suffixes():
            target = target.with_suffix(".docx")
        return target

    def _write_statement(self, target: Path, writer: Any) -> Path | None:
        """اكتب التقرير، وقول السبب لو فشل بدل ما الزرار يبان ميت."""
        window = cast(Any, self.window)
        try:
            written: Path = Path(writer(target))
        except Exception as error:
            self.notify(
                t(
                    "shell.controller.report_failed",
                    reason=arabic_reason(error, doing=t("shell.doing.save_report")),
                ),
                "danger",
            )
            return None
        window.statusBar().showMessage(t("shell.controller.report_exported", name=written.name))
        self.notify(t("shell.controller.report_exported", name=written.name), "success")
        return written

    def export_trial_balance(self) -> Path | None:
        """ميزان مراجعة من الجدول المفتوح: كود الحساب · الاسم · مدين · دائن."""
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        if grid is None:
            return None
        model = grid.model()
        target = self._statement_target(t("shell.ribbon.trial_balance"))
        if target is None:
            return None
        label = str(getattr(window, "_dataset_label", "") or "")
        return self._write_statement(
            target,
            lambda path: trial_balance_from_table(
                model.connection, model.source, path, client_ar=label
            ),
        )

    def export_account_statement(self) -> Path | None:
        """كشف حساب من الجدول المفتوح: الحركات برصيد جاري."""
        window = cast(Any, self.window)
        grid = getattr(window, "grid", None)
        if grid is None:
            return None
        model = grid.model()
        target = self._statement_target(t("shell.ribbon.account_statement"))
        if target is None:
            return None
        label = str(getattr(window, "_dataset_label", "") or "")
        return self._write_statement(
            target,
            lambda path: customer_statement_from_table(
                model.connection, model.source, path, customer_ar=label
            ),
        )

    def open_explain(self) -> Any:
        """ليه القيمة دي كده؟ — سجل التوحيد لكل قيمة في العمود."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            self.notify(t("shell.assurance.needs_table"), "warning")
            return None
        from omni.ui.shell.explain_dialog import ExplainDialog  # noqa: PLC0415 - وقت الحاجة

        dialog = ExplainDialog(model.connection, model.source, list(model.columns), window)
        dialog.exec()
        self._explain_dialog = dialog
        return dialog

    def open_compare(self) -> Any:
        """قارن الجدول المفتوح بملف تاني: صفوف اتضافت/اتشالت/اتغيّرت."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            self.notify(t("shell.assurance.needs_table"), "warning")
            return None
        from omni.ui.shell.compare_dialog import CompareDialog  # noqa: PLC0415 - وقت الحاجة

        dialog = CompareDialog(model.connection, model.source, list(model.columns), window)
        dialog.exec()
        self._compare_dialog = dialog
        return dialog

    def open_customer_statement(self) -> Any:
        """افتح كشف حساب عميل على الجدول المفتوح، بالرصيد الافتتاحي والأعمدة."""
        window = cast(Any, self.window)
        model = getattr(window, "_model", None)
        if model is None:
            self.notify(t("shell.assurance.needs_table"), "warning")
            return None
        from omni.ui.shell.customer_statement_dialog import (  # noqa: PLC0415 - وقت الحاجة
            CustomerStatementDialog,
        )

        dialog = CustomerStatementDialog(
            model.connection, model.source, list(model.columns), window
        )
        dialog.exec()
        self._customer_statement_dialog = dialog
        return dialog

    def export_tax(self) -> Path | None:
        """صدّر آخر حساب ضريبي كتقرير وورد، من نفس الشاشة اللي عرضته.

        الزرار بيقف عند الشاشة الأول: تقرير عن حساب مش موجود على الشاشة كان
        بيصدّر آخر حاجة في الذاكرة، ومحمد مش شايف إيه اللي اتطبع.
        """
        screen = getattr(self, "tax", None)
        if screen is None:
            return None
        self.show_tab(screen)
        if screen.outcome is None:
            self.notify(t("shell.tax.export_empty"), "warning")
            return None
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
        suggested = str(Path.home() / f"{screen.outcome.title_ar} - {stamp}.docx")
        chosen_path, _selected = QFileDialog.getSaveFileName(
            self.window,
            t("shell.tax.export_word"),
            suggested,
            "*.docx",
        )
        if not chosen_path:
            return None
        written: Path | None = screen.export(Path(chosen_path))
        if written is None:
            self.notify(screen.notes.text(), "danger")
            return None
        self.window.statusBar().showMessage(t("shell.tax.export_done", path=ltr(str(written))))
        self.notify(t("shell.tax.export_done", path=written.name), "success")
        return written

    def export_dashboard(self) -> Path | None:
        """صدّر اللوحة كملف HTML واحد من نفس أرقام الشاشة.

        الصيغة بتتسأل الأول زي نوع التقرير. PowerPoint لسه مش مطروح: بيتعرض في
        القايمة ومعلَّم إنه لسه، عشان محدش يدوّر عليه ويستنتج إنه اتنسى.
        """
        window = cast(Any, self.window)
        screen = getattr(self, "dashboard", None)
        if screen is None:
            return None
        chosen = ask_dashboard_format(self.window)
        if not chosen:
            return None
        label = str(getattr(window, "_dataset_label", "") or t("shell.controller.dataset_fallback"))
        stamp = datetime.now().astimezone().strftime("%Y-%m-%d")
        suggested = str(Path.home() / f"{label} - {stamp}.html")
        chosen_path, _selected = QFileDialog.getSaveFileName(
            self.window,
            t("shell.controller.dashboard_save"),
            suggested,
            t("shell.controller.dashboard_filters"),
        )
        if not chosen_path:
            return None
        target = Path(chosen_path).with_suffix(".html")
        try:
            written = export_html(screen, target)
        except Exception as error:
            self.notify(
                t(
                    "shell.controller.dashboard_failed",
                    reason=arabic_reason(error, doing=t("shell.doing.open_analysis")),
                ),
                "danger",
            )
            return None
        window.statusBar().showMessage(t("shell.controller.dashboard_saved", name=written.name))
        self.notify(t("shell.controller.dashboard_saved", name=written.name), "success")
        return written

    def _focus_filter(self, grid: Any) -> bool:
        """Put the cursor in the first column's filter field."""
        if grid is None:
            return False
        fields = list(grid.filter_row.fields().values())
        if not fields:
            return False
        fields[0].setFocus()
        return True

    def _show_left_column(self) -> bool:
        """Bring the notifications and review column to the front."""
        dock = getattr(self, "notifications_dock", None)
        if dock is None:
            return False
        dock.setVisible(True)
        dock.raise_()
        return True

    def _add_left_column(self) -> None:
        """The two left panels in one dock, one directly under the other.

        Tabbed, they shared a single slot: whichever one showed, the other's half
        of the column stayed blank. Stacked, the notifications take the height of
        their own words and the review queue sits right beneath them, with the
        leftover space below both instead of between them.
        """
        notifications = self.notifications
        if notifications is None:
            return
        panel = QWidget(self.window)
        column = QVBoxLayout(panel)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        notifications.hide_heading()
        column.addWidget(notifications, 0)
        review_dock = self.window.findChild(QDockWidget, "reviewDock")
        if review_dock is not None:
            review_body = review_dock.widget()
            if review_body is not None:
                heading = QLabel(t("shell.common.review_queue"), panel)
                heading.setObjectName("cardTitle")
                column.addWidget(heading, 0)
                column.addWidget(review_body, 0)
                # Kept so the shell can hide the queue while its own screen is open.
                self.review_panel = review_body
                self.review_heading = heading
            self.window.removeDockWidget(review_dock)
            review_dock.deleteLater()
        column.addStretch(1)
        dock = QDockWidget(t("shell.common.notifications"), self.window)
        dock.setObjectName(f"shellDock-{notifications.objectName()}")
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        dock.setWidget(panel)
        self.window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
        # The notices column opens from its own command: standing open it took a
        # sixth of the window from every screen, every hour of the day.
        dock.setVisible(False)
        self.notifications_dock = dock

    def _add_dock(self, title: str, widget: QWidget, area: Qt.DockWidgetArea) -> QDockWidget:
        """Put one shell panel in a dock, tabbed beside what is already there."""
        dock = QDockWidget(title, self.window)
        dock.setObjectName(f"shellDock-{widget.objectName()}")
        dock.setWidget(widget)
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        self.window.addDockWidget(area, dock)
        existing = self.window.findChildren(QDockWidget)
        for other in existing:
            if other is dock or self.window.dockWidgetArea(other) != area:
                continue
            self.window.tabifyDockWidget(other, dock)
        return dock

    def show_provenance(self, provenance: Provenance) -> ProvenancePopover:
        """Show one number's record in its dock and hand the panel back."""
        if self.provenance is None:
            self.provenance = ProvenancePopover(self.theme_name, self.window)
            self._add_dock(
                t("shell.common.source_of_number"),
                self.provenance,
                Qt.DockWidgetArea.RightDockWidgetArea,
            )
        dock = getattr(self, "provenance_dock", None)
        if dock is not None:
            dock.setVisible(True)
            dock.raise_()
        self.provenance.show_provenance(provenance)
        return self.provenance

    def provenance_for_selection(self) -> Provenance:
        """The record for the cell the grid has selected, from real data only.

        A grid cell holds a value copied from the source, so its kind is a fact.
        The engine has not scored it, and this says so instead of inventing one.
        """
        grid = getattr(self.window, "grid", None)
        model = getattr(self.window, "_model", None)
        if grid is None or model is None:
            return Provenance(source="", steps=(t("shell.controller.no_table"),))
        index = grid.currentIndex()
        if index is None or not index.isValid():
            return Provenance(source="", steps=(t("shell.controller.no_cell"),))
        row, column = index.row(), index.column()
        names = [str(name) for name in getattr(model, "columns", [])]
        if 0 <= column < len(names):
            name = names[column]
        else:
            name = t("shell.controller.column", name=column + 1)
        steps = (
            t("shell.controller.table", name=self.dataset_label),
            t("shell.controller.cell", row=f"{row + 1:,}", column=name),
        )
        return Provenance(
            kind=kind_from_origin("cell"),
            source=t("shell.controller.row", row=f"{row + 1:,}", value=name),
            steps=steps,
        )

    def search_hits(self) -> list[Hit]:
        """Columns and catalog entries as searchable hits."""
        hits: list[Hit] = []
        model = getattr(self.window, "catalog", None)
        if model is not None:
            for index in range(model.topLevelItemCount()):
                root = model.topLevelItem(index)
                hits.append(("item", root.text(0), root.text(1)))
                for child in range(root.childCount()):
                    item = root.child(child)
                    hits.append(("column", item.text(0), item.text(1)))
        return hits

    def start_tour(self) -> GuidedTour:
        """Show the guided tour over the window, starting at the first stop."""
        if self.tour is None:
            self.tour = GuidedTour(self.theme_name, self.window)
            self.tour.finished.connect(self._on_tour_finished)
        self.tour.index = 0
        self.tour._refresh()
        self.tour.show()
        self.tour.raise_()
        return self.tour

    def _on_tour_finished(self) -> None:
        """Remember that the tour was seen, so it is not pushed again."""
        self.notify(t("shell.controller.tour_finished"), "info")

    def open_palette(self) -> CommandPalette:
        """Show Ctrl+K over the window's own actions."""
        if self.palette is None:
            self.palette = CommandPalette(self.window, self.theme_name)
        self.palette.set_query("")
        self.palette.show()
        self.palette.field.setFocus()
        return self.palette

    def apply_template(self, payload: dict[str, Any]) -> int:
        """Put a template's cards on the designer canvas and say how many."""
        designer = getattr(self.window, "designer", None)
        cards = list(payload.get("design", {}).get("cards", []))
        if designer is None:
            self.notify(t("shell.controller.template", name=payload.get("name")), "info")
            return 0
        designer.canvas.clear()
        for card in cards:
            designer.canvas.add_widget(
                MarkType(str(card["mark"])),
                str(card.get("title", "")),
                span=int(card.get("span", 4)),
                row=int(card.get("row", 0)),
                column=int(card.get("column", 0)),
            )
        self.show_tab(getattr(self.window, "designer_scroll", None))
        self.notify(t("shell.controller.template_applied", name=payload.get("name")), "success")
        return len(cards)

    def _on_preview_requested(self, path: str) -> None:
        """المعاينة بتملّي تاب «جداول المستند» من نفس الملف، لو المستند فيه جداول."""
        filler = getattr(self.window, "show_document_tables", None)
        if filler is not None:
            filler(Path(path))

    def _measurement_preview(self, path: str) -> dict[str, Any]:
        """ملف قياس: القارئ بيتنادى صراحةً من زراره، والمعاينة بترجع كبيانات للشاشة."""
        request = ImportRequest(path=Path(path), table_name="measurement")
        return preview_measurement(request).as_dict()

    def _on_import_requested(self, path: str, table_name: str) -> None:
        """The import screen asked for a file: load it into the open window."""
        sheet = None
        if self.import_screen is not None:
            sheet = self.import_screen.chosen_sheet()
        # سطر «يستورد: …» بيتنضف لما القراءة تخلص — في `_after_load` أو
        # `_on_load_failed`. التنضيف هنا كان بيسبق كتابة السطر نفسه: الشاشة
        # بتبعت الإشارة الأول وبعدها بتكتب «يستورد»، فالكتابة كانت بتغلب.
        self.load_path(path, table_name or "src", sheet=sheet)

    def _asks_for_password(self, target: Path) -> bool:
        """هل الملف ده مقفول بكلمة سر فعلية (مش مشفّر بصلاحيات)؟."""
        if target.suffix.lower() != ".pdf":
            return False
        from omni.pdf.document import PDF_LOCK_PASSWORD, pdf_lock  # noqa: PLC0415

        try:
            return pdf_lock(target) == PDF_LOCK_PASSWORD
        except Exception:  # ملف مش مقروء للميتاداتا: الفتح نفسه هيقول السبب
            return False

    def ask_for_password_here(self, file_name: str) -> None:
        """اسأل كلمة السر في حوار ظاهر من أي مسار فتح (DF-289).

        السكوت أسوأ من السؤال: ملف PDF مقفول بكلمة سر كان بيتفتح من «افتح ملف»
        ومفيش أي حاجة بتحصل على الشاشة، فالمستخدم بيحسب البرنامج علّق. الحوار
        بيسأل، والكلمة بتكمّل نفس الملف اللي المستخدم اختاره.
        """
        if not self.window.isVisible():
            # نافذة مش ظاهرة (سكربت أو تست): مفيش حوار يتعرض، والسطر بيقول
            # السبب بدل السكوت.
            self.notify(t("shell.import.password_needed", name=file_name), "warning")
            return
        from PySide6.QtWidgets import QLineEdit  # noqa: PLC0415

        secret, accepted = QInputDialog.getText(
            self.window,
            t("shell.common.open_file"),
            t("shell.import.password_label", name=file_name),
            QLineEdit.EchoMode.Password,
        )
        if accepted and secret:
            self._on_password_submitted(file_name, secret)
            return
        # الإلغاء مش «الملف مقفول» وبس: المستخدم قفل الحوار، فلازم يعرف إن
        # الملف ما اتفتحش خالص (DF-290).
        self.notify(t("shell.controller.open_cancelled", name=file_name), "warning")

    def _on_password_submitted(self, file_name: str, secret: str) -> None:
        """المستخدم كتب كلمة السر: افتح نفس الملف اللي طلبها، بنفس الورقة والبلوك."""
        pending = getattr(self, "_pending_password", None)
        # الكلمة بتخص الملف اللي طلبها؛ لو الحقل اتعمر لملف تاني في النص،
        # منفتحش ملف غير اللي المستخدم شايف اسمه.
        if pending is None or pending[0].name != file_name:
            return
        target, table, sheet, block = pending
        from omni.pdf.document import (  # noqa: PLC0415 - عند الحاجة بس
            PDF_LOCK_PASSWORD,
            pdf_lock,
            remember_password,
        )

        if pdf_lock(target, secret) == PDF_LOCK_PASSWORD:
            # الكلمة غلط: الحقل بيفضل ظاهر، والسطر بيقول — مش رحلة فاشلة
            # بتقول للمستخدم إن الملف تالف.
            if self.import_screen is not None:
                self.import_screen.ask_for_password(target.name)
                self.import_screen.status.setText(
                    t("shell.import.password_wrong", name=target.name)
                )
            return
        # الكلمة الصح بتفضل متاحة لبقية مسارات القراءة لنفس الملف في الجلسة
        # (الجداول والصور)، من غير ما تتكتب في لوج أو على القرص.
        remember_password(target, secret)
        self._pending_password = None
        self.load_path(target, table, sheet=sheet, block=block, password=secret)

    def set_demo(self, session: DemoSession) -> Badge:
        """Say on every tab that this is a demonstration, and whose data it shows.

        The banner is a badge in the shell's own toolbar rather than a dialog: a
        demonstration that a click can dismiss is one a screenshot can lose, and
        a screenshot is what a demonstration is for.
        """
        self.demo = session
        if self.demo_banner is None:
            self.demo_banner = Badge(t("shell.demo.banner"), tone="warning", parent=self.window)
            self.demo_banner.setObjectName("demoBanner")
            self.demo_banner.setToolTip(t("shell.demo.project", name=session.project_name))
            if self.toolbar is not None:
                self.toolbar.addSeparator()
                self.toolbar.addWidget(self.demo_banner)
        return self.demo_banner

    def notify(self, text: str, tone: str = "info") -> Any:
        """Push one notice into the notification centre."""
        if self.notifications is None:
            return None
        return self.notifications.push(text, tone)

    def track_job(self, name: str, runner: Any) -> Any:
        """Follow a task runner in the job centre, and open it so it is seen."""
        if self.jobs is None:
            return None
        dock = getattr(self, "jobs_dock", None)
        if dock is not None:
            dock.setVisible(True)
            dock.raise_()
        return self.jobs.track(name, runner)

    def refresh_breadcrumbs(self) -> list[tuple[str, str]]:
        """Rebuild the trail: project, dataset, open tab."""
        if self.breadcrumbs is None:
            return []
        trail: list[tuple[str, str]] = [
            (t("shell.common.project"), "project"),
            (self.dataset_label, "dataset"),
        ]
        tabs = getattr(self.window, "tabs", None)
        if tabs is not None:
            trail.append((tabs.tabText(tabs.currentIndex()), "tab"))
        self.breadcrumbs.set_path(trail)
        return trail

    def _on_home_action(self, role: str) -> None:
        """Every button on the home screen does the thing its label says.

        ``open`` asks for a file, ``import`` goes to the import screen,
        ``template`` goes to the template gallery, ``demo`` opens the first
        sample project. A role nothing claims still answers with a notice, so a
        future button can never look dead in the user's hands.
        """
        if role == "open":
            self.choose_file()
        elif role == "import":
            self.show_tab(self.import_screen)
        elif role == "template":
            if self.templates is None:
                self.notify(t("shell.home.no_templates"), "warning")
                return None
            self.show_tab(self.templates)
        elif role == "demo":
            self.load_sample(self._first_sample_id())
        elif role == "quality":
            self.show_tab(self.assurance)
        elif role == "clean":
            self.open_clean()
        elif role == "analysis":
            self.show_tab(self.analysis)
        else:
            self.notify(t("shell.controller.selected", name=role), "info")

    def _on_sample_chosen(self, sample_id: str) -> None:
        """A sample was chosen from the home screen."""
        self.load_sample(sample_id)

    def _first_sample_id(self) -> str:
        """The first sample the app offered, for the "try the samples" button."""
        if not self.samples:
            return ""
        return str(self.samples[0].get("id", ""))

    def _grid_model(self) -> Any:
        """The grid's model, or None when the window has no grid."""
        grid = getattr(self.window, "grid", None)
        return grid.model() if grid is not None else None

    def _account_names(self) -> list[str]:
        """The account groups the design's tree lists, in the order it lists them."""
        return [t(name) for name in ACCOUNT_GROUPS]

    def _account_rows(self) -> list[tuple[str, int | None]]:
        """The account groups, with no count until a screen counts one."""
        return [(name, None) for name in ACCOUNT_GROUPS]

    def navigate_side(self, key: str) -> bool:
        """Open the tab a side-bar destination stands for.

        The report screen is not built yet, so it says so in the status bar
        rather than opening something that is not there; the tax screen is.
        """
        # One map, not two: the highlight and the tab come from the same place,
        # so a destination cannot light up and open something else. A key with
        # nothing behind it does not light up at all; it says so and stays put.
        targets = self._nav_screens()
        target = targets.get(key)
        if target is None:
            label = dict(NAV_ITEMS).get(key, key)
            self.window.statusBar().showMessage(t("shell.controller.not_built", label=label))
            return False
        self.side_nav.select(key)
        self.show_tab(target)
        # شريط المراحل مؤشر: بيتحرك مع الشاشة اللي قدام (في _apply_focus_mode)
        # مش مع ضغطة التنقّل، عشان مايقولش «استيراد» وإنت في كشف البنك.
        return True

    # ---------- the project file ----------
    def reload_screens(self) -> int:
        """Point every screen at the table that is open now.

        The dashboard keeps the dimension and the measure it was handed, so a
        file opened after another one went on charting the old file's columns,
        and a filter on a column of the old file was quietly a filter on nothing.
        """
        model = self._grid_model()
        drawn = 0
        if model is not None:
            drawn = self.dashboard.set_model(model)
        self.update_kpis()
        return drawn

    def project_state(self) -> ProjectFile:
        """What the window holds right now, as the file it would be saved to."""
        target = self.load_state.get("target")
        source = str(target) if target is not None else ""
        review = getattr(self, "review_screen", None)
        decisions: list[Decision] = []
        if review is not None:
            for entry in review.log():
                decisions.append(
                    Decision(
                        row=entry.row,
                        column=entry.column,
                        reason=entry.reason,
                        accepted=entry.accepted,
                        decided_at=entry.decided_at,
                        decided_by=reviewer(),
                    )
                )
        dashboard = getattr(self, "dashboard", None)
        filters = dashboard.active_filters() if dashboard is not None else {}
        chart = dashboard.chart_state() if dashboard is not None else {}
        bookmarks = dashboard.bookmarks_state() if dashboard is not None else []
        return ProjectFile(
            source=source,
            source_hash=file_sha256(source) if source and Path(source).is_file() else "",
            dataset=self.dataset_label,
            theme=self.theme_name,
            decisions=decisions,
            filters={str(key): str(value) for key, value in filters.items()},
            chart={str(key): str(value) for key, value in chart.items()},
            bookmarks=list(bookmarks),
        )

    def save_project(self, path: str | Path | None = None) -> Path | None:
        """Write the project, and say where it went."""
        target = Path(path) if path is not None else self._ask_project_path(save=True)
        if target is None:
            return None
        state = self.project_state()
        if not state.source:
            self.notify(t("shell.project.no_file"), "warning")
            return None
        written = save_project(target, state)
        self._project_path = written
        self.notify(t("shell.project.saved", name=written.name), "success")
        return written

    def open_project(self, path: str | Path, *, choice: str = "") -> bool:
        """Open a saved project, and never put its decisions on other data.

        When the data file changed since the save, the reader chooses: open the
        file as it is without the old decisions, or read the saved decisions
        without linking them to anything. Nothing is linked automatically.
        """
        try:
            project = load_project(path)
        except (OSError, ValueError) as error:
            self.notify(
                t(
                    "shell.project.open_failed",
                    reason=arabic_reason(error, doing=t("shell.doing.open_project")),
                ),
                "danger",
            )
            return False
        matches, message = verify_source(project)
        if not matches and not choice:
            self.changed_source.emit(message)
            choice = self._ask_changed_source(message)
            if not choice:
                self.notify(t("shell.project.cancelled"), "warning")
                return False
        if not matches and choice == "read_only":
            self._show_saved_decisions(project)
            self.notify(t("shell.project.read_only"), "info")
            return True
        self._project_path = Path(path)
        self._apply_theme(project.theme)
        if project.source and Path(project.source).is_file():
            # The read runs on a worker thread, so the filters and the decisions
            # are put back when the table has landed, not before it replaces them.
            self._pending_project = project if matches else None
            self.load_path(project.source)
        elif project.source:
            self.notify(t("shell.project.source_missing"), "warning")
        self.notify(t("shell.project.opened", name=Path(path).name), "success")
        return True

    def _ask_changed_source(self, message: str) -> str:
        """Ask the reader what to do when the data file changed since the save.

        Two answers and nothing else: open the file as it is and leave the old
        decisions behind, or read the saved decisions with nothing behind them.
        Neither answer links a decision to a row it was not made on.
        """
        from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415 - only when asked

        box = QMessageBox(self.window)
        box.setIcon(QMessageBox.Icon.Warning)
        box.setWindowTitle(t("shell.project.changed_title"))
        box.setText(message)
        as_is = box.addButton(t("shell.project.open_as_is"), QMessageBox.ButtonRole.AcceptRole)
        read_only = box.addButton(
            t("shell.project.read_only_choice"), QMessageBox.ButtonRole.ActionRole
        )
        box.addButton(t("shell.project.cancel"), QMessageBox.ButtonRole.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        if clicked is as_is:
            return "as_is"
        if clicked is read_only:
            return "read_only"
        return ""

    def _apply_theme(self, mode: str) -> None:
        """Paint the window in the project's own mode, when it is one we offer."""
        from PySide6.QtWidgets import QApplication  # noqa: PLC0415 - only when asked

        from omni.ui import b_theme  # noqa: PLC0415 - only when asked

        if mode not in ("light", "dark"):
            return
        application = QApplication.instance()
        if isinstance(application, QApplication):
            b_theme.set_mode(application, mode)
            self.theme_name = mode

    def _restore_view(self, project: ProjectFile) -> int:
        """Put the saved filters and chart back on the dashboard."""
        dashboard = getattr(self, "dashboard", None)
        if dashboard is None:
            return 0
        # العروض بتتحمّل قبل الحالة: القايمة اللي القارئ بيختار منها بتتحدد من
        # الملف، والحالة اللي فوقها هي اللي كانت مفتوحة آخر مرة.
        dashboard.set_bookmarks(list(project.bookmarks))
        return int(dashboard.restore_state(filters=project.filters, chart=project.chart))

    def _show_saved_decisions(self, project: ProjectFile) -> None:
        """Put the saved decisions on screen as text, with no row behind them."""
        review = getattr(self, "review_screen", None)
        if review is None:
            return
        review.show_saved([decision.line() for decision in project.decisions])

    def _restore_decisions(self, project: ProjectFile) -> None:
        """Bring the saved decisions back into the review log they came from."""
        from omni.ui.shell.review_screen import ReviewDecision  # noqa: PLC0415 - same package

        review = getattr(self, "review_screen", None)
        if review is None:
            return
        review.restore(
            [
                ReviewDecision(
                    row=decision.row,
                    column=decision.column,
                    reason=decision.reason,
                    accepted=decision.accepted,
                    decided_at=decision.decided_at,
                )
                for decision in project.decisions
            ]
        )

    def _ask_project_path(self, *, save: bool) -> Path | None:
        """Ask where the project lives."""
        from PySide6.QtWidgets import QFileDialog  # noqa: PLC0415 - only when asked

        if save:
            chosen, _selected = QFileDialog.getSaveFileName(
                self.window, t("shell.project.save"), str(Path.home()), "*.omniproj.json"
            )
        else:
            chosen, _selected = QFileDialog.getOpenFileName(
                self.window, t("shell.project.open"), str(Path.home()), "*.omniproj.json"
            )
        return Path(chosen) if chosen else None

    def update_kpis(self) -> int:
        """Fill the strip for the screen in front, from what that screen computed.

        A measure nobody computed is passed as ``None``, and the card shows a
        dash: a zero would claim the check found nothing when it never ran.
        """
        tabs = getattr(self.window, "tabs", None)
        current = tabs.currentWidget() if tabs is not None else None
        if current is getattr(self, "assurance", None):
            return self._kpis_for_assurance()
        model = self._grid_model()
        rows = model.rowCount() if model is not None else 0
        if self.home is not None:
            self.home.show_empty(rows == 0)
            columns, preview, numeric = self._home_preview(model)
            self.home.set_preview(columns, preview, numeric)
            # بعد ما الملف يفتح، الكارت بيقول الخطوة الجاية بالاسم وبزرار حقيقي.
            # من غير ملف مفيش خطوة جاية، فالكارت بيتخفي بدل ما يعد وعدًا فاضي.
            if rows:
                self.home.set_next_step(2, t("shell.steps.quality"), len(STEPS))
            else:
                self.home.next_card.setVisible(False)
        # كارت «الصفوف المحمّلة» اتشال (قرار الوالد، ٢٥ ديسمبر ٢٠٢٦): نفس العدد
        # مكتوب في سطر الملف فوق وفي شريط الحالة تحت، والكارت كان طالع فوق سطر
        # التابات ومتقاطع مع سطر الملف. الرقم مش جديد، ومكانه الغلط.
        cards: list[Kpi] = []
        # كارت «ملاحظات الجودة» بيظهر بعدد محسوب أو مايظهرش خالص: كارت فاضي
        # بشرطة بيتقري فراغ، والقاعدة إن القسم اللي مالوش بيانات بيتشال.
        notes = getattr(self, "assurance", None)
        if notes is not None and notes.has_run():
            cards.append(Kpi(t("shell.kpi.quality_notes"), len(notes.findings()), tone="accent"))
        # زمن المعالجة بيظهر لما يكون مقاس؛ «لم يُقس» في كل شاشة ضجيج مش معلومة.
        if isinstance(self.load_state.get("elapsed_ms"), (int, float)):
            cards.append(Kpi(t("shell.kpi.elapsed"), self._elapsed_text()))
        return self._set_kpi_cards(cards)

    def _home_preview(self, model: Any) -> tuple[list[str], list[tuple[Any, ...]], set[str]]:
        """أول صفوف الجدول المفتوح، عشان الرئيسية تبقى فيها بيانات حقيقية."""
        if model is None:
            return [], [], set()
        try:
            columns = list(model.columns)
            # الأعمدة بتتكتب بالاسم زي ما الموديل شايفها: الجدول ممكن يكون
            # مفتوح على مجموعة أعمدة أقل من اللي في المصدر، و«*» بترجّع
            # صفوف أعرض من الأعمدة اللي في الشاشة.
            select = ", ".join(identifier(name) for name in columns)
            # الأسماء جاية من `identifier()` والمصدر من الموديل نفسه، مش من
            # نص المستخدم، فالسطر مش قابل للحقن؛ والـnoqa مكتوب بالسبب.
            rows = model.query(
                f"SELECT {select} FROM {model.source} LIMIT {HOME_PREVIEW_ROWS}"  # noqa: S608
            )
            numeric = set(model.numeric_columns())
        except Exception:  # جدول ما اتقراش مش سبب تكسر الرئيسية
            return [], [], set()
        return columns, [tuple(row) for row in rows], numeric

    def _elapsed_text(self) -> str:
        """How long the last load took, or that it was not measured."""
        elapsed = self.load_state.get("elapsed_ms")
        if not isinstance(elapsed, (int, float)):
            return t("shell.kpi.elapsed.unmeasured")
        seconds = elapsed / 1000.0
        # تحت العشرة ثواني الرقم بيتقرا «0.00» فيبان كأنه مش مقاس: خانتين
        # عشريتين. الخانات بتتطلب من وحدة الصيغة، مش من f-string: كل سطح تاني
        # بيكتب أرقامه من هناك، وأي تغيير في شكل الرقم لازم يوصل السطر ده.
        shown = number_text(
            seconds,
            "number",
            places=2 if seconds < TENTH_DECIMAL_BELOW_S else 1,
            grouped=False,
        )
        return t("shell.kpi.elapsed.value", seconds=shown)

    def _set_kpi_cards(self, cards: list[Kpi]) -> int:
        """Hand the strip its cards for the screen in front, or hide it empty."""
        self.kpi.set_cards(cards)
        # شريط بلا كروت بيقعد فراغ بعرض الشاشة فوق التابات.
        self.kpi.setVisible(bool(cards))
        return len(cards)

    def _kpis_for_assurance(self) -> int:
        """The audit's own numbers: findings, errors, warnings, roles read.

        A "share of rows that passed" card used to sit here. It could never be
        computed: every finding carries the entry it belongs to, not a row
        number (measured: ``reference.row`` is None for all of them), so the
        share stayed "—" on every run. A card that always shows a dash takes
        space and says nothing, so it is gone until the engine reports rows.
        """
        screen = self.assurance
        if not screen.has_run():
            # No scan has run, so there is no count: a zero here would say the
            # audit looked and found nothing.
            return self._set_kpi_cards(
                [
                    Kpi(t("shell.kpi.findings"), None),
                    Kpi(t("shell.kpi.errors"), None, tone="danger"),
                    Kpi(t("shell.kpi.warnings"), None, tone="warning"),
                    Kpi(t("shell.kpi.roles_read"), None),
                ]
            )
        findings = screen.findings()
        counts = summarise(findings)
        return self._set_kpi_cards(
            [
                Kpi(t("shell.kpi.findings"), len(findings)),
                Kpi(t("shell.kpi.errors"), counts.get(Severity.ERROR, 0), tone="danger"),
                Kpi(t("shell.kpi.warnings"), counts.get(Severity.WARNING, 0), tone="warning"),
                Kpi(t("shell.kpi.roles_read"), screen.roles_read()),
            ]
        )

    def show_tab(self, widget: Any) -> bool:
        """Bring one of the shell's tabs to the front, if it exists."""
        tabs = getattr(self.window, "tabs", None)
        if widget is None or tabs is None:
            return False
        # جدول كبير: تحليل الميزان اتأجل وقت الفتح، وبيتحسب أول ما شاشته تتفتح.
        if getattr(self, "_balance_pending", None) is not None:
            self._settle_pending_balance()
        index = tabs.indexOf(widget)
        if index < 0:
            # A widget inside a tab answers for the tab that holds it: the data
            # grid sits inside the card, and asking for the grid must still
            # bring its tab to the front instead of doing nothing.
            parent = widget.parentWidget()
            while index < 0 and parent is not None:
                index = tabs.indexOf(parent)
                parent = parent.parentWidget()
        if index < 0:
            return False
        tabs.setCurrentIndex(index)
        return True

    def choose_file(self) -> None:
        """Ask for a data file and load what the user picked."""
        path, _selected = QFileDialog.getOpenFileName(
            self.window,
            t("shell.common.open_file"),
            str(Path.home()),
            t("shell.controller.file_filters", patterns=supported_file_patterns()),
        )
        if path:
            self.load_path(path)

    def load_path(
        self,
        path: str | Path,
        table: str | None = None,
        sheet: str | None = None,
        block: int = 1,
        password: str | None = None,
    ) -> dict[str, Any] | None:
        """Open one file without stopping the window while it is read.

        A 50,000-row workbook took 77 seconds to read and the window answered
        nothing at all until it finished. The read now runs on a worker thread
        and the window shows the job; only the part that puts the table on
        screen happens here, when the read is done.
        """
        target = Path(path)
        # اسم الملف اللي البرنامج شغال عليه، من الملف نفسه. أي شاشة بتعرض
        # «الملف: …» بتقرا من هنا — مش من اسم الجدول الداخلي (`src_2`)، اللي
        # كان بيطلع لمحمد في سطر النطاق وفوقه اسم الملف الصح.
        self._loaded_file_name = target.name
        prepare = getattr(self.window, "prepare_load", None)
        if prepare is None:
            self.report_problem(t("shell.controller.no_loader"), str(target))
            return None
        if self.loader is not None and self.loader.is_running():
            self.notify(t("shell.controller.load_busy"), "warning")
            return None
        # ملف مقفول بكلمة سر فعلية: الحقل بيظهر في الشاشة، ومفيش رسالة خطأ
        # بتقول «تالف» ولا رحلة فاشلة للخيط العامل قبل ما نسأل.
        if password is None and self._asks_for_password(target):
            self._pending_password = (target, table or "src", sheet, block)
            screen = self.import_screen
            # شاشة الاستيراد عندها حقل في مكانها، فبيتعمر دايمًا. مسار «افتح
            # ملف» مالوش حقل ظاهر، فكان بيسكت تمامًا: لا رسالة ولا سؤال ولا
            # صفوف (DF-289). فالحوار بيظهر كمان لما الشاشة مش ظاهرة.
            if screen is not None:
                screen.ask_for_password(target.name)
                if screen.isVisible():
                    return None
            self.ask_for_password_here(target.name)
            return None
        self.load_state = {
            "target": target,
            "table": table or "src",
            "sheet": sheet,
            "block": block,
            "facts": None,
            "error": None,
            # من أول طلب التحميل لحد ما آخر صف يبقى على الشاشة: الرقم اللي
            # البطاقة بتقوله، مش تقدير.
            "started": time.perf_counter(),
        }
        runner = TaskRunner(self.window)
        self.loader = runner
        runner.finished.connect(self._on_load_read)
        runner.failed.connect(self._on_load_failed)
        base_table = self.load_state["table"]

        def work(report: Any, should_cancel: Any) -> dict[str, Any]:
            report(5)
            prepared = prepare(target, base_table, sheet=sheet, block=block, password=password)
            report(80)
            if should_cancel():
                raise JobCancelledError
            return cast("dict[str, Any]", prepared)

        if self.jobs is not None:
            self.track_job(t("shell.controller.loading", name=target.name), runner)
        self.notify(t("shell.controller.loading", name=target.name), "info")
        runner.start(work)
        return None

    def wait_for_load(self, timeout: float = 120.0) -> dict[str, Any] | None:
        """Block until the file being opened has landed, for a script or a test."""
        runner = self.loader
        if runner is None:
            return None
        runner.wait(timeout)
        application = QApplication.instance()
        if application is not None:
            application.processEvents()
        return self.load_state.get("facts")

    def _clear_import_status(self) -> None:
        """امسح «يستورد: …» بعد ما القراءة تخلص — نجحت أو فشلت."""
        screen = getattr(self, "import_screen", None)
        if screen is not None:
            screen.clear_status()

    def _on_load_read(self, prepared: dict[str, Any]) -> None:
        """The read is done: put the table on screen, here on the interface thread."""
        apply_load = getattr(self.window, "apply_load", None)
        if apply_load is None:
            return
        try:
            facts = apply_load(prepared)
        except Exception as error:  # a bad file is a message, never a silent no-op
            self._on_load_failed(f"{type(error).__name__}: {error}")
            return
        self.load_state["facts"] = facts
        self.clear_error_details()
        self._after_load(facts)
        self._clear_import_status()

    def _on_load_failed(self, message: str) -> None:
        """A read that failed is reported with the reason, and never silently."""
        target = self.load_state.get("target")
        name = target.name if target is not None else ""
        self.load_state["error"] = message
        # الجملة اللي المستخدم بيقراها عربية وتقول إيه يعمل؛ نص الاستثناء تحت
        # للدعم، مش رسالة.
        # النص العربي اللي الخدمة بنته بيوصل زي ما هو؛ `explain` للاستثناءات
        # اللي لسه إنجليزي.
        reason = user_reason(message)
        found = re.search(r"\[(OMNI-[A-Z]+-\d+)\]", message)
        code = found.group(1) if found is not None else ""
        self.report_problem(
            t("shell.controller.load_failed", source=name),
            reason,
            # الكود وسم واحد في آخر السطر (DF-283): الكود اللي جوّه السبب
            # بيتشال من الجملة، وبيرجع تاني كوسم بعد آخر فاصل.
            notice=t(
                "shell.controller.load_failed_why",
                source=name,
                reason=re.sub(r"^\[OMNI-[A-Z]+-\d+\]\s*", "", reason),
                code=code or "—",
            ),
        )
        self.offer_error_details(
            message,
            self._short_failure_line(name, message),
            full_sentence=reason,
        )
        self._clear_import_status()

    def update_project_bar(self, facts: dict[str, Any] | None = None) -> int:
        """Put the open project on its bar: which file, how many rows, how many columns.

        The numbers come from the table the window is showing, never from the
        loader's message: a bar that counts one thing while the grid shows another
        is worse than no bar.
        """
        bar = getattr(self, "project_bar", None)
        if bar is None:
            return 0
        label = str(facts["dataset"]) if facts and "dataset" in facts else self.dataset_label
        bar.title.setText(label)
        # الرقم من نفس المصدر اللي شريط الحالة بيقرا منه، وإلا الشريحة والشريط
        # بيقولوا رقمين مختلفين لنفس الملف.
        model = self._grid_model()
        window = getattr(self, "window", None)
        if model is not None and window is not None and hasattr(window, "dataset_counts"):
            rows, columns = window.dataset_counts()
            # ملف جديد اتحمّل ولسه ماوصلش للنافذة: أرقامه هو اللي تتكتب، وإلا
            # الشريحة بتفضل تقول أرقام الملف القديم لحد ما النافذة تبدّل.
            if facts and "rows" in facts and int(facts["rows"]) != rows:
                rows = int(facts["rows"])
                named = facts.get("columns")
                if isinstance(named, (list, tuple)):
                    columns = len(named)
        else:
            rows = int(facts["rows"]) if facts and "rows" in facts else 0
            columns = len(getattr(model, "columns", []) or []) if model is not None else 0
        for chip in list(bar.chips):
            bar.chip_row.removeWidget(chip)
            chip.deleteLater()
        bar.chips.clear()
        # كل شريحة بتعلن حسابها: التدقيق بيقبل الرقم اللي معاه تعبير، وبيفضّل
        # يمسك الرقم المكتوب بالإيد.
        bar.add_chip(
            count_of(rows, "shell.project.rows", latin=True, group=True), "info", source="len(rows)"
        )
        bar.add_chip(
            count_of(columns, "shell.project.columns", latin=True), "plain", source="len(columns)"
        )
        return len(bar.chips)

    def _after_load(self, facts: dict[str, Any]) -> None:
        """Everything the window does once a table is in front of the user."""
        # قايمة الشيتات بتتعمر من الحقائق نفسها، من أي مسار فتح (شاشة أو CLI).
        # ومسار سطر الأوامر مابيملاش `load_state`، فبناخد الملف من الحقائق عشان
        # تبديل الشيت يلاقي الملف اللي يتقرا منه.
        if facts.get("source") and not self.load_state.get("target"):
            self.load_state["target"] = Path(str(facts["source"]))
            self.load_state.setdefault("table", str(facts.get("table") or "src"))
        self._fill_sheet_switcher(facts)
        started = self.load_state.get("started")
        if started is not None:
            self.load_state["elapsed_ms"] = (time.perf_counter() - started) * 1000.0
        summary = t(
            "shell.controller.loaded",
            name=facts["dataset"],
            rows=count_of(facts["rows"], "shell.project.rows", latin=True, group=True),
        )
        self.notify(summary, "success")
        self.update_project_bar(facts)
        self.show_tab(getattr(self.window, "grid", None))
        if getattr(self, "dashboard", None) is not None:
            # The dashboard is built over the table that is open now, so a new
            # file has to hand it the new model instead of the old one.
            self.dashboard.set_model(self._grid_model())
        pending = self._pending_project
        if pending is not None:
            self._pending_project = None
            self._restore_view(pending)
            self._restore_decisions(pending)
        self._point_screens_at_model()
        empty = getattr(self.home, "empty", None)
        if empty is not None:
            empty.setVisible(False)
        # The source viewer opens when the user picks a value, not when a file
        # loads: open here it took 293 of the window's 900 pixels and pushed the
        # screens into a band with white space under them.
        source = getattr(self.window, "source_dock", None)
        if source is not None:
            source.setVisible(False)
        grid = getattr(self.window, "grid", None)
        opener = getattr(self.window, "open_source_viewer", None)
        if grid is not None and opener is not None and not getattr(self, "_source_wired", False):
            # Picking a cell is the user asking for its source: that opens it.
            grid.clicked.connect(lambda *_: opener())
            self._source_wired = True
        self.refresh_breadcrumbs()
        self.update_kpis()

    def _point_screens_at_model(self) -> int:
        """خلّي كل شاشة بتقرا الجدول المفتوح تقرا منه فعلًا.

        الشاشات اللي بتتحسب من الجدول (التحليل، المراجعة، الفحص، المقارنة)
        لازم تتحوّل لنفس المصدر بعد أي تحميل أو أي جدول ناتج (فصل/دمج/تحديد)،
        وإلا بتفضل بتعرض جدول قديم.
        """
        model = self._grid_model()
        if model is None:
            return 0
        analysis = getattr(self, "analysis", None)
        if analysis is not None:
            analysis.set_source(model.connection, model.source)
        # نوع المستند من الجدول المفتوح: الشيب، والتاب اللي بيفتح، وتحليله.
        # مكانه هنا (بعد ما الشاشات اتوجّهت للجدول) وبره `if bar is not None`:
        # البلوك ده كان مربوط بوجود شريط الملف، فلو الشريط مش موجود (أو في مسار
        # فتح تاني) التصنيف والتحليل ما كانوش بيوصلوا للشاشة — اللي حصل في
        # مراجعة 0.1.23. وبيتقال قبل توصيل كشف البنك لأنه بيقرا `_document_kind`.
        kind, profile = self.open_table_profile(model)
        self.apply_content_kind(kind)
        classification = self.classify_open_document(model)
        self.apply_document_kind(classification)
        self.apply_screen_defaults(model, kind, profile)
        self.apply_document_tab(classification)
        self.apply_kind_analysis(model, classification)
        review = getattr(self, "review_screen", None)
        if review is not None:
            review.set_model(model)
        assurance = getattr(self, "assurance", None)
        if assurance is not None:
            # The engine reads the same view the grid reads.
            assurance.set_source(model.connection, model.source)
            # ومشاكل الاستيراد بتتكتب على شاشة الفحص بنصّها، مش تفضل رقم في
            # لوحة بتتقفل.
            report = getattr(model, "ingest_report", None) or {}
            assurance.set_import_issues(report.get("issues") if isinstance(report, dict) else ())
        cross = getattr(self, "cross_source", None)
        if cross is not None:
            # نفس الاتصال اللي الشبكة بتقرأ منه، فمفيش نسخة تانية من البيانات.
            cross.set_connection(model.connection, model.source)
        # شريط «الملف الحالي» من نفس الحالة اللي الشاشات بتقرا منها: الجدول
        # اللي في الشبكة. قبل كده كان بيتحدّث من مسار التحميل بس، فكان بيفضل
        # «مفيش ملف مفتوح» وجدول مفتوح على الشاشة.
        bar = getattr(self.window, "file_context", None)
        if bar is not None:
            # تاب «جداول المستند» بيتحدّد من الملف اللي اتفتح فعلًا، من نفس
            # المسار اللي بيغذّي شريط الملف — مش من مسار تحميل بعينه.
            shown = self.load_state.get("target")
            if shown is not None and hasattr(self.window, "show_document_tables"):
                self.window.show_document_tables(Path(shown))
            bar.show_file(
                source=self.file_display_name(),
                rows=int(model.rowCount()),
                columns=len(getattr(model, "columns", []) or []),
                # عدد الشيتات من القايمة اللي اتعمرت من المصنف، مش تقدير.
                sheets=len(getattr(self, "_sheet_names", ()) or ()) or 1,
            )
        # البنوك: الدفاتر من الجدول المفتوح، والكشف من ملف. لو الجدول مش دفاتر
        # الشاشة بتقول كده، وسطر النطاق بيرجع يقول إنها محتاجة الاتنين.
        bank = getattr(self, "bank", None)
        self._bank_book_lines = 0
        if bank is not None and hasattr(bank, "set_book_from_table"):
            self._bank_book_lines = int(bank.set_book_from_table(model.connection, model.source))
        # الكشف نفسه من الجدول المفتوح لما يكون الملف كشف بنك: نفس التحليل
        # (تتابع الرصيد صف بصف) على الجدول المستورد، مش استيراد تاني.
        self._bank_statement_lines = 0
        kind = getattr(getattr(self, "_document_kind", None), "kind", None)
        if (
            bank is not None
            and kind == "bank_statement"
            and hasattr(bank, "set_statement_from_table")
        ):
            self._bank_statement_lines = int(
                bank.set_statement_from_table(model.connection, model.source)
            )
        # الإقفال: سجل الأصول من الجدول المفتوح لما يكون سجل أصول؛ ملف
        # الاستحقاقات يفضل ملف.
        month_end = getattr(self, "month_end", None)
        self._month_end_assets = False
        if month_end is not None and hasattr(month_end, "load_assets_from_table"):
            self._month_end_assets = (
                month_end.load_assets_from_table(model.connection, model.source) is not None
            )
        # الميزان: لو الجدول المفتوح ميزان مراجعة بيتعرض في بطاقته، ولو مش
        # ميزان البطاقة تفضل على حالها («افتح ملف») بدل ما تقول لكل ملف
        # «ده مش ميزان» — الملف مش لازم يعتذر عن إنه مش حاجة تانية.
        self._point_balance_at_model(model)
        self._apply_scope_notes(model.source)
        return 1

    def _point_balance_at_model(self, model: Any) -> None:
        """اعرض ميزان المراجعة من الجدول المفتوح، دائمًا على خيط عامل.

        تحليل الميزان بيمشي على كل صف ببايثون، وممنوع يشتغل على خيط الواجهة
        مهما كان حجم الجدول: ٢٠ ألف صف كانوا بياخدوا ٣٠ ثانية والفتح بيقف.
        الشاشة بتقول «بيتحسب…» وبتتحدّث لما يخلص.
        """
        month_end = getattr(self, "month_end", None)
        if month_end is None or not hasattr(month_end, "load_balance_from_frame"):
            return
        self._balance_pending = model.source
        self._settle_pending_balance()

    def _settle_pending_balance(self) -> None:
        """احسب الميزان اللي اتأجل وقت الفتح، على الجدول المفتوح دلوقتي."""
        month_end = getattr(self, "month_end", None)
        source = getattr(self, "_balance_pending", None)
        self._balance_pending = None
        model = self._grid_model()
        if month_end is None or source is None or model is None:
            return
        if not hasattr(month_end, "load_balance_from_frame"):
            return
        try:
            frame = model.connection.execute(f"SELECT * FROM {source}").pl()  # noqa: S608
        except Exception:
            return
        # التحليل نفسه على خيط عامل: ٢٠٠ ألف صف = دقايق ببايثون، وممنوع تقف
        # الشاشة عشانه. الشاشة بتقول «بيتحسب» وبتتحدّث لما يخلص.
        runner = getattr(self, "_balance_job", None)
        if runner is None:
            runner = TaskRunner(self)
            runner.finished.connect(self._on_balance_ready)
            self._balance_job = runner
        if runner.is_running():
            return
        self._balance_source = str(source)
        month_end.set_balance_pending() if hasattr(month_end, "set_balance_pending") else None

        def work(_report: Any, _should_cancel: Any) -> Any:
            from omni.analysis.trial_balance import analyse_trial_balance  # noqa: PLC0415

            return analyse_trial_balance(frame)

        runner.start(work)

    def _on_balance_ready(self, report: Any) -> None:
        """الميزان خلص في الخلفية: اعرضه على الشاشة."""
        month_end = getattr(self, "month_end", None)
        if month_end is None or report is None:
            return
        month_end.set_balance(report, source=str(getattr(self, "_balance_source", "")))
        if not getattr(report, "usable", False):
            month_end.clear_balance()

    def _apply_scope_notes(self, source: str) -> int:
        """كل تاب بيقول نطاقه من حالته هو: على الملف، ولا محتاج حاجة، ولا مفيش جدول.

        السطر ما بياخدش اسمًا من برّه وخلاص: بيسأل الشاشة نفسها
        (`has_source`) عشان ما يحصلش تناقض بين السطر وكارت تحته بيقول
        «لا جدول مفتوح».
        """
        # تاب «التحليل» مش في القايمة: الشريط فوقه بيقول «الملف ده: … صفوف … أعمدة»
        # وشريط الحالة تحت بيقول العدد، فسطر النطاق كان تالت مكان لنفس الكلام
        # (قرار الوالد، ٢٥ ديسمبر ٢٠٢٦ — التكرار في شريط بعرض الشاشة بيتشال).
        on_file = ("dashboard", "review_screen", "assurance", "cross_source")
        off_file = {
            "bank": (
                t("shell.scope.needs.bank_table")
                if int(getattr(self, "_bank_book_lines", 0))
                else (
                    t("shell.scope.needs.bank_statement_table")
                    if int(getattr(self, "_bank_statement_lines", 0))
                    else t("shell.scope.needs.bank")
                )
            ),
            "month_end": (
                t("shell.scope.needs.month_end_table")
                if getattr(self, "_month_end_assets", False)
                else t("shell.scope.needs.month_end")
            ),
            "tax": t("shell.scope.needs.tax"),
            "reviewers": t("shell.scope.needs.reviewers"),
            "pdf_excel": t("shell.scope.needs.pdf_excel"),
        }
        touched = 0
        for name in on_file:
            screen = getattr(self, name, None)
            if screen is None:
                continue
            refresh_scope_note(screen, source=self.file_display_name() if source else "")
            touched += 1
        partial = {
            "bank": t("shell.scope.partial.bank"),
            "month_end": t("shell.scope.partial.month_end"),
        }
        for name, needs in off_file.items():
            screen = getattr(self, name, None)
            if screen is None:
                continue
            wired = (
                int(getattr(self, "_bank_book_lines", 0))
                if name == "bank"
                else getattr(self, "_month_end_assets", False)
                if name == "month_end"
                else False
            )
            if wired and name in partial:
                # جزء من الشاشة على الملف المفتوح وجزء محتاج مستند تاني:
                # السطر بيقول الاتنين، مش واحد فيهم.
                refresh_scope_note(
                    screen, source=self.file_display_name() if source else "", partial=partial[name]
                )
                continue
            refresh_scope_note(
                screen, source=self.file_display_name() if source else "", needs=needs
            )
            touched += 1
        return touched

    def load_sample(self, sample_id: str) -> dict[str, Any] | None:
        """Write a sample project to the app's own folder and open its first table."""
        if not sample_id:
            self.report_problem(t("shell.controller.no_samples"), "")
            return None
        try:
            written = materialise(sample_id, app_data_dir() / "samples" / sample_id)
        except Exception as error:  # the user must see why nothing opened
            self.report_problem(
                t("shell.controller.sample_failed", name=sample_id),
                f"{type(error).__name__}: {error}",
            )
            return None
        first = next(iter(written.values()), None)
        if first is None:
            self.report_problem(t("shell.controller.sample_failed", name=sample_id), "")
            return None
        facts = self.load_path(first)
        if facts is not None:
            self.notify(
                t("shell.controller.sample_loaded", name=sample_id, rows=f"{facts['rows']:,}"),
                "success",
            )
        # A sample opens like any other file: in the background, so the notice
        # for it comes from the load itself once the table is on screen.
        return facts

    def report_problem(self, headline: str, detail: str, notice: str = "") -> None:
        """A failure the user has to see: a dialog with the reason, never silence.

        ``notice`` is the line that stays on screen after the dialog is closed.
        The dialog can carry the reason and still leave the notification saying
        only «مش قادر أفتح badtypes.csv» — a headline with no reason and no code
        reads as a dead end once the dialog is gone (DF-286).
        """
        QMessageBox.critical(self.window, headline, detail or headline)
        self.notify(notice or headline, "danger")

    @staticmethod
    def _short_failure_line(name: str, message: str) -> str:
        """سطر الشريط: اسم الملف والكود بس — الشرح الكامل مكانه الحوار والتلميح.

        الشريط ضيق، وجملة الخطأ الطويلة بتتقطع على ١٣٦٦px فاللي بيقراها مايشوفش
        آخرها. السطر القصير بيقول **إيه** فشل و**بأي كود**، والنص الكامل بيفضل
        في الحوار اللي بيفتح على الفشل وفي التلميح وفي زرار النسخ.
        """
        code = ""
        found = re.search(r"\[(OMNI-[A-Z]+-\d+)\]", message)
        if found is not None:
            code = found.group(1)
        return t("shell.problem.short", name=name or "—", code=code or "—")

    def offer_error_details(self, message: str, sentence: str = "", full_sentence: str = "") -> None:
        """DF-206: التفاصيل الكاملة ليها طريق للمستخدم — والسبب بيقعد جنب الزرار.

        الحوار بيقفل بعد ما المستخدم يقفله، فسطر الشريط بيفضل: **الجملة العربية**
        اللي بتقول السبب والخطوة، وجنبها زرار بينسخ النص الكامل للدعم. الاتنين
        بيختفوا أول تحميل ناجح.
        """
        status = getattr(self.window, "statusBar", None)
        if status is None:
            return
        bar = status() if callable(status) else status
        self._error_details = message
        self._error_full_sentence = full_sentence or sentence or message
        raw = sentence or message
        # RLE … PDF: فقرة باتجاه يمين-لليسار، فالكود في أولها بيقعد على اليمين
        # والجملة العربية بتتقرا بعده، واللاتيني جواها بيفضل LTR.
        self._error_sentence = "\u202b" + raw + "\u202c" if raw else ""
        label = getattr(self, "error_sentence_label", None)
        if label is None:
            label = QLabel(self._error_sentence, self.window)
            label.setObjectName("loadFailureNote")
            label.setToolTip(self._error_full_sentence or self._error_sentence)
            # جملة الخطأ عربي جواها لاتيني (`.heic` · `HEIC` · `JPG`) وكود بين
            # قوسين في أولها. من غير اتجاه ولا عزل، الويدجت بيورث LTR فالنص
            # بيتفرّق: البداية في ناحية والآخرة في ناحية تانية. الاتجاه RTL
            # والعزل حوالين السطر بيخلّي القراءة من اليمين زي باقي الواجهة.
            label.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
            label.setTextFormat(Qt.TextFormat.PlainText)
            bar.addPermanentWidget(label)
            self.error_sentence_label = label
        else:
            label.setText(self._error_sentence)
            label.setToolTip(self._error_full_sentence or self._error_sentence)
        existing = getattr(self, "copy_error_button", None)
        if existing is not None:
            existing.setToolTip(t("shell.problem.copy_tip"))
            return
        button = QPushButton(t("shell.problem.copy_details"), self.window)
        button.setObjectName("copyErrorDetails")
        button.setToolTip(t("shell.problem.copy_tip"))
        button.clicked.connect(self.copy_error_details)
        bar.addPermanentWidget(button)
        self.copy_error_button = button

    def copy_error_details(self) -> bool:
        """انسخ نص الخطأ الكامل (النوع + الرسالة + السياق) على الحافظة."""
        message = str(getattr(self, "_error_details", "") or "")
        if not message:
            return False
        clipboard = QApplication.clipboard()
        if clipboard is None:  # pragma: no cover - بيئة بلا حافظة
            return False
        clipboard.setText(message)
        self.notify(t("shell.problem.copied"), "info")
        return True

    def clear_error_details(self) -> None:
        """تحميل ناجح معناه مفيش تفاصيل خطأ تتنسخ."""
        button = getattr(self, "copy_error_button", None)
        if button is not None:
            button.hide()
            button.setParent(None)
            button.deleteLater()
            self.copy_error_button = None
        label = getattr(self, "error_sentence_label", None)
        if label is not None:
            label.hide()
            label.setParent(None)
            label.deleteLater()
            self.error_sentence_label = None
        self._error_details = ""
        self._error_sentence = ""

    def _on_segment(self, role: str) -> None:
        """A breadcrumb asks the window to show that level."""
        tabs = getattr(self.window, "tabs", None)
        if tabs is not None and role == "project" and self.home_index >= 0:
            tabs.setCurrentIndex(self.home_index)
        self.refresh_breadcrumbs()

    def _on_hit(self, kind: str, label: str) -> None:
        """A search hit fills the catalog filter with what was found."""
        field = getattr(self.window, "catalog_filter", None)
        if field is not None:
            field.setText(label)
        self.notify(f"{kind}: {label}", "info")
