"""The design's ribbon: five tabs over one row of button groups.

Design B puts a dark strip of five tabs at the top of the window and, under it, a
58-pixel body of buttons gathered in groups with a caption. The body belongs to the
tab above it, so the reader sees one page of commands at a time.

Nothing here decides what a command means: every button carries a key, and the
window wires that key to something it already does. A button with no key behind
it would be a button that lies.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from omni.branding.catalog import t
from omni.ui import b_theme

__all__ = ["Ribbon", "RibbonGroup", "RibbonMenu"]


def _metrics() -> dict[str, Any]:
    """The ribbon's own numbers, from the token file."""
    return dict(b_theme.tokens()["metrics"])


class RibbonButton(QToolButton):
    """One command: a caption, a tooltip and a key that the window answers."""

    def __init__(self, key: str, title: str, tooltip: str = "", parent: Any = None) -> None:
        """A flat button that fills its group's row."""
        super().__init__(parent)
        self.setObjectName("RibbonButton")
        self.key = key
        self.setText(title)
        self.setToolTip(tooltip or title)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoRaise(False)
        # الارتفاع من sizeHint بتاع الزرار، مش رقم ثابت: 46px كانت أقل من اللي
        # النص محتاجه، فالمدّة فوق «آ» ونقطة «خ» في «آخر صف» كانوا بيتقصّوا
        # والشاشة تقراها «أدر صف». الحد الأدنى من التوكنز لسه بيحكم.
        self.setMinimumHeight(int(_metrics()["ribbon_height"]) - 20)


class RibbonMenuAction(QObject):
    """One command inside a group's «المزيد» menu.

    بيحمل نفس العقد اللي الزرار بيحمله (`key` و`clicked`)، فالشِل بيوصّل
    الاتنين بنفس السطر، والتستات بتعدّ المفاتيح من مكان واحد.
    """

    clicked = Signal()

    def __init__(self, key: str, action: Any) -> None:
        """Wrap one Qt action and keep its key."""
        super().__init__()
        self.key = key
        self._action = action
        self._action.triggered.connect(lambda _checked=False: self.clicked.emit())

    def text(self) -> str:
        """What the menu entry says."""
        return str(self._action.text())

    def click(self) -> None:
        """Trigger the entry, as clicking it would."""
        self._action.trigger()


class RibbonMenu(QToolButton):
    """«المزيد»: الأوامر الأقل استخدامًا في قائمة، مش في الشريط.

    الشريط ثابت العرض، وأي زرار زيادة كان بيوسّع النافذة كلها ويقصّ أول
    الشاشة. القائمة دي بتحل المكان من غير شريط تمرير ومن غير قصّ.
    """

    def __init__(self, title: str, parent: Any = None) -> None:
        """A menu button that opens its list on click."""
        super().__init__(parent)
        self.setObjectName("RibbonMenu")
        self.setText(title)
        self.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.setFixedHeight(int(_metrics()["ribbon_height"]) - 20)
        self._menu = QMenu(self)
        self.setMenu(self._menu)
        self._items: dict[str, RibbonMenuAction] = {}
        self._title = title
        self._name_items()

    def add_button(self, key: str, title: str, tooltip: str = "") -> RibbonMenuAction:
        """Add one command to the menu."""
        action = self._menu.addAction(title)
        action.setToolTip(tooltip or title)
        item = RibbonMenuAction(key, action)
        self._items[key] = item
        return item

    def buttons(self) -> dict[str, RibbonMenuAction]:
        """Every command in the menu, by key."""
        return dict(self._items)

    def _name_items(self) -> None:
        """التلميح بيسمّي اللي جوه القائمة بالحرف، مش «المزيد» وبس.

        محمد بيكره إن زرار كان قدامه ويختفي: القائمة لازم تقول قبل ما تتفتح
        إن اللي نزل جواها هو «صدّر كل الشيتات» و«قارن نسختين».
        """
        titles = [item.text() for item in self._items.values()]
        self.setToolTip(
            t("shell.ribbon.more_tip", items=" · ".join(titles)) if titles else self._title
        )

    def drop(self, key: str) -> bool:
        """شيل أمر من القائمة (لما زراره يرجع للصف)."""
        item = self._items.pop(key, None)
        if item is None:
            return False
        self._menu.removeAction(item._action)
        return True


