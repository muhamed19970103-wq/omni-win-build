"""Capture the shell as images: three themes, the screens a person is shown.

Run with ``python scripts/capture_shell.py <output-dir>``. Every image is a real
grab of a real widget, taken offscreen, so what a screenshot shows is what the
application draws and not a mock-up of it.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any

import duckdb
import pandas as pd
from PySide6.QtCore import Qt

from omni.samples import open_demo_project
from omni.samples import payloads as sample_payloads
from omni.templates import as_payload as template_payloads
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

#: The three modes the screens can draw. The high-contrast stylesheet exists
#: (`omnianalyzer-b-high_contrast.qss`) and the title fix of 1 January 2027 made it
#: readable, so it is captured like the other two (DF-120).
THEMES = ("light", "dark", "high_contrast")


def _model() -> DuckTableModel:
    frame = pd.DataFrame(
        {
            "الشهر": ["يناير", "فبراير", "مارس"],
            "الحساب": ["حساب 101", "حساب 102", "حساب 103"],
            "المبلغ": [12000.0, 84500.5, -3200.0],
            "المستند": ["INV-1001", "INV-1002", "INV-1003"],
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


def _direction(widget: object) -> str:
    """The layout direction a widget actually drew in, as a word a test can read."""
    reading = widget.layoutDirection()  # type: ignore[attr-defined]
    return "rtl" if reading == Qt.LayoutDirection.RightToLeft else "ltr"


def capture(out: Path) -> list[Path]:
    """Grab the shell's screens in every theme and return what was written."""
    return [path for path, _ in capture_report(out)]


def capture_report(out: Path) -> list[tuple[Path, str]]:
    """The same screens, each with the layout direction it was drawn in.

    P19-15: the images alone cannot say they are right-to-left, so a test that only
    checks the files exist would pass while the direction line was gone. This reports
    the direction each grab was taken in, and the caller asserts it.
    """
    out.mkdir(parents=True, exist_ok=True)
    create_app([])
    written: list[tuple[Path, str]] = []
    demo = open_demo_project(tempfile.mkdtemp(prefix="omni-shots-"), "ledger-sample")
    for theme in THEMES:
        window = main_window(
            _model(),
            dataset_label="دفتر أستاذ تجريبي",
            theme_name=theme,
            templates=template_payloads(),
            samples=sample_payloads(),
            demo=demo,
        )
        window.resize(1440, 900)
        window.show()
        window.repaint()
        target = out / f"shell-home-{theme}.png"
        window.grab().save(str(target))
        written.append((target, _direction(window)))
        if window.shell is not None:
            palette = window.shell.open_palette()
            palette.repaint()
            target = out / f"shell-palette-{theme}.png"
            palette.grab().save(str(target))
            written.append((target, _direction(palette)))
            _capture_dashboard(window, out, theme, written)
            window.shell.notify("انتهى استيراد: src • 36 صفًا", tone="success")
            if window.shell.notifications is not None:
                window.shell.notifications.repaint()
                target = out / f"shell-notifications-{theme}.png"
                window.shell.notifications.grab().save(str(target))
                written.append((target, _direction(window.shell.notifications)))
        window.close()
    return written


def _capture_dashboard(window: Any, out: Path, theme: str, written: list[tuple[Path, str]]) -> None:
    """لوحة المعلومات بلقطتها: الحقول الثلاثة، الكروت، والرسم.

    الشاشة دي كانت بلا أي حماية بصرية، وكل تعديل في صف الحقول أو طيّ الكتالوج
    كان بيمرّ من غير ما حد يشوفه. البيانات ثابتة من `_model` فالصورة قابلة
    للمقارنة على أي جهاز.
    """
    shell = window.shell
    if shell is None or getattr(shell, "dashboard", None) is None:
        return
    shell.show_tab(shell.dashboard)
    window.repaint()
    for _ in range(6):
        window.repaint()
    target = out / f"shell-dashboard-{theme}.png"
    window.grab().save(str(target))
    written.append((target, _direction(window)))


if __name__ == "__main__":
    directory = Path(sys.argv[1] if len(sys.argv) > 1 else "/downloads/13b9")
    for path in capture(directory):
        print(path, path.stat().st_size)
