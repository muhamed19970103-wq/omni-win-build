"""Starting the desktop application: one theme, Arabic first, right to left."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from omni.branding import BrandConfig
from omni.ui import b_theme
from omni.ui.brand import apply_brand
from omni.ui.components.qss import component_stylesheet
from omni.ui.fonts import register_fonts
from omni.ui.theme import high_contrast_theme, stylesheet
from omni.ui.window import MainWindow

__all__ = ["apply_theme", "create_app", "main_window"]


def create_app(argv: list[str] | None = None) -> QApplication:
    """The application object, right-to-left, on whatever display it is given.

    It never chooses a display platform: forcing ``QT_QPA_PLATFORM=offscreen``
    here shipped a build that opened no window at all on Windows while its
    startup log said OMNI-STARTUP-OK, because the offscreen loop answers the
    mouse and reports a window title without painting one. A caller that has no
    display (a test, a screenshot script) sets the variable itself.
    """
    existing = QApplication.instance()
    app: QApplication = existing if isinstance(existing, QApplication) else QApplication(argv or [])
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    app.setApplicationName("OmniAnalyzer")
    install_arabic_dialog_buttons(app)
    register_fonts()
    return app


#: Qt's own translations for the widgets this app does not draw itself: the
#: buttons on a QMessageBox («OK» / «Cancel») and the context menus inside a text
#: field come from Qt, not from our catalogue. Without this, an Arabic screen
#: answers an error with an English button (DF-193).
QT_TRANSLATION = "qtbase_ar"

#: The translators handed to Qt, kept alive for as long as the process runs.
_INSTALLED_TRANSLATORS: list[Any] = []


def install_arabic_dialog_buttons(app: QApplication) -> bool:
    """Load Qt's Arabic strings so its own buttons stop answering in English.

    The file ships with PySide6; a build that drops it keeps working and falls
    back to English, which is why this returns a bool instead of raising: a
    missing translation is a smaller fault than a window that will not open. The
    installer ships the file (packaging/omnianalyzer.spec lists it), and
    ``tests/test_ui_dialog_buttons_are_arabic.py`` fails when it does not load.
    """
    from PySide6.QtCore import QLibraryInfo, QTranslator  # noqa: PLC0415 - Qt at call time

    # مفيش أب: `QTranslator(app)` بيربط الـtranslator بكائن Qt، و`create_app`
    # بتنادي بـ`app` اللي ممكن يكون غلاف مش QObject (تست البدء بيدّي
    # `FakeApplication`)، فـQt بترفض الوسيط. القايمة تحت هي اللي بتحفظه حي.
    translator = QTranslator()
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if not translator.load(QT_TRANSLATION, folder):
        return False
    app.installTranslator(translator)
    # Qt keeps a translator alive only while a Python reference exists, so the
    # module holds it: the app object would need an attribute its Qt type does
    # not have, and a list here outlives every call.
    _INSTALLED_TRANSLATORS.append(translator)
    return True


def apply_theme(app: QApplication, name: str = "light") -> str:
    """Paint every screen with one theme and hand back its name.

    Light and dark are the design-B stylesheets, applied whole from their own
    files; the high-contrast theme still comes from the generated token block.
    """
    if name in b_theme.MODES:
        return b_theme.apply(app, name)
    builders = {"high_contrast": high_contrast_theme}
    if name not in builders:
        raise ValueError(
            f"unknown theme {name!r}; expected one of {', '.join((*b_theme.MODES, *builders))}"
        )
    theme = builders[name]()
    app.setStyleSheet(stylesheet(theme) + component_stylesheet(theme))
    return theme.name


def main_window(
    model: Any,
    *,
    dataset_label: str,
    theme_name: str = "light",
    graph: Any = None,
    frame: Any = None,
    with_shell: bool = True,
    templates: list[dict[str, Any]] | None = None,
    previewer: Any = None,
    samples: list[dict[str, Any]] | None = None,
    brand: BrandConfig | None = None,
    demo: Any = None,
    protection_note: str = "",
) -> MainWindow:
    """A window for one dataset, painted with the requested theme.

    A white-label build passes its identity as ``brand``: the language, the
    accent and the application name reach the screen before any widget is built,
    so every label is created in the build's own language.

    A demonstration passes its ``demo`` session, and the shell says so on every
    tab, so a screen shown to someone can never pass for their own data.
    """
    app = create_app()
    apply_theme(app, theme_name)
    if brand is not None:
        apply_brand(app, brand)
    window = MainWindow(
        model,
        dataset_label=dataset_label,
        theme_name=theme_name,
        graph=graph,
        frame=frame,
        with_shell=with_shell,
        templates=templates,
        previewer=previewer,
        samples=samples,
        protection_note=protection_note,
    )
    if demo is not None and window.shell is not None:
        window.shell.set_demo(demo)
    return window