class RibbonGroup(QWidget):
    """A caption at the bottom and the buttons that belong to it above."""

    def __init__(self, title: str, parent: Any = None) -> None:
        """An empty group; the caller adds its buttons."""
        super().__init__(parent)
        self.setObjectName("ribbonGroup")
        self._buttons: dict[str, RibbonButton] = {}
        self._menus: dict[str, RibbonMenu] = {}
        #: ترتيب الأوامر كما أضافها الشِل، عشان الرجوع من «المزيد» يرجّعها مكانها.
        self._order: list[str] = []
        #: أي أمر اتنقل لقائمة «المزيد» في هذا المجموعة.
        self._parked: dict[str, bool] = {}
        self._row = QHBoxLayout()
        # هوامش ومسافات أضيق: الشريط كله كان بيطلب ٨٢٩px، ومساحة المحتوى على
        # ١٠٢٤px بعد قفل الكتالوج ٨٠٨px — يعني ٢١px كانت بتطلّع تمرير أفقي.
        self._row.setContentsMargins(6, 2, 6, 0)
        self._row.setSpacing(2)
        self.caption = QLabel(title, self)
        self.caption.setObjectName("RibbonGroupLabel")
        self.caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 2)
        layout.setSpacing(0)
        layout.addLayout(self._row, 1)
        layout.addWidget(self.caption)

    def add_button(self, key: str, title: str, tooltip: str = "") -> RibbonButton:
        """Add one command to the group."""
        button = RibbonButton(key, title, tooltip, self)
        self._buttons[key] = button
        self._order.append(key)
        self._parked[key] = False
        self._row.addWidget(button)
        return button

    def add_menu(self, title: str, key: str = "more") -> RibbonMenu:
        """Add a «المزيد» menu to the group and hand it back."""
        menu = RibbonMenu(title, self)
        self._menus[key] = menu
        self._row.addWidget(menu)
        return menu

    def row_keys(self) -> list[str]:
        """مفاتيح الأزرار اللي لسه في الصف، بترتيب ظهورها."""
        return [
            key
            for key in self._buttons
            if self._buttons[key].isVisible() or not self._parked.get(key)
        ]

    def park(self, key: str, menu_title: str) -> Any:
        """انقل زرار من الصف لقائمة «المزيد» في نفس المجموعة.

        الزرار بيتشال من الصف (مش بيتخفي بس) عشان عرض المجموعة ينزل فعلًا،
        والقائمة بتتولد أول مرة محتاجة. بيرجّع عنصر القائمة الجديد.
        """
        button = self._buttons.get(key)
        if button is None:
            return None
        self._row.removeWidget(button)
        button.hide()
        menu = self._menus.get("more")
        if menu is None:
            menu = self.add_menu(menu_title, "more")
        item = menu.add_button(key, button.text(), button.toolTip())
        menu._name_items()
        self._parked[key] = True
        return item

    def unpark(self, key: str) -> bool:
        """رجّع زرار من «المزيد» للصف، في مكانه الأصلي (قبل القائمة)."""
        if not self._parked.get(key):
            return False
        button = self._buttons.get(key)
        menu = self._menus.get("more")
        if button is None or menu is None:
            return False
        menu.drop(key)
        # المكان الأصلي: قبل أول زرار في الصف بييجي بعده في ترتيب الإضافة،
        # وإلا قبل القائمة. الفهرس بيتحسب من الصف الحالي مش من الترتيب الكامل.
        later = set(self._order[self._order.index(key) + 1 :]) if key in self._order else set()
        index = self._row.count()
        for position in range(self._row.count()):
            entry = self._row.itemAt(position)
            item = entry.widget() if entry is not None else None
            if isinstance(item, RibbonButton) and item.key in later:
                index = position
                break
            if isinstance(item, RibbonMenu):
                index = position
                break
        self._row.insertWidget(index, button)
        button.show()
        self._parked[key] = False
        menu._name_items()
        if not menu.buttons():
            self._row.removeWidget(menu)
            menu.hide()
        return True

    def parked_keys(self) -> list[str]:
        """مفاتيح الأوامر اللي اتنقلت لـ«المزيد» دلوقتي."""
        return [key for key, parked in self._parked.items() if parked]

    def button(self, key: str) -> Any:
        """The button carrying one key, in the row or in a menu."""
        if key in self._buttons:
            return self._buttons[key]
        for menu in self._menus.values():
            items = menu.buttons()
            if key in items:
                return items[key]
        raise KeyError(key)

    def buttons(self) -> dict[str, Any]:
        """Every command in the group, by key — buttons and menu entries."""
        found: dict[str, Any] = dict(self._buttons)
        for menu in self._menus.values():
            found.update(menu.buttons())
        return found

    def texts(self) -> list[str]:
        """What the buttons say, in the order they were added."""
        return [button.text() for button in self._buttons.values()]


