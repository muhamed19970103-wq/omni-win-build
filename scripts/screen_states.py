"""The states around the tabs: after an import, the jobs centre, a refusal, a password.

Run with ``python scripts/screen_states.py <output-dir>``.

``screens_all.py`` gives one image per tab. Those images show a window that has
just opened, and most of what a person actually meets happens after that: the
analysis screen once data is in, the jobs centre while something runs, the line
that tells them a file was refused, and the dialog that asks for a password.
This script drives the same entry points a click reaches — ``Shell.notify`` and
``Shell.ask_for_password_here`` — and grabs what the window draws, so the image
is the application, not a drawing of it.

Every image is a real ``grab()``. Nothing here changes the product.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import duckdb
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from ui_screens import sample_frame, sample_graph

from omni.branding.catalog import t
from omni.samples import open_demo_project
from omni.samples import payloads as sample_payloads
from omni.templates import as_payload as template_payloads
from omni.ui.app import apply_theme, create_app, main_window
from omni.ui.grid import DuckTableModel


def _model(frame: object) -> DuckTableModel:
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


def _grab(widget: object, target: Path) -> Path:
    widget.repaint()
    QApplication.processEvents()
    widget.grab().save(str(target))
    print(target.name, target.stat().st_size)
    return target


def _tab_index(window: object, title: str) -> int:
    for index in range(window.tabs.count()):
        if window.tabs.tabText(index) == title:
            return index
    return -1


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
    app.processEvents()

    written: list[Path] = []

    # 1) The analysis screen after a real import: the same call the
    #    «جرّب بيانات نموذجية» button makes, then the tab a person would open.
    samples = sample_payloads()
    if samples:
        window.shell._on_sample_chosen(samples[0]["id"])  # noqa: SLF001 - the button's own call
        app.processEvents()
    analysis = _tab_index(window, "التحليل")
    if analysis >= 0:
        window.tabs.setCurrentIndex(analysis)
        app.processEvents()
        written.append(_grab(window, directory / "state-analysis-after-import.png"))

    # 2) The jobs centre itself. The whole window is grabbed as well, so the
    #    image shows where the centre sits and not only what it says.
    jobs = getattr(window.shell, "jobs", None)
    dock = getattr(window.shell, "jobs_dock", None)
    if dock is not None:
        dock.setVisible(True)
        dock.raise_()
        app.processEvents()
        written.append(_grab(window, directory / "state-jobs-centre-window.png"))
    if jobs is not None:
        written.append(_grab(jobs, directory / "state-jobs-centre.png"))

    # 3) The line a refused file leaves on the screen.
    window.shell.notify(t("shell.controller.open_cancelled", name="فاتورة-مقفولة.pdf"), "warning")
    app.processEvents()
    notes = getattr(window.shell, "notifications", None)
    if notes is not None:
        # The notice lives in its own popup, so the window's grab does not carry
        # it. It is laid out on show, and grabbing it before that clips the line.
        notes.show()
        notes.adjustSize()
        app.processEvents()
        # The notice is its own popup. On Windows the runner has a desktop, so the
        # whole screen is grabbed and the notice is caught where it lands; offscreen
        # there is no screen to grab, so the widget itself is grabbed and its
        # geometry may not be final — the Windows image is the one to read.
        screen = app.primaryScreen()
        shot = None
        if sys.platform.startswith("win") and screen is not None:
            shot = screen.grabWindow(0)
        if shot is not None and not shot.isNull():
            shot.save(str(directory / "state-refused-file.png"))
            print("state-refused-file.png", (directory / "state-refused-file.png").stat().st_size)
            written.append(directory / "state-refused-file.png")
        else:
            written.append(_grab(notes, directory / "state-refused-file.png"))
    written.append(_grab(window, directory / "state-refused-file-window.png"))

    # 4) The password dialog, grabbed while it is up and then closed.
    def _shoot_the_dialog() -> None:
        dialog = QApplication.activeModalWidget()
        if dialog is None:
            print("no modal dialog appeared; the password state is missing")
            return
        written.append(_grab(dialog, directory / "state-password-dialog.png"))
        dialog.close()

    QTimer.singleShot(400, _shoot_the_dialog)
    window.shell.ask_for_password_here("فاتورة-مقفولة.pdf")
    app.processEvents()

    window.close()
    return written


if __name__ == "__main__":
    where = Path(sys.argv[1] if len(sys.argv) > 1 else "/downloads/screens")
    for path in capture(where):
        print(path, path.stat().st_size)
