"""The main screen: catalog, grid, source viewer and review queue."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Final

import polars as pl
from PySide6.QtCore import QEvent, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMenu,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from omni.analysis.derived import Derived, with_derived
from omni.branding.catalog import t
from omni.branding.counts import count_of
from omni.commercial.state import state_root
from omni.imports import (
    WORKBOOK_KINDS,
    ImportRequest,
    detect_kind,
    execute,
    preview,
    workbook_sheet_and_tables,
    workbook_tables,
)
from omni.lineage.graph import LineageGraph
from omni.storage import columnar
from omni.storage.budget import manager_for, pressure_note
from omni.trust import Confidence
from omni.ui import b_theme
from omni.ui.components.cards import Card
from omni.ui.components.labels import rows_word
from omni.ui.components.labels import text as label_text
from omni.ui.designer import DesignerPanel
from omni.ui.grid import DuckTableModel, VirtualGrid
from omni.ui.inspector import highlight_pixmap
from omni.ui.jobs import TaskRunner
from omni.ui.licenses_ui import LicencesDialog
from omni.ui.pipeline import PipelinePanel
from omni.ui.review import find_review_items
from omni.ui.shell import Shell
from omni.ui.shell.document_tables import DocumentTables, tables_of
from omni.ui.shell.engines_panel import EnginesPanel
from omni.ui.shell.file_context import FileContextBar
from omni.ui.shell.post_import import PostImportPanel
from omni.ui.shell.trust import ConfidenceBadge
from omni.ui.theme import dark_theme, light_theme

__all__ = ["MainWindow"]

REVIEW_ROWS = (
    ("قيمة مبلغ بثقة 0.62 — تحتاج مراجعة", "عالية"),
    ("تاريخ بلا مصدر مقابل — سطر 12", "عالية"),
    ("اسم مورّد مطابق جزئيًا", "متوسطة"),
    ("عملة غير معلنة في العمود", "متوسطة"),
    ("وحدة قياس مفقودة", "منخفضة"),
)


def _read_sheet(target: Path, table: str, sheet: str) -> Any | None:
    """جداول ورقة واحدة من المصنف، أو None لو مش مقروءة — من غير بلع الغلط."""
    try:
        return workbook_tables(ImportRequest(target, table, sheet=sheet))
    except Exception:
        return None


def _hidden_row_counts(
    cache: dict[Any, Any], target: Path, hidden: list[str], *, workbook: bool
) -> dict[str, int]:
    """كم صف في كل ورقة مخفية، من الكاش اللي اتقرا بالفعل.

    المخفي برّه التحليل الافتراضي، والمستخدم مش شايفه. العدد ده هو الفرق بين
    «فيه شيتات مخفية» و«فيه ٤٠٦ صف مش داخلين الحسبة».
    """
    counts: dict[str, int] = {}
    if not workbook:
        return counts
    for name in hidden:
        blocks = cache.get((str(target), name))
        if not blocks:
            continue
        if not isinstance(blocks, list):
            blocks = [blocks]
        total = sum(int(getattr(block, "num_rows", 0) or 0) for block in blocks)
        if total:
            counts[name] = total
    return counts


#: أكبر مصنف بيتحمّل كله عند الفتح؛ الأكبر منه بيتحمّل وقت الطلب.
PRELOAD_MAX_BYTES: Final[int] = 8 * 1024 * 1024

#: أكتر عدد ورقات بيتحمّل مقدمًا. فوقه، الورقة بتتقرا لما المستخدم يختارها:
#: ٢٦ ورقة عند الفتح = ٢٥٫٩٥ ثانية، وورقة واحدة = ١٫٠٦ ثانية.
PRELOAD_MAX_SHEETS: Final[int] = 8


def _other_sheets(target: Path) -> list[str]:
    """أسماء الورقات في المصنف، من ميتاداتا الملف نفسه (بدون خلايا)."""
    try:
        from omni.ingest.reports import sheet_visibility  # noqa: PLC0415

        return [str(name) for name in sheet_visibility(target)]
    except Exception:  # مصنف مش مقروء للميتاداتا: مفيش ورقات زيادة نحمّلها
        return []


class _CurrentPageTabs(QTabWidget):
    """تبويبات بتتقاس بالتاب المعروض، مش بأطول تاب فيها.

    `QTabWidget` بيحسب مقاسه من أكبر صفحة بين كل التابات، فكل تاب كان بيتقاس
    على أطولها: تاب محتواه أقصر من المساحة كان برضه بيطلّع تمرير على مستوى
    الصفحة. القياس هنا بيمشي على الصفحة الحالية وحدها.
    """

    def _bar_height(self) -> int:
        """ارتفاع شريط التابات نفسه، من غير أي صفحة."""
        bar = self.tabBar()
        return bar.sizeHint().height() if bar is not None else 0

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt API
        """مقاس الصفحة الحالية + الشريط."""
        page = self.currentWidget()
        base = super().sizeHint()
        if page is None:
            return base
        return QSize(base.width(), self._bar_height() + page.sizeHint().height())

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt API
        """أدنى مقاس للصفحة الحالية + الشريط."""
        page = self.currentWidget()
        base = super().minimumSizeHint()
        if page is None:
            return base
        return QSize(base.width(), self._bar_height() + page.minimumSizeHint().height())


class MainWindow(QMainWindow):
    """One dataset, its catalog, its cells and the values awaiting review."""

    def __init__(  # noqa: PLR0915 - بناء نافذة واحدة: كل سطر بيوصّل جزء من الشاشة
        self,
        model: DuckTableModel,
        *,
        dataset_label: str,
        theme_name: str = "light",
        graph: LineageGraph | None = None,
        frame: Any = None,
        with_shell: bool = False,
        templates: list[dict[str, Any]] | None = None,
        previewer: Any = None,
        samples: list[dict[str, Any]] | None = None,
    ) -> None:
        """Build the screen around one dataset model, and its pipeline if given."""
        super().__init__()
        # A closed window must take its ~690 widgets with it. Without this the
        # C++ object outlives the close: every later theme switch walks
        # `QApplication.allWidgets()`, which still holds every window that was
        # ever opened, so the same switch costs more each time. Measured on a
        # full window: setup 0.40s flat with this attribute, and 0.48 -> 3.40s
        # over six windows without it, with the widget count climbing by 681
        # each time.
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setWindowTitle(f"OmniAnalyzer — {dataset_label}")
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # أقل عرض مقبول للنافذة بقرار محمد: ٩٠٠px. تحته الشاشات بتتزنق أكتر من
        # قدرتها على الترتيب، والقرار مش «نصغّر أكتر» بل «مانسمحش بيه».
        self.setMinimumWidth(900)
        self._theme_name = theme_name
        self._protection_note = ""
        self._memory_note = ""
        self._memory_budget: Any = None
        self._project_menu: QMenu | None = None
        self._model = model
        self._dataset_label = dataset_label
        #: الأعمدة المشتقة اللي اتضافت للملف المفتوح (نوع + وحدة)، وفاضية لو مفيش.
        self.derived_columns: list[Derived] = []
        self._catalog_root: QTreeWidgetItem | None = None
        self.grid = VirtualGrid(model, self)
        # عرض الأعمدة على قد محتواها أول ما الجدول يتفتح: العميل «مؤسسة أسيوط
        # للمقاولات» كان بيتقطع عند عرض افتراضي واحد لكل الأعمدة.
        self.grid.fit_columns()
        # شريط «الملف الحالي» فوق التابات: أي تاب المستخدم واقف فيه بيعرف
        # على أي ملف شغال. بيتحدّث من نتيجة الاستيراد نفسها.
        self.file_context = FileContextBar(theme_name, self)
        self.tabs = _CurrentPageTabs(self)
        self.tabs.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        # جدول البيانات جوه قشرة كارت التصميم: رأس 28px بالعنوان وأدواته،
        # وحد وظل وحواف 10px حوالين الشبكة (كان الجدول ملزوق في التاب).
        # عنوان الكارت فاضي عن قصد: اسم الملف مكتوب تحت الأدوات في لوحة
        # «بعد الاستيراد». سطرين بنفس الاسم على نفس الشاشة تناقض.
        self.data_card = Card("", theme_name, header=True, stretch=False)
        # لوحة «بعد الاستيراد»: فوق الجدول، مخفية لحد أول استيراد.
        self.post_import = PostImportPanel(theme_name, self.data_card)
        self.data_card.add(self.post_import)
        self.data_card.add(self.grid)
        # فاصل بين صف الإجمالي (جوه الشبكة) وسطر المدى تحته: الاتنين كانا
        # بيلزقوا في شريط واحد، والقارئ بيقرا 12,066 كأنه جزء من «عرض 1 إلى 12».
        self.data_card.body.addSpacing(8)
        # سطر المدى تحت الشبكة: «عرض 1 إلى 18 من 148». صف الإجمالي جوه الشبكة،
        # والمدى هنا، فمفيش رقمين لنفس الحاجة في مكانين.
        self.range_label = QLabel(self.data_card)
        self.range_label.setObjectName("cardRange")
        self.range_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.data_card.add(self.range_label)
        self.tabs.addTab(self.data_card, "البيانات")
        self.pipeline: PipelinePanel | None = None
        if graph is not None:
            theme = dark_theme() if theme_name == "dark" else light_theme()
            self.pipeline = PipelinePanel(graph, theme, self)
            self.tabs.addTab(self.pipeline, "المسار")
        self.designer: DesignerPanel | None = None
        self.designer_scroll: QScrollArea | None = None
        if frame is not None:
            self.designer = DesignerPanel(frame, self)
            self.designer_scroll = QScrollArea(self)
            self.designer_scroll.setWidgetResizable(True)
            self.designer_scroll.setWidget(self.designer)
            self.tabs.addTab(self.designer_scroll, "التصميم")
        # تبويب إضافي: محركات كانت مبنية وبلا طريق من الشاشة (business ·
        # engineering · datasci · security …). مش بيلمس أي تبويب موجود.
        self.engines = EnginesPanel(self._model, theme_name, self)
        self.tabs.addTab(self.engines, "المحرّكات")
        # تاب «جداول المستند»: بيظهر بس لما المستند فيه جداول، وبيعرض كل جدول
        # بأعمدته الحقيقية بدل سطر نص فيه `|`. العرض القديم بيفضل زي ما هو.
        self.document_tables = DocumentTables(self)
        self._document_tables_tab = self.tabs.addTab(self.document_tables, "جداول المستند")
        self.tabs.setTabVisible(self._document_tables_tab, False)
        # التخطيط جوّه التبويبات بيفرض حدًا أدنى ~1396×820 على النافذة، وQt
        # بيطبّقه عند `show()`، فالنافذة كانت بتفتح أكبر من شاشة 1366×768.
        # تصغير الحد الأدنى للعناصر نزّل النافذة لكنه ضغط اللوحة اللي تحت لحد ما
        # آخر صف اتقص (اختبار الوصول لكل صف). الحل: المحتوى بيفضل بمقاسه الطبيعي
        # جوّه منطقة تمرير، فالنافذة تنزل والنافذة اللي جوّه تتزحلق.
        self.tabs.setMinimumSize(0, 0)
        # أفقيًا بس: التبويبات ليها حد أدنى 876 والتخطيط بياخد بيه، فكان المحتوى
        # أعرض من المتاح بـ35 بكسل وبيطلع سكرول بار أفقي. الحد الرأسي بيفضل زي
        # ما هو — تصفيره هو اللي كان بيضغط لوحة التفاصيل ويقص آخر صف.
        self.tabs.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        # الشريط فوق التابات جوه حاوية واحدة: التابات لوحدها هي الـcentralWidget
        # في كل الكود اللي بيلفّها، فالحاوية بتتلفّ حواليهم مرة واحدة هنا.
        central = QWidget(self)
        central_layout = QVBoxLayout(central)
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.setSpacing(0)
        central_layout.addWidget(self.file_context, 0)
        central_layout.addWidget(self.tabs, 1)
        self._central = central
        self.setCentralWidget(central)
        self._build_catalog(dataset_label)
        self._build_source_viewer()
        self._build_review_queue()
        self._build_actions()
        self._wire()
        self.shell: Shell | None = None
        if with_shell:
            self.shell = Shell(
                self,
                dataset_label,
                theme_name=theme_name,
                templates=templates,
                previewer=previewer,
                samples=samples,
            ).install()
            self.tabs.currentChanged.connect(lambda _index: self.shell.refresh_breadcrumbs())
            self.build_project_menu()
            self.build_help_menu()
        self.statusBar().showMessage(self.status_text())
        self._show_protection_note()
        self.refresh_memory_note()
        timer = QTimer(self)
        timer.setInterval(5000)
        timer.timeout.connect(self.refresh_memory_note)
        timer.start()
        self._memory_timer = timer
        self._scroll_the_content()

    def _show_protection_note(self) -> None:
        """سطر واحد في الشريط بيقول مكان المفتاح، ويختفي لما مفيش حاجة تتقال.

        نفس نص المكتبة (`protection_note_ar`) بالحرف: الواجهة والمكتبة مايختلفوش
        في جملة واحدة عن التشفير. الشريط بيبان في كل الشاشات، فالجملة بتوصل
        لصاحب المشروع من غير ما تتحوّل لضوضاء دايمة على مشروع محمي.
        """
        if not self._protection_note:
            return
        self.protection_label = QLabel(self._protection_note, self)
        self.protection_label.setObjectName("protectionNote")
        self.protection_label.setToolTip(self._protection_note)
        self.statusBar().addPermanentWidget(self.protection_label)
        self._show_passphrase_button()

    def _show_passphrase_button(self) -> None:
        """DF-277: تحذير بلا مخرج مرفوض — جنب السطر زرار بيحمي المفتاح بعبارة.

        الزرار بيظهر بس لما يكون فيه مفتاح فعلاً ومش ملفوف بعبارة (`passphrase_offer_for`)،
        وبعد الحماية بيختفي والسطر بيتغيّر — يعني الحالة الجديدة بتتقري من المشروع.
        """
        from omni.ui.shell.protection import passphrase_offer_for  # noqa: PLC0415

        if getattr(self, "protect_button", None) is not None:
            return
        if passphrase_offer_for(getattr(self, "_protection_source", None)) is None:
            return
        button = QPushButton(t("ui.protection.protect_button"), self)
        button.setObjectName("protectWithPassphrase")
        button.setToolTip(t("ui.protection.protect_tooltip"))
        button.clicked.connect(self.protect_project_with_passphrase)
        self.statusBar().addPermanentWidget(button)
        self.protect_button = button

    def protect_project_with_passphrase(self) -> None:
        """اسأل عن العبارة، احمي مفتاح المشروع، وحدّث السطر — والرفض بيتقال بالعربي."""
        from PySide6.QtWidgets import QInputDialog  # noqa: PLC0415

        from omni.format.reasons import arabic_reason  # noqa: PLC0415
        from omni.storage.project import Project  # noqa: PLC0415
        from omni.ui.shell.protection import passphrase_offer_for, protection_headline_for

        source = getattr(self, "_protection_source", None)
        root = passphrase_offer_for(source)
        if root is None:
            return
        text, accepted = QInputDialog.getText(
            self,
            t("ui.protection.passphrase_title"),
            t("ui.protection.passphrase_prompt"),
            QLineEdit.EchoMode.Password,
        )
        if not accepted or not str(text):
            return
        try:
            project = Project.open(root)
            project.protect_key_with_passphrase(str(text))
            project.close()
        except Exception as error:  # noqa: BLE001 - كل رفض بيتقال بالعربي على الشريط
            self.statusBar().showMessage(arabic_reason(error, fallback_ar=str(error)), 8000)
            return
        self.set_protection_note(protection_headline_for(source))
        button = getattr(self, "protect_button", None)
        if button is not None:
            # الحذف المؤجّل لوحده بيسيب الزرار على الشاشة لحد ما الحلقة تلف —
            # نفس درس DF-16: اخفيه وفكّه من الأب قبل الحذف، فالحالة الجديدة تبان فورًا.
            button.hide()
            button.setParent(None)
            button.deleteLater()
            self.protect_button = None
        self.statusBar().showMessage(t("ui.protection.protected_message"), 8000)

    def _show_memory_note(self) -> None:
        """سطر ضغط الذاكرة في الشريط. بيقول الكلفة، ومش بيمنع حاجة (DF-104).

        محمد قال بالحرف: تحذير واضح مع اختيار «افتح على مسؤوليتي» — مش رفض.
        فالسطر بيظهر لما الذاكرة تضيق، وكل زرار في البرنامج بيفضل شغال.
        """
        if not self._memory_note:
            return
        self.memory_label = QLabel(self._memory_note, self)
        self.memory_label.setObjectName("memoryNote")
        self.memory_label.setToolTip(self._memory_note)
        self.statusBar().addPermanentWidget(self.memory_label)

    def set_memory_note(self, note: str) -> None:
        """حدّث سطر ضغط الذاكرة (نص فاضي = الذاكرة تمام، والسطر بيختفي)."""
        self._memory_note = note
        label = getattr(self, "memory_label", None)
        if not note:
            if label is not None:
                label.deleteLater()
                self.memory_label = None
            return
        if label is None:
            self._show_memory_note()
            return
        label.setText(note)

    def refresh_memory_note(self) -> None:
        """اقرا ضغط الذاكرة الحالي وحدّث السطر — بيتنادى من مؤقّت، مش عند الفتح بس."""
        manager = getattr(self, "_memory_budget", None)
        if manager is None:
            manager = self._memory_budget = manager_for()
        self.set_memory_note(pressure_note(manager.level()))

    def set_protection_note(self, note: str) -> None:
        """حدّث سطر الحماية بعد فتح مشروع (أو إغلاقه، بنص فاضي)."""
        self._protection_note = note
        label = getattr(self, "protection_label", None)
        if not note:
            if label is not None:
                label.deleteLater()
                self.protection_label = None
            return
        if label is None:
            self._show_protection_note()
            return
        label.setText(note)
        label.setToolTip(note)

    def _scroll_the_content(self) -> None:
        """لفّ محتوى النافذة في منطقة تمرير، فالنافذة تقدر تنزل تحت حد التخطيط.

        التخطيط محتاج ~1396×820، والشاشات 1366×768 و1280×720. بدون المنطقة دي،
        إما النافذة بتطلع أوسع من الشاشة أو التخطيط بيضغط اللوحة اللي تحت لحد ما
        آخر صف يتقص. المنطقة بتخلّي المحتوى بمقاسه الطبيعي والنافذة بحجم الشاشة.
        """
        content = self.centralWidget()
        if content is None or isinstance(content, QScrollArea):
            return
        scroll = QScrollArea(self)
        scroll.setObjectName("contentScroll")
        # الارتفاع بيتحسب هنا بنفسنا بدل ما Qt يكبّر المحتوى لأكبر تاب مرة واحدة
        # وما يصغّرهوش تاني: `setWidgetResizable(True)` كان بيسيب المحتوى على
        # ٧١١px بعد ما تاب طويل يتعرض، فكل تاب بعده كان بيطلّع تمرير صفحة.
        scroll.setWidgetResizable(False)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(content)
        self.setCentralWidget(scroll)
        self.content_scroll = scroll
        # كل تبديل تاب أو تغيير مقاس بيعيد القياس على المساحة المتاحة.
        self.tabs.currentChanged.connect(self._fit_content_to_viewport)
        self._fit_content_to_viewport()

    def _needed_content_size(self) -> tuple[int, int]:
        """أدنى مقاس للمحتوى (عرض، ارتفاع) من التاب الحالي، مش من رقم مخزّن.

        نفس الحساب بيرجّع الاتنين: الطول من مجموع عناصر التخطيط، والعرض من
        أعرض عنصر فيهم. العرض بيهم لأن ضغط المحتوى تحت أعرض عنصر مش بيطلّع
        تمرير، بيقصّ المحتوى بصمت — وده اللي كان بيقطع آخر صف في اللوحات.
        """
        page = self.tabs.currentWidget()
        page_hint = page.minimumSizeHint() if page is not None else QSize(0, 0)
        bar = self.tabs.tabBar()
        bar_h = bar.sizeHint().height() if bar is not None else 0
        tabs_w = max(page_hint.width(), self.tabs.minimumSizeHint().width())
        content = self.centralWidget()
        widget = content.widget() if isinstance(content, QScrollArea) else None
        layout = widget.layout() if widget is not None else None
        if layout is None:
            ribbon = getattr(self.shell, "ribbon", None) if getattr(self, "shell", None) else None
            ribbon_h = ribbon.minimumSizeHint().height() if ribbon is not None else 0
            return tabs_w, ribbon_h + bar_h + page_hint.height()
        # كل حاجة فوق التابات جزء من الارتفاع المطلوب، مش الشريط بس: شريط
        # المؤشرات (KpiStrip) كان ساقط من الحساب، فالمحتوى كان بيتحسب أقصر من
        # أدنى ارتفاع تخطيطه بـ٢٩px على 1366×768، وQt كان بيعوّض الفرق بالضغط
        # على التابات — يعني الصفحة كانت بتتقص تحت أدنى ارتفاعها والصفوف الأخيرة
        # في اللوحات بتتقطع. الحساب هنا بيمشي على عناصر التخطيط نفسها، فأي شريط
        # جديد يدخل من غير ما حد يفتكر يعدّل الدالة.
        ribbon = getattr(self.shell, "ribbon", None) if getattr(self, "shell", None) else None
        total = 0
        widest = 0
        for index in range(layout.count()):
            item = layout.itemAt(index)
            if item is None:
                continue
            child = item.widget()
            if child is self.tabs:
                total += bar_h + page_hint.height()
                widest = max(widest, tabs_w)
            elif child is not None:
                hint = child.minimumSizeHint()
                total += hint.height()
                # الشريط مستثنى من العرض: هو اللي بيتكيّف مع المساحة (بينزّل
                # أوامر «المزيد»)، واللي بيطلّع التمرير الأفقي هو صفحة أعرض من
                # المساحة — مش الشريط. اختبار التكيّف نفسه في
                # test_the_guard_notices_when_the_ribbon_stops_adapting.
                if child is not ribbon:
                    widest = max(widest, hint.width())
            else:
                hint = item.sizeHint()
                total += hint.height()
                widest = max(widest, hint.width())
        margins = layout.contentsMargins()
        total += margins.top() + margins.bottom() + layout.spacing() * max(0, layout.count() - 1)
        widest += margins.left() + margins.right()
        return widest, total

    def _needed_content_height(self) -> int:
        """أدنى ارتفاع للمحتوى محسوبًا من التاب الحالي، مش من رقم مخزّن.

        `content.minimumSizeHint()` بيرجّع قيمة قديمة بعد تبديل التاب، فالمحتوى
        كان بيفضل على ارتفاع أطول صفحة. الحساب هنا من الشريط + شريط التابات +
        الصفحة الحالية مباشرة.
        """
        page = self.tabs.currentWidget()
        page_h = page.minimumSizeHint().height() if page is not None else 0
        bar = self.tabs.tabBar()
        bar_h = bar.sizeHint().height() if bar is not None else 0
        content = self.centralWidget()
        widget = content.widget() if isinstance(content, QScrollArea) else None
        layout = widget.layout() if widget is not None else None
        if layout is None:
            ribbon = getattr(self.shell, "ribbon", None) if getattr(self, "shell", None) else None
            ribbon_h = ribbon.minimumSizeHint().height() if ribbon is not None else 0
            return ribbon_h + bar_h + page_h
        # كل حاجة فوق التابات جزء من الارتفاع المطلوب، مش الشريط بس: شريط
        # المؤشرات (KpiStrip) كان ساقط من الحساب، فالمحتوى كان بيتحسب أقصر من
        # أدنى ارتفاع تخطيطه بـ٢٩px على 1366×768، وQt كان بيعوّض الفرق بالضغط
        # على التابات — يعني الصفحة كانت بتتقص تحت أدنى ارتفاعها والصفوف الأخيرة
        # في اللوحات بتتقطع. الحساب هنا بيمشي على عناصر التخطيط نفسها، فأي شريط
        # جديد يدخل من غير ما حد يفتكر يعدّل الدالة.
        total = 0
        for index in range(layout.count()):
            item = layout.itemAt(index)
            if item is None:
                continue
            child = item.widget()
            if child is self.tabs:
                total += bar_h + page_h
            elif child is not None:
                total += child.minimumSizeHint().height()
            else:
                total += item.sizeHint().height()
        margins = layout.contentsMargins()
        return (
            total + margins.top() + margins.bottom() + layout.spacing() * max(0, layout.count() - 1)
        )

    def _fit_content_to_viewport(self, _index: int = -1) -> int:
        """خلّي المحتوى على مقاس المساحة المتاحة، أو على أدنى ارتفاعه.

        التمرير على مستوى الصفحة ما يظهرش إلا لو المحتوى مش قادر ينزل (شاشة
        أصغر من أدنى ارتفاعه)، وده الضابط السالب في التست.

        المقاس المحسوب بيتحفظ في ``_last_fit_size``: لو نفس المقاس اتطلب تاني
        بنفس القيم، الدالة بتخرج فورًا. المقارنة بالارتفاع الحالي وحدها ما كانتش
        كافية — حالتين ممكن تتبادلا (أ ← ب ← أ) فتلفّ إعادة التخطيط بلا نهاية،
        وده اللي وقّف السويت على ويندوز.
        """
        scroll = getattr(self, "content_scroll", None)
        if scroll is None:
            return 0
        content = scroll.widget()
        if content is None:
            return 0
        viewport = scroll.viewport().size()
        available = viewport.width()
        if self._needed_content_height() > viewport.height():
            # شريط التمرير الرأسي بياخد من العرض، فبنخصمه قبل ما نحسب: من غيره
            # كان الشريط الأفقي بيظهر على 12pt و16pt من غير ما المحتوى يحتاجه.
            available -= scroll.verticalScrollBar().sizeHint().width()
        _needed_width, needed_height = self._needed_content_size()
        wanted = max(viewport.height(), needed_height)
        # العرض = المساحة المتاحة بعد خصم شريط التمرير الرأسي. محاولة تخلّيه
        # ياخد أدنى عرض الصفحة لما الصفحة تحتاجه كانت بتقفل حلقة: عرض المحتوى
        # بيحدد عرض الصفحة، والصفحة بتحدد أدنى عرض المحتوى — وQt كان بياخد
        # `RecursionError` في `QWidget::resizeEvent` وهو بيمشي على الشاشات.
        width = available
        wanted_size = (width, wanted)
        # تاريخ قصير للمقاسات اللي اتجرّبت، مش آخر مقاس بس: العرض بقى بيعتمد
        # على أدنى عرض الصفحة، والصفحة بتتقاس من عرض المحتوى — فحالتين ممكن
        # تتبادلا (أ ← ب ← أ) وتلفّ إعادة التخطيط بلا نهاية. ده اللي كان بيرمي
        # `RecursionError` في `QWidget::resizeEvent` أثناء مسح الشاشات.
        history = getattr(self, "_fit_history", None)
        if history is None:
            history = self._fit_history = []
        if wanted_size in history:
            return wanted
        history.append(wanted_size)
        del history[:-8]
        self._last_fit_size = wanted_size
        if content.height() != wanted or content.width() != width:
            content.resize(width, wanted)
        return wanted

    def build_project_menu(self) -> QMenu | None:
        """One «الملف» menu: save the project, open a project.

        The window had no menu bar at all. This adds one menu and nothing else,
        because the reader's work is the project file, and losing it took a whole
        evening's review with it.
        """
        if self.shell is None:
            return None
        menu = self.menuBar().addMenu(t("shell.project.menu"))
        save = QAction(t("shell.project.save"), self)
        save.setShortcut(QKeySequence.StandardKey.Save)
        save.triggered.connect(lambda _checked=False: self.shell.save_project())
        open_action = QAction(t("shell.project.open"), self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self._open_project_dialog)
        menu.addAction(save)
        menu.addAction(open_action)
        self._project_menu = menu
        return menu

    def build_help_menu(self) -> QMenu | None:
        """«مساعدة» ← «التراخيص»: نص تراخيص الحزم اللي بيشحنها البرنامج.

        DF-101: الـLGPL بتطلب إن الإشعار ونص الترخيص يوصلوا للمستخدم، وإنه يقدر
        يستبدل Qt. الملف بيتحزّم جنب ملف التشغيل، والشاشة دي بتقراه.
        """
        menu = self.menuBar().addMenu(t("shell.help.menu"))
        action = QAction(t("shell.help.licences"), self)
        action.setObjectName("licencesAction")
        action.triggered.connect(self._show_licences)
        menu.addAction(action)
        self._help_menu = menu
        self.licences_action = action
        return menu

    def _show_licences(self) -> None:
        LicencesDialog(self).exec()

    def _open_project_dialog(self) -> None:
        """Ask for a project file, then let the shell open it."""
        if self.shell is None:
            return
        chosen = self.shell._ask_project_path(save=False)
        if chosen is not None:
            self.shell.open_project(chosen)

    def load_path(
        self,
        path: str | Path,
        table: str = "src",
        sheet: str | None = None,
        block: int = 1,
    ) -> dict[str, Any]:
        """Load a file into this window's live connection and show it.

        The window is built around one dataset, so this is the only supported way
        to put another one in front of the user without rebuilding it. Nothing is
        swallowed: a file that cannot be read raises, and the caller tells the
        user why.
        """
        return self.apply_load(self.prepare_load(path, table=table, sheet=sheet, block=block))

    def prepare_load(  # noqa: PLR0912 - قراءة ملف: فرع لكل صيغة
        self,
        path: str | Path,
        table: str = "src",
        sheet: str | None = None,
        block: int = 1,
        password: str | None = None,
    ) -> dict[str, Any]:
        """Read the file: everything a load needs and nothing a widget owns.

        A workbook is read here in full, because that read is what takes the
        time on a large file and it needs no connection and no window. The
        caller may run it on a worker thread; ``apply_load`` then puts what it
        read on screen, on the interface thread.
        """
        target = Path(path)
        if not target.is_file():
            raise FileNotFoundError(str(target))
        kind = detect_kind(target)
        frame = None
        # كاش الورقات بيتعمر جوه فرع المصنفات بس، وملف CSV/Parquet مالوش ورقات:
        # بدون التهيئة دي كان `cache` بيتقرا وهو مش موجود (UnboundLocalError).
        cache: dict[Any, Any] = {}
        # الورقة اللي اتفتحت فعلًا، لو مختلفة عن المطلوبة (ورقة غلاف).
        opened_sheet: str | None = None
        if kind in WORKBOOK_KINDS:
            # قرار المستخدم: كل ورقة بتتحمّل مرة واحدة عند فتح المصنف، والتبديل
            # بعد كده بيقرا من الكاش. مفتاح الكاش (الملف، الورقة).
            cache = getattr(self, "_sheet_frames", None)
            if cache is None:
                cache = {}
                self._sheet_frames = cache
            key = (str(target), str(sheet or ""))
            # الكاش بيحفظ **جداول** الورقة كلها مش جدول واحد: الورقة اللي فيها
            # شهر لكل بلوك ليها ١٢ جدول، والقايمة بتفتح أي واحد فيهم من غير
            # قراءة تانية.
            blocks = cache.get(key)
            if blocks is None:
                # الورقة المطلوبة ممكن تكون غلاف (عنوان بس): القارئ بيرجّع الورقة
                # اللي فيها جدول فعلًا، والشاشة بتقول للمستخدم إنها بدّلت.
                resolved, blocks = workbook_sheet_and_tables(
                    ImportRequest(target, table, sheet=sheet)
                )
                if str(resolved) != str(sheet or ""):
                    opened_sheet = str(resolved)
                cache[key] = blocks
                cache[(str(target), str(resolved))] = blocks
            if not isinstance(blocks, list):
                blocks = [blocks]
            index = min(max(1, int(block or 1)), len(blocks))
            frame = blocks[index - 1]
            if opened_sheet is None:
                opened_sheet = str(sheet or "")
            # الصغيرة بتتحمّل هنا على طول؛ الكبيرة في الخيط العامل بعد ما
            # الشاشة تظهر. قياس: ٣ ورقات × ٢٠٠ ألف صف متزامنة كانت بتوقف
            # النافذة دقايق.
            # مصنف كبير (أكتر من PRELOAD_MAX_SHEETS ورقة) بيتقرا بالورقة عند
            # الطلب: قراءة ٢٦ ورقة عند الفتح كانت ٢٥٫٩٥ ثانية على ملف ٦٦٧ كيلو،
            # وقراءة ورقة واحدة ١٫٠٦ ثانية. الفتح بيستنى الورقة اللي المستخدم
            # طلبها بس، والباقي وقت ما يختارها.
            other_names = _other_sheets(target)
            eager = (
                target.stat().st_size <= PRELOAD_MAX_BYTES
                and len(other_names) <= PRELOAD_MAX_SHEETS
            )
            for other in other_names if eager else []:
                other_key = (str(target), other)
                if other_key not in cache:
                    read = _read_sheet(target, table, other)
                    # الورقة اللي مش مقروءة بتفضل برّه الكاش: لما المستخدم
                    # يختارها التحميل بيقراها ويطلّع الرسالة بنفسه.
                    if read is not None:
                        cache[other_key] = read
            # `workbook_table` بترجّع جدول Arrow، و`with_derived` بتشتغل على
            # polars (`frame.height`). من غير التحويل ده، فتح ملف تاني أو شيت
            # تاني كان بيرمي `AttributeError: 'pyarrow.lib.Table' object has
            # no attribute 'height'` — يعني تحميل تاني كان بيفشل من أصله.
            if frame is not None and not isinstance(frame, pl.DataFrame):
                frame = pl.from_arrow(frame)
        else:
            # A text file is read by DuckDB itself when it is registered, so the
            # only check that belongs here is the one that explains a broken file.
            preview(ImportRequest(target, table, sheet=sheet, password=password), limit=1)
        # أسماء الشيتات من ميتاداتا المصنف نفسها (بدون قراءة الخلايا)، عشان
        # قايمة التنقل تتعمر من غير ما نقرا الملف مرتين.
        names: list[str] = []
        hidden: list[str] = []
        if kind in WORKBOOK_KINDS:
            try:
                from omni.ingest.reports import sheet_visibility  # noqa: PLC0415

                visible = sheet_visibility(target)
                names = list(visible)
                hidden = [name for name, shown in visible.items() if not shown]
            except Exception:  # مصنف مش مقروء للميتاداتا: قايمة فاضية، مش انهيار
                names, hidden = [], []
        # صفوف الشيتات المخفية من الكاش اللي اتعمر فوق: المستخدم لازم يعرف إن
        # فيه بيانات مش داخلة الحسبة، والعدد من الورقة نفسها مش من تقدير.
        hidden_rows = _hidden_row_counts(cache, target, hidden, workbook=kind in WORKBOOK_KINDS)
        return {
            "target": target,
            "table": table,
            "hidden_rows": hidden_rows,
            "sheet": opened_sheet or sheet or (names[0] if names else None),
            "requested_sheet": sheet or (names[0] if names else None),
            # «بدّلتلك الورقة» بتقال لما الورقة اللي **كانت هتفتح** غير اللي
            # فتحت فعلًا: يا إما المستخدم طلب ورقة بالاسم واتفتح غيرها، يا إما
            # الافتراضية (أول ورقة) كانت غلاف اتخطّى. المقارنة مع `sheet or ""`
            # كانت بتطلع الرسالة في الفتح العادي (ورقة مطلوبة فاضية)، والمقارنة
            # بـ`sheet` بس كانت بتخفيها لما الغلاف يتخطّى — الاتنين غلط.
            "sheet_substituted": bool(
                opened_sheet and str(opened_sheet) != str(sheet or (names[0] if names else ""))
            ),
            "frame": frame,
            "sheets": names,
            "hidden_sheets": hidden,
            "sheet_blocks": len(blocks) if kind in WORKBOOK_KINDS else 1,
            "sheet_block": index if kind in WORKBOOK_KINDS else 1,
        }

    def _add_derived(self, connection: Any, table: str, rows: int) -> list[Derived]:
        """عمود رقمي مشتق فوق جدول اتحمّل من غير إطار جاهز في الذاكرة.

        الملف اللي بيتقرا في DuckDB مباشرة (CSV/Parquet كبير) مبيعدّيش على
        ``frame``، فبنقراه هنا — تحت حد الصفوف — ونضيف العمود ونعيد تسجيل نفس
        الاسم. الأصل زي ما هو، والمشتق جانب منه.
        """
        if rows <= 0:
            return []
        try:
            # اسم الجدول جاي من المستورد نفسه، مش من نص المستخدم.
            query = f"SELECT * FROM {table}"  # noqa: S608
            frame = pl.from_arrow(connection.execute(query).arrow())
            if not isinstance(frame, pl.DataFrame):
                return []
            enriched, added = with_derived(frame)
            if added:
                connection.register(table, enriched)
        except Exception:  # ملف غريب: الجدول بيفضل زي ما هو، مفيش عمود زيادة
            return []
        return added

    def _show_post_import(self, target: Path, prepared: dict[str, Any], rows: int) -> None:
        """لوحة «بعد الاستيراد» بأرقام الاستيراد نفسه.

        عدّاد المشاكل من نتيجة الاستيراد مش من تقدير: اللي بيتقال هو اللي
        اتحسب. ولو الاستيراد ما رجّعش مشاكل، اللوحة بتقول «مفيش مشاكل».
        """
        panel = getattr(self, "post_import", None)
        if panel is None:
            return
        report = getattr(self._model, "ingest_report", None) or prepared.get("report") or {}
        issues = report.get("issues") if isinstance(report, dict) else None
        sheets = report.get("sheets") if isinstance(report, dict) else None
        # مسار فتح المصنف مابيرجّعش تقرير استيراد، فالسطر كان بيقول «ورقة واحدة»
        # على مصنف فيه تلاتة. أسماء الشيتات من الملف نفسه هي المصدر الثاني.
        if not sheets:
            sheets = prepared.get("sheets")
        panel.show_import(
            source=target.name,
            sheets=len(sheets) if sheets else 1,
            rows=rows,
            columns=len(self._model.columns),
            issues=len(issues) if issues else 0,
            notes=self._import_notes(prepared),
        )

    def _import_notes(self, prepared: dict[str, Any]) -> str:
        """اللي المستخدم لازم يعرفه وما كانش هيشوفه في الجدول.

        شيتات مخفية بره التحليل الافتراضي، وورقة فيها أكتر من جدول وهو شايف
        واحد منهم بس: الاتنين معناهم حسبة ناقصة لو السطر سكت.
        """
        lines: list[str] = []
        hidden = [str(name) for name in (prepared.get("hidden_sheets") or ())]
        hidden_rows = dict(prepared.get("hidden_rows") or {})
        if hidden:
            with_rows = len(hidden_rows)
            lines.append(
                t(
                    "shell.post_import.hidden_note",
                    count=len(hidden),
                    with_rows=with_rows,
                )
            )
        if prepared.get("sheet_substituted"):
            lines.append(
                t(
                    "shell.post_import.sheet_substituted",
                    wanted=str(prepared.get("requested_sheet") or ""),
                    opened=str(prepared.get("sheet") or ""),
                )
            )
        blocks = int(prepared.get("sheet_blocks") or 1)
        block = int(prepared.get("sheet_block") or 1)
        if blocks > 1:
            lines.append(t("shell.post_import.blocks_note", count=blocks, index=block))
        return " · ".join(line for line in lines if line)

    def apply_load(self, prepared: dict[str, Any]) -> dict[str, Any]:
        """Put what ``prepare_load`` read on screen; runs on the interface thread."""
        target: Path = prepared["target"]
        request = ImportRequest(
            target, self._free_table(prepared["table"]), sheet=prepared["sheet"]
        )
        frame = prepared["frame"]
        connection = self._model.connection
        budget = manager_for()
        folder = state_root() / "storage" / request.table_name
        columnar.configure(
            connection,
            memory_mb=max(256, budget.limit_bytes // (1024 * 1024) // 2),
            spill=state_root() / "spill",
        )
        derived: list[Derived] = []
        if frame is not None:
            # `workbook_table` بترجّع Arrow، و`with_derived` بتشتغل polars،
            # و`num_rows` بتاعة pandas. التحويل هنا مرة واحدة، والصفوف من
            # `height`: المسار ده كان بيرمي AttributeError على أي مصنف
            # بيتفتح من شاشة الاستيراد.
            if not isinstance(frame, pl.DataFrame):
                frame = pl.from_arrow(frame)
            # العمود المشتق بيتحسب على الإطار قبل التسجيل: بعد كده الجدول
            # والرسم والتحليل بيشوفوه عمود عادي، والأصل ما اتّغيّرش.
            frame, derived = with_derived(frame)
            connection.register(request.table_name, frame)
            rows = int(frame.height)
        else:
            rows = execute(request, connection, storage=folder)
            derived = self._add_derived(connection, request.table_name, rows)
        self.derived_columns = derived
        self._model.attach_budget(budget)
        self._model.reload(request.table_name)
        # الأعمدة بقت غير: صف الفلتر لازم يتبني على الجديدة قبل أي فلتر.
        self.grid.rebuild_filter_row()
        # وسطر الإجمالي كمان: كان بيتبني مرة واحدة بأعمدة أول جدول، فملف ١٢
        # عمود كان بيعرض إجمالي ٦ خانات بس — أرقام صح تحت أعمدة مش بتاعتها
        # وأعمدة مالهاش إجمالي خالص. نفس اللي بيحصل في صف الفلتر.
        self.grid.rebuild_total_row()
        self._show_post_import(target, prepared, rows)
        self.show_document_tables(target)
        self.file_context.show_file(
            source=target.name,
            rows=rows,
            columns=len(self._model.columns),
        )
        self._dataset_label = target.name
        self.setWindowTitle(f"OmniAnalyzer — {self._dataset_label}")
        root = self._catalog_root
        if root is not None:
            root.setText(0, self._dataset_label)
            root.takeChildren()
            for column in self._model.columns:
                root.addChild(QTreeWidgetItem([column, "عمود"]))
            root.setExpanded(True)
        if self.shell is not None:
            self.shell.dataset_label = self._dataset_label
            self.shell.home.dataset_label = self._dataset_label
            self.shell.home.project_name.setText(self._dataset_label)
            self.shell.refresh_breadcrumbs()
            self.shell.reload_screens()
        self.statusBar().showMessage(self.status_text())
        # سطر الحماية بيتحسب من الملف اللي اتفتح فعلاً: لو جوه مشروع تخزين بيوصف
        # حالته، ولو ملف عادي بيختفي. مفيش نص جاي من برّه.
        from omni.ui.shell.protection import protection_headline_for  # noqa: PLC0415

        self._protection_source = target
        self.set_protection_note(protection_headline_for(target))
        facts = {
            "dataset": self._dataset_label,
            "rows": rows,
            "columns": len(self._model.columns),
            "derived": [item.to_dict() for item in derived],
            "source": str(target),
            # الشيتات اللي في المصنف، والشيت اللي على الشاشة دلوقتي: الشِل
            # بيبني منها قايمة التنقل بعد الفتح.
            "sheets": [str(name) for name in (prepared.get("sheets") or ())],
            # الورقات المخفية بتفضل معروفة بعد التبديل كمان: من غيرها القايمة
            # بتفقد علامة «(مخفي)» والتصدير بيكتب الاسم من غيرها.
            "hidden_sheets": [str(name) for name in (prepared.get("hidden_sheets") or ())],
            "hidden_rows": dict(prepared.get("hidden_rows") or {}),
            "sheet": prepared.get("sheet"),
            # الورقة دي فيها كام جدول، وبتحسب إيه دلوقتي: القايمة بتعرض بلوكات
            # الورقة الحالية من الرقمين دول، والسطر بيكتبهم للمستخدم.
            # الورقات اللي اتقرت فعلًا: القايمة بتقول «بيتحمّل» على الباقي،
            # ما تسيبش المستخدم يفتكر إن الورقة فاضية وهي لسه ما اتقرتش.
            "cached_sheets": [
                str(name)
                for (cached_target, name) in getattr(self, "_sheet_frames", {})
                if cached_target == str(target)
            ],
            "sheet_blocks": int(prepared.get("sheet_blocks") or 1),
            "sheet_block": int(prepared.get("sheet_block") or 1),
            "table": request.table_name,
        }
        # الحقائق محفوظة عشان القايمة تتحدّث لما التحميل الخلفي يخلص.
        self._load_facts = facts
        if 1 < len(facts["sheets"]) <= PRELOAD_MAX_SHEETS:
            self.preload_sheets_in_background(prepared)
        return facts

    def show_document_tables(self, target: Path) -> int:
        """املأ تاب «جداول المستند»، واظهره بس لما المستند فيه جدول واحد على الأقل.

        التاب مخفي على أي ملف تاني (جدول بيانات، PDF، نص) — تاب بيفتح فراغ
        ممنوع زي أي زرار.
        """
        panel = getattr(self, "document_tables", None)
        tab = getattr(self, "_document_tables_tab", None)
        if panel is None or tab is None:
            return 0
        suffix = target.suffix.lower()
        if suffix not in {".docx", ".pptx"}:
            panel.show_tables([])
            self.tabs.setTabVisible(tab, False)
            return 0
        try:
            from omni.readers.ooxml import read_docx, read_pptx  # noqa: PLC0415

            outline = read_docx(target) if suffix == ".docx" else read_pptx(target)
        except Exception:  # مستند مش مقروء: التاب بيفضل مخفي، والفتح نفسه بيقول
            panel.show_tables([])
            self.tabs.setTabVisible(tab, False)
            return 0
        panel.show_source(target)
        count = panel.show_tables(tables_of(outline))
        self.tabs.setTabVisible(tab, count > 0)
        return count

    def preload_sheets_in_background(self, prepared: dict[str, Any]) -> None:
        """حمّل باقي ورقات المصنف في الخيط العامل، والشاشة شغالة.

        كل ورقة بتوصل بتتحط في نفس كاش التبديل، فتبديلها بعد كده فوري. مفيش
        ورقة بتتحمّل مرتين، والورقة اللي مش مقروءة بتفضل بره الكاش.
        """
        target = prepared.get("target")
        table = str(prepared.get("table") or "src")
        if target is None:
            return
        cache = getattr(self, "_sheet_frames", {})
        current = str(prepared.get("sheet") or "")
        pending = [
            str(name)
            for name in (prepared.get("sheets") or ())
            if name and (str(target), str(name)) not in cache
        ]
        if not pending:
            return
        job = getattr(self, "_preload_job", None)
        if job is None:
            job = TaskRunner(self)
            job.finished.connect(self._on_preload_finished)
            self._preload_job = job
        if job.is_running():
            return
        self._preload_pending = [name for name in pending if name != current]

        def work(report: Any, should_cancel: Any) -> list[str]:
            loaded: list[str] = []
            for index, name in enumerate(pending, start=1):
                if should_cancel():
                    break
                frame = _read_sheet(Path(target), table, name)
                if frame is not None:
                    self._sheet_frames[(str(target), name)] = frame
                    loaded.append(name)
                report(int(100 * index / len(pending)))
            return loaded

        job.start(work)

    def _on_preload_finished(self, _loaded: Any) -> None:
        """الورقات وصلت: القايمة تتحدّث عشان تشيل «بيتحمّل»."""
        self._preload_pending = []
        shell = getattr(self, "shell", None)
        facts = getattr(self, "_load_facts", None)
        if shell is not None and isinstance(facts, dict):
            shell._fill_sheet_switcher(facts)

    def _free_table(self, base: str) -> str:
        """A table name nothing in this connection is using yet.

        Loading a second file must not drop the first one's table: another panel
        may still be reading it, and a load that silently destroys data is worse
        than one that leaves a spare table behind for the session.
        """
        taken = {
            str(row[0])
            for row in self._model.connection.execute(
                "SELECT table_name FROM information_schema.tables"
            ).fetchall()
        }
        if base not in taken:
            return base
        index = 2
        while f"{base}_{index}" in taken:
            index += 1
        return f"{base}_{index}"

    def _refresh_status(self, *_args: Any) -> None:
        """Put the current row count back on the status bar."""
        self.statusBar().showMessage(self.status_text())
        self._refresh_range_label()

    def visible_row_range(self) -> tuple[int, int]:
        """أول وآخر صف ظاهر على الشاشة، بترقيم يبدأ من ١."""
        rows = self._model.rowCount()
        if rows == 0:
            return 0, 0
        view = self.grid
        first = view.rowAt(0)
        last = view.rowAt(view.viewport().height() - 1)
        first = 0 if first < 0 else first
        last = rows - 1 if last < 0 else last
        return first + 1, min(last + 1, rows)

    def _refresh_range_label(self, *_args: Any) -> None:
        """اكتب مدى الصفوف الظاهرة تحت الشبكة."""
        # الشبكة على تبويب تاني مقفول: `rowAt` بترجع -1 لكل صف، والمدى كان
        # هيقول «عرض 1 إلى 148» وهو مش معروض. السطر بيفضى بدل ما يكدب.
        if not self.grid.isVisible():
            self.range_label.setText("")
            return
        first, last = self.visible_row_range()
        total = self._model.rowCount()
        if total == 0:
            self.range_label.setText("")
            return
        self.range_label.setText(
            label_text(
                "components.table.range",
                first=str(first),
                last=str(last),
                rows=rows_word(total),
            )
        )

    def eventFilter(self, watched: Any, event: Any) -> bool:  # noqa: N802 - Qt API
        """Keep the range line honest when the grid changes size."""
        if event.type() == QEvent.Type.Resize and watched is self.grid.viewport():
            self._refresh_range_label()
        return super().eventFilter(watched, event)

    def dataset_counts(self) -> tuple[int, int]:
        """The rows and columns of the open file, counted once for the whole window.

        عمود الترقيم «#» بيرسمه الجدول عشان القارئ يلاقي مكانه، وهو مش عمود في
        الملف. الشريحة فوق وشريط الحالة تحت كانوا بيعدّوا بطريقتين، فطلعوا ٥ و٦
        على نفس الملف. الاتنين بقوا بياخدوا الرقم من هنا.
        """
        model = self._model
        if model is None:
            return 0, 0
        names = getattr(model, "columns", None)
        columns = len(names) if names else int(model.columnCount())
        return int(model.rowCount()), int(columns)

    def status_text(self) -> str:
        """What the status bar says about the dataset."""
        # عدد واحد للصفوف: اللي بعد الفلترة. الكارت في التبويب هو اللي بيقول
        # المدى الظاهر، فالشريط مايكرّرش المدى ويقول الإجمالي بس.
        filtered = " بعد الفلترة" if getattr(self._model, "filters", {}) else ""
        rows, columns = self.dataset_counts()
        # وقت الجلب مللي ثانية كان بيقعد جنب عدد الصفوف، فالقارئ المحاسب بيقرأ رقم
        # مش بتاعه. التشخيص مكانه السجل، والشريط بيقول اللي القارئ بيسأل عنه بس.
        # الصيغة من العدّاد نفسه: «3 صفوف» و«5 أعمدة» و«11 صفًا»، مش «3 صفًا»
        # اللي هي صيغة 11-99 محطوطة على كل عدد (DF-192).
        return (
            count_of(rows, "shell.project.rows", latin=True, group=True)
            + filtered
            + " • "
            + count_of(columns, "shell.project.columns", latin=True)
        )

    def _build_catalog(self, dataset_label: str) -> None:
        """The project and catalog browser."""
        dock = QDockWidget(t("ui.dock.catalog"), self)
        dock.setObjectName("catalogDock")
        self.catalog_filter = QLineEdit(dock)
        self.catalog_filter.setPlaceholderText(t("ui.catalog.filter_placeholder"))
        tree = QTreeWidget(dock)
        tree.setHeaderLabels(["العنصر", "النوع"])
        root = QTreeWidgetItem([dataset_label, "مجموعة بيانات"])
        self._catalog_root = root
        for column in self._model.columns:
            root.addChild(QTreeWidgetItem([column, "عمود"]))
        root.setExpanded(True)
        tree.addTopLevelItem(root)
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        body = QWidget(dock)
        layout = QVBoxLayout(body)
        layout.addWidget(self.catalog_filter)
        layout.addWidget(tree, 1)
        dock.setWidget(body)
        # Narrow enough to cut the column names in half, which reads as a broken
        # table rather than a narrow one: the two columns need room to be read.
        dock.setMinimumWidth(300)
        header = tree.header()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, dock)
        self.catalog_dock = dock
        self.catalog = tree
        # القرار بيتاخد مرة عند البناء كمان: `resizeEvent` بيكون خد قراره قبل
        # ما اللوحة تتولد، فالنافذة اللي بتفتح صغيرة كانت تفتح بالكتالوج مفتوح.
        self._fit_catalog_to_width()
        self.catalog_filter.textChanged.connect(self._filter_catalog)

    #: أقل عرض بتقعد فيه لوحة الكتالوج مفتوحة. تحته المحتوى بياخد ~502px من
    #: 1024 والنتيجة أعمدة وأزرار مقصوصة — قفل اللوحة أرحم من تصميم مكسور.
    #: الحد ١١٠٠px بقرار محمد: على ١٠٠٠ كانت اللوحة ٤٨٥px والكارت بيقعد على ٤٥١ من ٤٤٩.
    CATALOG_MIN_WINDOW = 1100

    def toggle_catalog(self) -> bool:
        """افتح/اقفل لوحة الكتالوج، وارجع هل هي ظاهرة دلوقتي."""
        dock = getattr(self, "catalog_dock", None)
        if dock is None:
            return False
        visible = not dock.isVisible()
        dock.setVisible(visible)
        # اختيار القارئ بيتحترم: لو قفلها بإيده على شاشة واسعة، ما تنفتحش لوحدها.
        self._catalog_wanted = visible
        return visible

    def _fit_catalog_to_width(self) -> bool:
        """الكتالوج بيتقفل لوحده تحت ١١٠٠px، وبيرجع لما النافذة تتوسّع."""
        dock = getattr(self, "catalog_dock", None)
        if dock is None:
            return False
        narrow = self.width() < self.CATALOG_MIN_WINDOW
        if narrow and dock.isVisible():
            dock.setVisible(False)
            return True
        if not narrow and not dock.isVisible() and getattr(self, "_catalog_wanted", True):
            dock.setVisible(True)
            return True
        return False

    def resizeEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
        """كل تغيير مقاس بيعيد قرار الكتالوج."""
        super().resizeEvent(event)
        # متزامن مع شرط المقاس المحفوظ: أي مقاس متكرر يخرج فورًا من القياس،
        # فاللف مش ممكن. التأجيل بـsingleShot جرّبناه وخلّى اللقطة تتاخد قبل
        # ما القياس يحصل، فرجّعناه.
        self._fit_catalog_to_width()
        self._fit_content_to_viewport()

    def showEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
        """أول عرض للنافذة بيعيد القرار: Qt بيرجّع اللوحات لحالتها عند العرض."""
        super().showEvent(event)
        self._fit_catalog_to_width()
        self._fit_content_to_viewport()

    def _filter_catalog(self, text: str) -> None:
        """Hide catalog entries that do not contain the typed text."""
        needle = text.strip()
        for index in range(self.catalog.topLevelItemCount()):
            root = self.catalog.topLevelItem(index)
            visible_children = 0
            for child in range(root.childCount()):
                item = root.child(child)
                match = not needle or needle in item.text(0)
                item.setHidden(not match)
                visible_children += int(match)
            root.setHidden(bool(needle) and visible_children == 0 and needle not in root.text(0))

    def _build_source_viewer(self) -> None:
        """The panel that names the exact cell behind a value."""
        dock = QDockWidget(t("ui.dock.source"), self)
        dock.setObjectName("sourceDock")
        body = QWidget(dock)
        layout = QVBoxLayout(body)
        self.cell_label = QLabel("اختر خلية لعرض قيمتها ومصدرها.", body)
        self.cell_label.setObjectName("headline")
        self.provenance_label = QLabel("لا يوجد تحديد بعد.", body)
        self.provenance_label.setObjectName("muted")
        self.row_text = QPlainTextEdit(body)
        self.row_text.setReadOnly(True)
        self.row_text.setMaximumHeight(110)
        self.source_image = QLabel("لا يوجد رسم بعد.", body)
        self.source_image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.source_image.setMinimumHeight(120)
        layout.addWidget(self.cell_label)
        layout.addWidget(self.provenance_label)
        layout.addWidget(self.row_text)
        layout.addWidget(self.source_image)
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        dock.setWidget(body)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)
        # Nothing to show until a value is chosen, and an empty panel across the
        # bottom of the window is a band of white that reads as a broken layout.
        # ``show_highlight`` brings it back the moment there is an image.
        dock.setVisible(False)
        self.source_dock = dock

    def _build_review_queue(self) -> None:
        """Cells the data leaves empty, with an accept and a reject action."""
        dock = QDockWidget(t("ui.dock.review"), self)
        dock.setObjectName("reviewDock")
        # The shell hides this dock while the review screen is in front, so one
        # item is never shown twice.
        self.review_dock = dock
        body = QWidget(dock)
        layout = QVBoxLayout(body)
        self.review = QListWidget(body)
        self.review_accept = QPushButton("قبول القيمة", body)
        self.review_accept.clicked.connect(self.accept_review_item)
        self.review_reject = QPushButton("رفض القيمة", body)
        self.review_reject.clicked.connect(self.reject_review_item)
        actions = QHBoxLayout()
        actions.addWidget(self.review_accept)
        actions.addWidget(self.review_reject)
        self.review_confidence = ConfidenceBadge(None, body)
        self.review_empty = QLabel("لا توجد قيم تحتاج مراجعة في هذا الجدول.", body)
        self.review_empty.setObjectName("emptyHint")
        self.review_empty.setWordWrap(True)
        layout.addWidget(self.review_empty)
        layout.addWidget(self.review, 1)
        layout.addWidget(self.review_confidence)
        layout.addLayout(actions)
        dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        dock.setWidget(body)
        dock.setMinimumWidth(260)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
        self.review_items: list[tuple[int, str, str]] = []
        self.review_scores: dict[tuple[int, str], Confidence] = {}
        self.accepted_items: list[tuple[int, str, str]] = []
        self.rejected_items: list[tuple[int, str, str]] = []
        self.review.currentRowChanged.connect(self._on_review_row)
        self.refill_review()

    def refill_review(self) -> int:
        """Fill the queue from the data and say how many items it holds."""
        self.review.clear()
        self.review_items = find_review_items(self._model)
        for row, column, reason in self.review_items:
            self.review.addItem(f"صف {row + 1:,} • {column} — {reason}")
        self._sync_review_empty()
        return len(self.review_items)

    def drop_review_item(self, row: int, column: str) -> bool:
        """Remove one item from the dock's queue after another view decided it.

        The dock and the review screen show the same queue; a decision taken on
        the screen has to leave the dock, or the same cell is queued twice.
        """
        for index, item in enumerate(self.review_items):
            if item[0] == row and item[1] == column:
                self.review_items.pop(index)
                self.review.takeItem(index)
                self._sync_review_empty()
                return True
        return False

    def _sync_review_empty(self) -> None:
        """Show the empty sentence instead of a blank list and two dead buttons."""
        has_items = bool(self.review_items)
        self.review_empty.setVisible(not has_items)
        self.review.setVisible(has_items)
        self.review_accept.setVisible(has_items)
        self.review_reject.setVisible(has_items)
        self.review_confidence.setVisible(has_items)

    def set_review_confidence(self, row: int, column: str, confidence: Confidence) -> None:
        """Record a real engine score for one queued item.

        The review queue carries no engine scores today, so this stays empty
        until a real engine supplies one. Nothing fills it with a guess.
        """
        self.review_scores[(row, column)] = confidence
        self._on_review_row(self.review.currentRow())

    def _on_review_row(self, index: int) -> None:
        """Show the selected item's score, or say plainly that there is none."""
        if 0 <= index < len(self.review_items):
            row, column, _reason = self.review_items[index]
            self.review_confidence.set_confidence(self.review_scores.get((row, column)))
        else:
            self.review_confidence.set_confidence(None)

    def _resolve_review(self, accepted: bool) -> None:
        """Take the selected item out of the queue and record the decision."""
        index = self.review.currentRow()
        if index < 0 or index >= len(self.review_items):
            return
        item = self.review_items.pop(index)
        self.review.takeItem(index)
        self._sync_review_empty()
        if accepted:
            self.accepted_items.append(item)
            self.statusBar().showMessage(f"قُبلت: صف {item[0] + 1:,} • {item[1]}")
        else:
            self.rejected_items.append(item)
            self.statusBar().showMessage(f"رُفضت: صف {item[0] + 1:,} • {item[1]}")

    def accept_review_item(self) -> None:
        """Keep the value as it stands."""
        self._resolve_review(True)

    def reject_review_item(self) -> None:
        """Mark the value as rejected."""
        self._resolve_review(False)

    def open_source_viewer(self) -> None:
        """Show the panel that names the exact cell behind a value."""
        self.source_dock.setVisible(True)
        self.source_dock.raise_()

    def show_highlight(self, image_path: str, box: tuple[float, float, float, float]) -> None:
        """Draw the chart with the chosen value's box in the source viewer.

        The panel is filled here but not opened: a highlight can fire while a
        file loads, and a bottom panel that opens by itself takes a third of the
        window from the screen. ``open_source_viewer`` opens it on a user action.
        """
        if self.source_dock.isVisible():
            self.source_dock.setVisible(True)
        pixmap = highlight_pixmap(image_path, box)
        if pixmap.isNull():
            self.source_image.setText(t("ui.source.image_failed"))
            return
        self.source_image.setPixmap(
            pixmap.scaled(
                460,
                240,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def _build_actions(self) -> None:
        """A toolbar whose every command also has a key."""
        toolbar = self.addToolBar("الأوامر")
        toolbar.setObjectName("commandBar")
        # «متصفح» في العربي معناها براوزر الويب، فالأمر ده كان بيتقرأ كأن التطبيق
        # بيفتح متصفح. الشاشة اللي بيفتحها اسمها كتالوج المشروع، فبقى الأمر باسمها.
        # وكل أمر بياخد جملة كاملة في التلميح، لأن الأسماء قصيرة والكلمة لوحدها
        # مش بتقول على إيه بتعمل.
        for text, shortcut, slot, hint in (
            (
                t("ui.shortcut.refresh"),
                QKeySequence.StandardKey.Refresh,
                self._refresh,
                t("ui.shortcut.refresh.hint"),
            ),
            (
                t("ui.shortcut.last_row"),
                QKeySequence("Ctrl+End"),
                self.go_to_last_row,
                t("ui.shortcut.last_row.hint"),
            ),
            (
                t("ui.shortcut.theme"),
                QKeySequence("Ctrl+T"),
                self.toggle_theme,
                t("ui.shortcut.theme.hint"),
            ),
            (
                t("ui.shortcut.copy_cell"),
                QKeySequence("Ctrl+Shift+C"),
                self.copy_cell,
                t("ui.shortcut.copy_cell.hint"),
            ),
            (
                t("ui.shortcut.find"),
                QKeySequence.StandardKey.Find,
                self.focus_catalog_filter,
                t("ui.shortcut.find.hint"),
            ),
        ):
            action = QAction(text, self)
            action.setShortcut(shortcut)
            action.setToolTip(hint)
            action.setStatusTip(hint)
            action.triggered.connect(slot)
            toolbar.addAction(action)
        # The tabs are a strip of their own across the top of the window, so naming
        # them again as toolbar buttons printed the same six words twice on one
        # screen. The keys stay: they are window actions, not buttons.
        for text, shortcut, slot in (
            (t("ui.tab.data"), QKeySequence("Ctrl+1"), lambda: self._show_tab("data")),
            (t("ui.tab.pipeline"), QKeySequence("Ctrl+2"), lambda: self._show_tab("pipeline")),
            (t("ui.tab.design"), QKeySequence("Ctrl+3"), lambda: self._show_tab("design")),
        ):
            action = QAction(text, self)
            action.setShortcut(shortcut)
            action.triggered.connect(slot)
            self.addAction(action)

    def _show_tab(self, role: str) -> None:
        """Switch to a named tab, whichever index it landed on.

        The pipeline tab only exists when a lineage graph was loaded, so the
        keys name the screen rather than a position.
        """
        targets = {
            # The grid sits inside the design card now, so the card is what the
            # tab holds; the grid itself is still a valid thing to ask for.
            "data": getattr(self, "data_card", None) or self.grid,
            "pipeline": self.pipeline,
            "design": self.designer_scroll,
        }
        widget = targets.get(role)
        if widget is None:
            return
        index = self.tabs.indexOf(widget)
        if index < 0:
            parent = widget.parentWidget()
            while index < 0 and parent is not None:
                index = self.tabs.indexOf(parent)
                parent = parent.parentWidget()
        if index >= 0:
            self.tabs.setCurrentIndex(index)

    def focus_catalog_filter(self) -> None:
        """Put the cursor in the catalog search box."""
        self.catalog_filter.setFocus()
        self.catalog_filter.selectAll()

    def copy_cell(self) -> None:
        """Copy the value of the selected cell as text."""
        index = self.grid.currentIndex()
        if not index.isValid():
            return
        value = self._model.raw_value(index.row(), index.column())
        QGuiApplication.clipboard().setText(str(value))
        self.statusBar().showMessage(f"نُسخت القيمة: {value}")

    def _wire(self) -> None:
        """Selecting a cell fills the source viewer."""
        self.grid.selectionModel().currentChanged.connect(self._on_cell_changed)
        # شريط الحالة بيقول عدد الصفوف اللي بعد الفلترة، فلازم يتحدّث مع كل
        # فلتر ومع كل إعادة تحميل؛ الرقم اللي بيفضل على قيمة قديمة أسوأ من
        # إنه ما يبقاش موجود.
        filter_row = getattr(self.grid, "filter_row", None)
        if filter_row is not None:
            filter_row.filter_changed.connect(self._refresh_status)
        self._model.modelReset.connect(self._refresh_status)
        self.grid.verticalScrollBar().valueChanged.connect(self._refresh_range_label)
        # الشبكة بتتغيّر حجمها مع النافذة ومع فتح اللوحات، وعدد الصفوف الظاهرة
        # بيتغيّر معاها، فالسطر بيتحدّث على كل تغيير حجم.
        self.grid.viewport().installEventFilter(self)
        self._refresh_range_label()
        if self.designer is not None:
            self.designer.source_highlighted.connect(self.show_highlight)

    def _on_cell_changed(self, current: Any, _previous: Any) -> None:
        """Show the value, its coordinates and its row."""
        if not current.isValid():
            return
        row, column = current.row(), current.column()
        name = self._model.column_label(column)
        value = self._model.raw_value(row, column)
        if self._model.is_row_number(column):
            self.cell_label.setText(t("ui.cell.row_number", value=f"{value:,}"))
        else:
            self.cell_label.setText(f"{name} = {value}")
        self.provenance_label.setText(
            f"الخلية: الصف {row + 1:,} • العمود {name} • مجموعة البيانات: {self.windowTitle()}"
        )
        row_values = self._model.row_values(row)
        self.row_text.setPlainText(
            "\n".join(f"{key}: {row_values[key]}" for key in self._model.columns)
        )
        self.statusBar().showMessage(self.status_text())

    def go_to_last_row(self) -> None:
        """Jump to the last row, which is where a virtualized grid earns its keep."""
        last = self._model.rowCount() - 1
        index = self._model.index(last, 0)
        self.grid.setCurrentIndex(index)
        self.grid.scrollTo(index)

    def _refresh(self) -> None:
        """Ask the view to repaint from the model."""
        self.grid.viewport().update()
        self.statusBar().showMessage(self.status_text())

    def toggle_theme(self) -> str:
        """Switch between the light and the dark stylesheet, without a restart."""
        mode = b_theme.toggle(QApplication.instance())
        self._theme_name = mode
        self.statusBar().showMessage(f"المظهر: {b_theme.mode_name_ar(mode)}")
        return mode

    def refresh_data(self) -> int:
        """Drop the pages held in memory and count the rows again."""
        self._model.reload()
        rows = self._model.rowCount()
        self.statusBar().showMessage(f"أُعيد تحميل الجدول: {rows:,} صف")
        return rows
