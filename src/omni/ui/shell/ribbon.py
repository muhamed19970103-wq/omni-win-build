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
        self.setFixedHeight(int(_metrics()["ribbon_height"]) - 20)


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


class RibbonGroup(QWidget):
    """A caption at the bottom and the buttons that belong to it above."""

    def __init__(self, title: str, parent: Any = None) -> None:
        """An empty group; the caller adds its buttons."""
        super().__init__(parent)
        self.setObjectName("ribbonGroup")
        self._buttons: dict[str, RibbonButton] = {}
        self._menus: dict[str, RibbonMenu] = {}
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
        self._row.addWidget(button)
        return button

    def add_menu(self, title: str, key: str = "more") -> RibbonMenu:
        """Add a «المزيد» menu to the group and hand it back."""
        menu = RibbonMenu(title, self)
        self._menus[key] = menu
        self._row.addWidget(menu)
        return menu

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
