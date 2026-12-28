"""The states around the tabs: after an import, the jobs centre, a refusal, a password.

Run with ``python scripts/screen_states.py <output-dir>``.

``screens_all.py`` gives one image per tab. Those images show a window that has
just opened, and most of what a person actually meets happens after that: the
analysis screen once data is in, the jobs centre while something runs, the line
that tells them a file was refused, and the dialog that asks for a password.
This script drives the same entry points a click reaches — ``Shell.notify`` and
``Shell.ask_for_password_here`` — and grabs what the window draws, so the image
is the application, not a drawing of it.

Every state waits for its own end condition before the shutter: the import is
finished when the loader has stopped and the grid has rows, the jobs centre is
empty when it has no job rows, the refusal is on screen when the notification
list holds it. A state whose condition never comes writes **no image** and says
so in ``_states.txt`` next to the images: a wrong picture is worse than none,
because it makes us approve something that is not there (DF-295).

Every image is a real ``grab()``. Nothing here changes the product.
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import duckdb
from PySide6.QtCore import QEvent, QTimer
from PySide6.QtWidgets import QApplication, QDockWidget

from ui_screens import sample_frame, sample_graph

from omni.branding.catalog import t
from omni.samples import open_demo_project
from omni.samples import payloads as sample_payloads
from omni.templates import as_payload as template_payloads
from omni.ui.app import apply_theme, create_app, main_window
from omni.ui.grid import DuckTableModel

#: How long one state may take to arrive. The import of a sample is seconds on a
#: runner that is cold and alone; anything past this is a stuck job, not a wait.
TIMEOUT = 240.0


@dataclass
class State:
    """What happened to one state: did its condition come, and after how long."""

    name: str
    ok: bool
    waited: float
    note: str = ""


def _model(frame: object) -> DuckTableModel:
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


def _pump(app: QApplication) -> None:
    """Let the window draw and the worker threads deliver, once.

    The deferred deletes are sent too: a widget a screen replaced (an old
    breadcrumb, an old notice) is only removed when the event loop gets to it,
    and without a real event loop here it stayed on the window — the trail's
    previous chip was photographed floating in the toolbar, which no person
    would ever see (DF-295).
    """
    app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    app.processEvents()
    time.sleep(0.02)


def _wait_for(app: QApplication, condition: Callable[[], bool], *, timeout: float) -> tuple[bool, float]:
    """Pump the window until ``condition`` holds or the timeout runs out.

    The condition is the state's own end signal — the loader stopped, the grid
    has rows, the notice is in the list — never a fixed sleep: a sleep is a guess
    about how long the work takes on this machine, and it guessed wrong on
    Windows (DF-295).
    """
    started = time.monotonic()
    while True:
        # Deferred deletes are delivered too: a screen that replaced a widget
        # (an old breadcrumb chip, an old notice) only removes it when the event
        # loop gets there, and this loop is the only event loop the window has
        # here. Without it the previous crumb was photographed floating in the
        # toolbar — a widget the application had already deleted (DF-298).
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()
        try:
            if condition():
                return True, time.monotonic() - started
        except RuntimeError:
            # A widget closed under us mid-wait; that is not the condition.
            pass
        if time.monotonic() - started >= timeout:
            return False, time.monotonic() - started
        time.sleep(0.02)


def _capture_state(
    app: QApplication,
    name: str,
    *,
    condition: Callable[[], bool],
    grab: Callable[[], Path],
    states: list[State],
    timeout: float = TIMEOUT,
) -> Path | None:
    """Wait for one state, then grab it — or write nothing and record the failure."""
    ok, waited = _wait_for(app, condition, timeout=timeout)
    if not ok:
        states.append(State(name, False, waited, "الشرط ما اتحققش — مفيش صورة"))
        print(f"::warning title=screenshot state::{name} لم تتحقق بعد {waited:.1f} ثانية — لم تُكتب صورة")
        return None
    path = grab()
    states.append(State(name, True, waited, f"استنى {waited:.1f} ثانية لحد ما الشرط اتحقق"))
    return path


def _write_manifest(states: list[State], directory: Path) -> Path:
    """Say, next to the images, which states were photographed and which were not."""
    lines = [
        "حالة اللقطات — كل سطر بيقول الشرط اتحقق ولا لأ، وبعد كام ثانية.",
        "",
    ]
    for state in states:
        mark = "OK  " if state.ok else "FAILED"
        lines.append(f"{mark} {state.name} — {state.note} ({state.waited:.1f}s)")
    failed = [state.name for state in states if not state.ok]
    lines.append("")
    lines.append(
        "كل الحالات اتكتبت."
        if not failed
        else "حالات فشلت ومفيش صورة ليها: " + "، ".join(failed)
    )
    path = directory / "_states.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(path.name, path.stat().st_size)
    return path


def _tab_index(window: Any, title: str) -> int:
    for index in range(window.tabs.count()):
        if window.tabs.tabText(index) == title:
            return index
    return -1


def _tab_index_containing(window: Any, keyword: str) -> int:
    """The first tab whose title carries the keyword, or -1."""
    for index in range(window.tabs.count()):
        if keyword in window.tabs.tabText(index):
            return index
    return -1


def _dock_for(window: Any, widget: Any) -> Any:
    """The dock that holds one shell panel, by the name ``_add_dock`` gives it."""
    if widget is None:
        return None
    return window.findChild(QDockWidget, f"shellDock-{widget.objectName()}")


def capture(directory: Path, theme: str = "light") -> list[Path]:
    """Grab the states around the tabs and return the files written."""
    directory.mkdir(parents=True, exist_ok=True)
    app = create_app([])
    apply_theme(app, theme)
    frame = sample_frame()
    demo = open_demo_project(tempfile.mkdtemp(prefix="omni-states-"), "ledger-sample")
    window = main_window(
        _model(frame),
        dataset_label="دفتر أستاذ تجريبي",
        theme_name=theme,
        graph=sample_graph(),
        frame=frame,
        templates=template_payloads(),
        samples=sample_payloads(),
        demo=demo,
    )
    window.resize(1440, 900)
    window.show()
    for _ in range(10):
        _pump(app)

    written: list[Path] = []
    states: list[State] = []

    def grab(widget: Any, name: str) -> Callable[[], Path]:
        def shoot() -> Path:
            widget.repaint()
            app.processEvents()
            target = directory / name
            widget.grab().save(str(target))
            print(target.name, target.stat().st_size)
            return target

        return shoot

    shell = window.shell
    jobs = getattr(shell, "jobs", None)
    jobs_dock = getattr(shell, "jobs_dock", None)

    # 1) The jobs centre with nothing in it. Taken before any job is started,
    #    because the centre keeps a finished job in its list: the only way it is
    #    empty is before the first one (DF-295).
    if jobs is not None:
        if jobs_dock is not None:
            jobs_dock.setVisible(True)
            jobs_dock.raise_()

        def _centre_is_empty() -> bool:
            return (
                jobs.isVisible()
                and not jobs.rows
                and jobs.empty.isVisible()
                and jobs.cancel_button.isEnabled() is False
            )

        path = _capture_state(
            app,
            "jobs-centre-empty",
            condition=_centre_is_empty,
            grab=grab(jobs, "state-jobs-centre.png"),
            states=states,
        )
        if path is not None:
            written.append(path)
        path = _capture_state(
            app,
            "jobs-centre-window",
            condition=_centre_is_empty,
            grab=grab(window, "state-jobs-centre-window.png"),
            states=states,
        )
        if path is not None:
            written.append(path)
        if jobs_dock is not None:
            jobs_dock.setVisible(False)
            _pump(app)

    # 2) The analysis screen after a real import: the same call the
    #    «جرّب بيانات نموذجية» button makes, then the tab a person would open.
    #    The state is over when the loader has stopped *and* the grid holds rows.
    samples = sample_payloads()

    #: عدد الصفوف اللي كانت على الشاشة قبل الاستيراد. الرقم ده لوحده مش دليل:
    #: النافذة بتفتح على إطار تجريبي فيه صفوف، فالشرط لازم يكون إن الاستيراد
    #: نفسه كتب حقائقه (`load_state["facts"]`) والخيط خلص والجدول فيه صفوف.
    rows_before = shell._grid_model().rowCount() if shell._grid_model() is not None else 0  # noqa: SLF001

    def _import_finished() -> bool:
        running = shell.loader.is_running() if getattr(shell, "loader", None) is not None else False
        facts = (getattr(shell, "load_state", {}) or {}).get("facts") or {}
        model = shell._grid_model()  # noqa: SLF001 - the grid the screen draws
        rows = model.rowCount() if model is not None else 0
        imported = isinstance(facts, dict) and int(facts.get("rows") or 0) > 0
        return not running and imported and rows > 0 and rows != rows_before

    def _show_analysis() -> bool:
        """Put the analysis tab in front, and say whether it is there now.

        The import itself opens the data tab when it finishes, so asking for the
        analysis tab before the import would be undone by the import: the image
        named «after the import» was the data tab, byte for byte (DF-295).
        """
        index = _tab_index(window, t("shell.nav.analysis"))
        if index < 0:
            return False
        if window.tabs.currentIndex() != index:
            window.tabs.setCurrentIndex(index)
            return False
        return True

    if samples:
        shell._on_sample_chosen(samples[0]["id"])  # noqa: SLF001 - the button's own call

        def _analysis_is_up() -> bool:
            return _import_finished() and _show_analysis()

        path = _capture_state(
            app,
            "analysis-after-import",
            condition=_analysis_is_up,
            grab=grab(window, "state-analysis-after-import.png"),
            states=states,
        )
        if path is not None:
            written.append(path)

    # 2b) The tabs that hold tables, inputs and lists, with a real file in them.
    #     An empty tab photographs the same nothing on every run; the screens
    #     where a wrong layout shows are the populated ones (rule of 2026-12-28).
    populated = (
        ("البيانات", "data"),
        ("التحليل", "analysis"),
        ("فحص", "quality"),
        ("الضريب", "tax"),
        ("البنك", "bank"),
        ("المحر", "engines"),
    )
    if samples and _import_finished():
        for keyword, slug in populated:
            index = _tab_index_containing(window, keyword)
            if index < 0:
                states.append(State(f"tab-{slug}", False, 0.0, f"تاب فيه «{keyword}» مش موجود"))
                print(f"::warning title=screenshot state::tab-{slug} التاب اللي فيه «{keyword}» مش موجود — مفيش صورة")
                continue
            window.tabs.setCurrentIndex(index)
            _pump(app)

            def _shoot(index: int = index, slug: str = slug) -> Path:
                window.tabs.setCurrentIndex(index)
                app.processEvents()
                return grab(window, f"state-tab-{slug}.png")()

            path = _capture_state(
                app,
                f"tab-{slug}",
                condition=lambda index=index: window.tabs.currentIndex() == index,
                grab=_shoot,
                states=states,
                timeout=30.0,
            )
            if path is not None:
                written.append(path)

    # 3) The line a refused file leaves on the screen. It lands in the
    #    notification panel, which shares a dock with the review queue, so the
    #    panel is raised first and the state is over when the list holds the line.
    notes = getattr(shell, "notifications", None)
    if notes is not None:
        line = t("shell.controller.open_cancelled", name="فاتورة-مقفولة.pdf")
        shell.notify(line, "warning")
        notes_dock = _dock_for(window, notes)
        if notes_dock is not None:
            notes_dock.setVisible(True)
            notes_dock.raise_()

        def _refusal_is_shown() -> bool:
            dock_visible = notes_dock is None or notes_dock.isVisible()
            return dock_visible and notes.isVisible() and notes.list.count() >= 1

        path = _capture_state(
            app,
            "refused-file",
            condition=_refusal_is_shown,
            grab=grab(notes, "state-refused-file.png"),
            states=states,
        )
        if path is not None:
            written.append(path)
        path = _capture_state(
            app,
            "refused-file-window",
            condition=_refusal_is_shown,
            grab=grab(window, "state-refused-file-window.png"),
            states=states,
        )
        if path is not None:
            written.append(path)

    # 4) The password dialog, grabbed while it is up and then closed. The dialog
    #    runs its own event loop, so the shutter is a timer inside that loop: it
    #    keeps asking until Qt reports the modal widget, and gives up loudly if
    #    one never appears (DF-295 — no timer is trusted to mean «it is up now»).
    password_target = directory / "state-password-dialog.png"
    password_deadline = time.monotonic() + 60.0
    password_started = time.monotonic()
    password_path: list[Path] = []

    def _shoot_the_dialog() -> None:
        dialog = QApplication.activeModalWidget()
        if dialog is None:
            if time.monotonic() < password_deadline:
                QTimer.singleShot(50, _shoot_the_dialog)
                return
            states.append(State("password-dialog", False, 60.0, "الحوار ما ظهرش — مفيش صورة"))
            print("::warning title=screenshot state::password-dialog لم يظهر بعد ٦٠ ثانية — لم تُكتب صورة")
            return
        waited = time.monotonic() - password_started
        dialog.repaint()
        app.processEvents()
        dialog.grab().save(str(password_target))
        print(password_target.name, password_target.stat().st_size)
        states.append(State("password-dialog", True, waited, f"استنى {waited:.1f} ثانية لحد ما الحوار ظهر"))
        password_path.append(password_target)
        dialog.close()

    QTimer.singleShot(0, _shoot_the_dialog)
    shell.ask_for_password_here("فاتورة-مقفولة.pdf")
    written.extend(password_path)

    _write_manifest(states, directory)
    window.close()
    return written


if __name__ == "__main__":
    where = Path(sys.argv[1] if len(sys.argv) > 1 else "/downloads/screens")
    for path in capture(where):
        print(path, path.stat().st_size)