class Ribbon(QWidget):
    """The strip of tabs and the body of groups under it."""

    command = Signal(str)
    page_changed = Signal(str)

    def __init__(self, parent: Any = None) -> None:
        """An empty ribbon; pages are added by name."""
        super().__init__(parent)
        self.setObjectName("Ribbon")
        # The strip runs the width of the window, so it asks the toolbar to
        # stretch it instead of shrinking to the width of its own buttons.
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        metrics = _metrics()
        self._tabs: dict[str, QPushButton] = {}
        self._pages: dict[str, QWidget] = {}
        self._rows: dict[str, QHBoxLayout] = {}
        self._page_key = ""
        #: منع إعادة الدخول: توزيع الأوامر بيغيّر التخطيط، والتخطيط بيطلب مقاس.
        self._fitting = False
        #: آخر عرض اتوزّعت عليه الأوامر، عشان التوزيع ما يتكرّرش بلا تغيير.
        self._fitted_width = -1
        self.tab_strip = QWidget(self)
        self.tab_strip.setObjectName("RibbonTabs")
        self.tab_strip.setFixedHeight(int(metrics["ribbon_tabs_height"]))
        self._tab_row = QHBoxLayout(self.tab_strip)
        self._tab_row.setContentsMargins(6, 0, 6, 0)
        self._tab_row.setSpacing(2)
        self._tab_row.addStretch(1)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self.body = QStackedWidget(self)
        self.body.setObjectName("ribbonBody")
        self.body.setFixedHeight(int(metrics["ribbon_height"]))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.tab_strip)
        layout.addWidget(self.body)

    def fit_to_width(self, available: int) -> int:
        """نزّل أوامر «المزيد» أو رجّعها عشان الشريط يقعد في العرض المتاح.

        الشريط ثابت العرض: عرضه الأدنى بيكبر مع حجم الخط (٨٢٩px عند 9pt و١٢٧٧px
        عند 16pt)، فكان بيوسّع الصفحة كلها ويطلّع تمرير أفقي. هنا الأوامر
        الأقل استخدامًا (آخر الأزرار في آخر مجموعة) بتنزل «المزيد» بالعرض،
        وبترجع مكانها لما المساحة تسمح. مفيش أمر بيتشال.

        القياس بهوامش أمان (``SLACK``): النزول بيحصل عند أي زيادة، والرجوع
        بيحصل بس لما فيه مساحة زايدة، فالتبديل ما بيرنّش بين الحالتين.
        """
        if available <= 0:
            return 0
        # كل الصفحات، مش الصفحة المعروضة بس: جسم الشريط `QStackedWidget` بياخد
        # أدنى عرض أكبر صفحة فيه، فصفحة واحدة عريضة بتوسّع الشريط كله.
        for page in self._pages.values():
            self._fit_page(page, available)
        return self.width()

    def _fit_page(self, page: QWidget, available: int) -> None:
        """وزّع أوامر صفحة واحدة بين صفها وقائمة «المزيد» حسب العرض المتاح."""
        groups = list(page.findChildren(RibbonGroup))
        if not groups:
            return
        # مرحلتان منفصلتان: نزّل لحد ما يدخل، وبعدها رجّع لحد ما المساحة تخلص.
        # حلقة واحدة بتعمل الاثنين بترنّح بين الحالتين وتقف على «كل حاجة نازلة».
        for _attempt in range(96):
            if self._measure(page) <= available:
                break
            if not self._park_one(groups):
                return
        for _attempt in range(96):
            key = self._unpark_one(groups)
            if key is None:
                return
            if self._measure(page) > available - self.SLACK:
                # رجّعه تاني: المساحة مش كفاية، والحد الأمان اتحافظ عليه.
                self._park_one_key(groups, key)
                return

    #: مساحة أمان بالبكسل قبل ما أمر يرجع من «المزيد» للصف.
    SLACK = 12

    @staticmethod
    def _measure(page: QWidget) -> int:
        """أدنى عرض الصفحة بعد تفعيل تخطيطها (من غير ما نستنى دورة أحداث)."""
        return page.minimumSizeHint().width()

    def _park_one_key(self, groups: list[RibbonGroup], key: str) -> bool:
        """نزّل أمرًا بعينه لـ«المزيد» (لما الرجوع يبيّن إن المساحة مش كفاية)."""
        for group in groups:
            if key in group.buttons() and group.park(key, t("shell.ribbon.more")):
                self._connect_parked(group, key)
                return True
        return False

    def _needed_width(self, groups: list[RibbonGroup]) -> int:
        """عرض الصفحة المحسوب من الأزرار الظاهرة، بلا انتظار تخطيط.

        `minimumSizeHint` بيرجّع رقم قديم لحد ما التخطيط يتفعّل، فحلقة التوزيع
        كانت بتنزل أوامر أكتر من اللازم (١٢pt نزّل لحد ٤٤٦px والمساحة ٨٤٤).
        الجمع هنا مباشر من مقاسات الأزرار والقوائم.
        """
        total = 0
        for group in groups:
            row = 0
            items = 0
            for position in range(group._row.count()):
                entry = group._row.itemAt(position)
                widget = entry.widget() if entry is not None else None
                if widget is None or not widget.isVisibleTo(group):
                    continue
                row += widget.sizeHint().width() + 2
                items += 1
            total += row + 12 if items else 0
        return total + 12

    def _park_one(self, groups: list[RibbonGroup]) -> bool:
        """انقل آخر أمر متاح من آخر مجموعة لقائمة «المزيد»."""
        for group in reversed(groups):
            for key in reversed(group.row_keys()):
                if group.park(key, t("shell.ribbon.more")):
                    self._connect_parked(group, key)
                    return True
        return False

    def _unpark_one(self, groups: list[RibbonGroup]) -> str | None:
        """رجّع أمر واحد من «المزيد» للصف، بالعكس من ترتيب النزول.

        بيرجّع مفتاح الأمر اللي رجع (أو لا شيء)، عشان اللي استدعاه يقدر يرجّعه
        تاني لو المساحة طلعت مش كفاية.
        """
        for group in groups:
            parked = group.parked_keys()
            # آخر أمر نزل هو أول أمر يرجع.
            if parked and group.unpark(parked[-1]):
                return parked[-1]
        return None

    def _connect_parked(self, group: RibbonGroup, key: str) -> None:
        """أمر انتقل لـ«المزيد» لازم يبعت نفس الأمر اللي الزرار بيبعته."""
        item = group.buttons().get(key)
        if item is not None:
            item.clicked.connect(lambda name=key: self.command.emit(name))

    def resizeEvent(self, event: Any) -> None:  # noqa: N802 - Qt API
        """أي تغيير عرض بيعيد توزيع الأوامر بين الصف و«المزيد»."""
        super().resizeEvent(event)
        if self._fitting:
            return
        # التوزيع بيحصل مرة واحدة لكل عرض جديد. القياس نفسه بيبلّغ عن حاجة
        # اتغيّرت، فتكراره على نفس العرض كان بيحرّك الصف بكسلات بلا سبب.
        width = self.width()
        if width == self._fitted_width:
            return
        self._fitting = True
        try:
            self.fit_to_width(width)
            self._fitted_width = width
        finally:
            self._fitting = False

    def add_leading(self, widget: QWidget) -> None:
        """عنصر ثابت في **أول** صف التابات، ظاهر على كل الصفحات.

        محفوظ للي بيحتاجه؛ «كل التابات» اللي كان بيستخدمه اتشال من المنتج
        (2026-12-22)، فالصف بيبدأ بصفحة من غير عنصر قبله.
        """
        self._tab_row.insertWidget(0, widget)

    def add_page(self, key: str, title: str) -> QWidget:
        """Add a tab and the page that belongs to it, and hand the page back."""
        tab = QPushButton(title, self.tab_strip)
        tab.setObjectName("ribbonTab")
        # The key travels with the button so a test, or a screen registering
        # itself later, can name the tab it means.
        tab.setProperty("page", key)
        tab.setCheckable(True)
        tab.setCursor(Qt.CursorShape.PointingHandCursor)
        tab.clicked.connect(lambda _checked=False, page=key: self.set_page(page))
        self._group.addButton(tab)
        self._tab_row.addWidget(tab)
        page = QWidget()
        page.setObjectName("ribbonPage")
        row = QHBoxLayout(page)
        row.setContentsMargins(6, 0, 6, 0)
        row.setSpacing(0)
        row.addStretch(1)
        # الصفحة بعرض الشاشة بالظبط: مفيش سكرول ومفيش توسيع للنافذة. الأوامر
        # اللي مش لاقية مكان بتتنقل لـ«المزيد» في نفس الصفحة.
        self.body.addWidget(page)
        self._tabs[key] = tab
        self._pages[key] = page
        self._rows[key] = row
        if not self._page_key:
            self.set_page(key)
        return page

    def add_group(self, page_key: str, title: str) -> RibbonGroup:
        """Add one captioned group of buttons to a page."""
        page = self._pages[page_key]
        layout = self._rows[page_key]
        group = RibbonGroup(title, page)
        # The stretch keeps the groups on the reading edge of a right-to-left row.
        layout.insertWidget(layout.count() - 1, group)
        separator = QWidget(page)
        separator.setObjectName("RibbonSeparator")
        separator.setFixedWidth(1)
        layout.insertWidget(layout.count() - 1, separator)
        return group

    def pages(self) -> list[str]:
        """The page keys, in tab order."""
        return list(self._pages)

    def page(self) -> str:
        """The page the reader is looking at."""
        return self._page_key

    def page_title(self, key: str) -> str:
        """The title the strip draws on one page's tab, or empty when it has none."""
        tab = self._tabs.get(key)
        return tab.text() if tab is not None else ""

    def set_page_order(self, keys: tuple[str, ...]) -> int:
        """رتّب تابات الصفحات الظاهرة على ترتيب معيّن، وأي تاب مش مذكور يفضل.

        الترتيب بيحصل في صف التابات نفسه (بعد العنصر الأول الثابت)، فالمستخدم
        بيشوف الملف بيدفع الشاشة اللي بتخدمه لقدام.
        """
        moved = 0
        position = 0  # مفيش عنصر ثابت في أول الصف بعد شيل «كل التابات»
        for key in keys:
            tab = self._tabs.get(key)
            if tab is None:
                continue
            current = self._tab_row.indexOf(tab)
            if current < 0:
                continue
            self._tab_row.removeWidget(tab)
            self._tab_row.insertWidget(position, tab)
            moved += 1
            position += 1
        return moved

    def set_page(self, key: str) -> bool:
        """Show one page and mark its tab; a name nobody added changes nothing."""
        page = self._pages.get(key)
        tab = self._tabs.get(key)
        if page is None or tab is None:
            return False
        changed = key != self._page_key
        self._page_key = key
        self.body.setCurrentWidget(page)
        tab.setChecked(True)
        if changed:
            self.page_changed.emit(key)
        return True

    def tab(self, key: str) -> QPushButton:
        """The tab button of one page."""
        return self._tabs[key]

    def groups(self, page_key: str) -> list[RibbonGroup]:
        """The groups on one page, in the order they were added."""
        page = self._pages[page_key]
        return [
            child
            for child in page.children()
            if isinstance(child, RibbonGroup) and child.parent() is page
        ]

    def button(self, key: str) -> Any:
        """One command anywhere in the ribbon, by its key — button or menu entry."""
        for page_key in self._pages:
            for group in self.groups(page_key):
                if key in group.buttons():
                    return group.button(key)
        raise KeyError(key)

    def buttons(self) -> dict[str, Any]:
        """Every command in the ribbon, by key — buttons and menu entries."""
        found: dict[str, Any] = {}
        for page_key in self._pages:
            for group in self.groups(page_key):
                found.update(group.buttons())
        return found
