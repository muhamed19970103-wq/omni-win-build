"""Click the enabled controls of each OmniAnalyzer tab in a separate process.

CI uses generated data. --file can use a local file for a private smoke test.
A native crash, timeout, exception or unresponsive control fails the gate.
A control listed in _RESULT_CONTAINERS must also leave its result container
visible with a height above zero: a click that only rewrites the status bar is
not proof the result reached the screen.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import duckdb
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QDialog,
    QFileDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QRadioButton,
    QToolButton,
    QWidget,
)
from shiboken6 import isValid

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

_MARK = "SWEEP "
_TIMEOUT = 90

# الضغطة اللي بتغيّر سطر الحالة بس مش دليل إن النتيجة ظاهرة: لوحة «نتائج تقييم
# القواعد» فضلت مقفولة في 0.1.37 وسطر الحصيلة اتغيّر، والجوب عدّى أخضر. كل عنصر
# هنا بيقول: الضغط على الزرار ده (بالـobjectName) لازم يسيب الحاوية دي ظاهرة
# وارتفاعها > ٠. بتتوسّع مع كل لوحة نتايج جديدة.
#
# فاضية عن قصد في 0.1.38: اللوحة الوحيدة اللي كانت هنا (`RulesCheckRun` →
# `rulesHost`) اتشالت من الشاشة لأن مفيش حاجة تغذّيها (DF-21). أول لوحة نتايج
# حقيقية ترجع، اسمها بيتحط هنا، والاختبار بيفرض إن كل اسم هنا موجود فعلًا.
_RESULT_CONTAINERS: dict[str, str] = {}


def _report(*cells: str) -> None:
    print(_MARK + json.dumps(cells, ensure_ascii=True), flush=True)


def _pump() -> None:
    for _ in range(4):
        QApplication.processEvents()


def _snapshot(window: Any) -> tuple[Any, ...]:
    """Record screen state, without including focus, hover or timers."""
    page = window.tabs.currentWidget()
    labels = tuple((label.text(), label.isVisible()) for label in page.findChildren(QLabel))
    edits = tuple((edit.text(), edit.isVisible()) for edit in page.findChildren(QLineEdit))
    buttons = tuple(
        (button.text(), button.isEnabled(), button.isVisible(), button.isChecked())
        for button in page.findChildren(QAbstractButton)
    )
    image = window.grab().toImage().scaled(440, 300)
    return (
        window.tabs.currentIndex(),
        window.tabs.count(),
        window.statusBar().currentMessage(),
        labels,
        edits,
        buttons,
        bytes(image.constBits()),
    )


def _click(window: Any, button: QAbstractButton, errors: list[str], notices: list[str]) -> str:
    """Close one real modal, or let the native file picker return Cancel."""
    dialogs: list[str] = []

    def cancel_picker(*_args: Any, **_kwargs: Any) -> tuple[str, str]:
        dialogs.append("file picker")
        return "", ""

    def close_dialog() -> None:
        widget = QApplication.activeModalWidget() or QApplication.activePopupWidget()
        if isinstance(widget, QDialog):
            dialogs.append(type(widget).__name__)
            widget.reject()
        elif isinstance(widget, QMenu):
            dialogs.append("menu")
            widget.close()

    errors.clear()
    notices.clear()
    before = _snapshot(window)
    already_selected = isinstance(button, QRadioButton) and button.isChecked()
    timer = QTimer()
    timer.timeout.connect(close_dialog)
    timer.start(20)
    try:
        with (
            patch.object(QFileDialog, "getOpenFileName", cancel_picker),
            patch.object(
                QFileDialog, "getOpenFileNames", lambda *_a, **_k: ([], cancel_picker()[1])
            ),
            patch.object(QFileDialog, "getSaveFileName", cancel_picker),
            patch.object(QFileDialog, "getExistingDirectory", lambda *_a, **_k: cancel_picker()[0]),
        ):
            button.click()
            deadline = time.monotonic() + 0.25
            while time.monotonic() < deadline and not (dialogs or notices or errors):
                _pump()
                time.sleep(0.01)
    finally:
        timer.stop()
    if dialogs:
        return ", ".join(dialogs)
    if notices:
        return "notice"
    if _snapshot(window) != before:
        return "screen changed"
    if already_selected and isValid(button) and button.isChecked():
        return "already-selected radio option stayed selected"
    return "no visible response"


def _container_state(page: Any, object_name: str) -> tuple[bool, int] | None:
    """Is the named container on screen, and how tall is it right now."""
    for widget in page.findChildren(QWidget):
        if widget.objectName() == object_name:
            return widget.isVisibleTo(page), widget.height()
    return None


def _assert_result_container(
    page: Any, button: QAbstractButton, errors: list[str]
) -> str:
    """A declared result container must be visible with height after the click."""
    object_name = _RESULT_CONTAINERS.get(button.objectName())
    if not object_name:
        return ""
    state = _container_state(page, object_name)
    if state is None:
        errors.append(f"{object_name} not found on the page")
        return f"missing:{object_name}"
    visible, height = state
    if not visible or height <= 0:
        errors.append(f"{object_name} stayed hidden after the click ({height}px)")
        return f"hidden:{object_name}:{height}px"
    return f"shown:{object_name}:{height}px"


def _child(index: int, source: Path) -> int:
    """Run one tab. Emit each result before doing the next potentially modal click."""
    app = create_app([])
    connection = duckdb.connect()
    connection.execute("CREATE TABLE seed (amount DOUBLE)")
    window = main_window(DuckTableModel(connection, "seed"), dataset_label="Sweep")
    window.resize(1440, 950)
    window.load_path(source)
    window.show()
    _pump()
    if index == -1:
        for tab in range(window.tabs.count()):
            _report("TAB", str(tab), window.tabs.tabText(tab))
        window.close()
        return 0

    errors: list[str] = []
    notices: list[str] = []
    sys.excepthook = lambda typ, _exc, _tb: errors.append(typ.__name__)
    push = window.shell.notifications.push

    def notice(text: str, tone: str = "info") -> None:
        notices.append(text)
        push(text, tone)

    window.shell.notifications.push = notice
    window.tabs.setCurrentIndex(index)
    _pump()
    tab = window.tabs.tabText(index)
    page = window.tabs.widget(index)
    buttons = [button for button in page.findChildren(QAbstractButton) if button.isVisibleTo(page)]
    for button in buttons:
        window.tabs.setCurrentIndex(index)
        _pump()
        if not isValid(button) or not (button.isVisibleTo(page) and button.isEnabled()):
            continue
        if button.objectName().startswith("qt_"):
            # Qt generates these internal widgets for scrollable views.
            # The sweep checks product controls, not the toolkit internals.
            continue
        name = button.text() or button.accessibleName() or button.toolTip() or button.objectName()
        if not name and isinstance(button, QToolButton):
            name = str(button.arrowType())
        name = name or type(button).__name__
        _report("START", tab, name)
        effect = _click(window, button, errors, notices)
        check = _assert_result_container(page, button, errors)
        if check:
            effect = f"{effect}; {check}" if effect else check
        outcome = "FAIL" if errors or effect == "no visible response" else "PASS"
        _report(outcome, tab, name, effect, "; ".join(errors))
    window.close()
    _pump()
    app.quit()
    return 0


def _run(index: int, source: Path, cwd: Path) -> tuple[int, list[list[str]]]:
    """Timeouts and crashes fail this tab without preventing other tabs' checks."""
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--child",
        str(index),
        "--file",
        str(source),
    ]
    try:
        child = subprocess.run(command, cwd=cwd, capture_output=True, timeout=_TIMEOUT, check=False)
        code, output = child.returncode, child.stdout
    except subprocess.TimeoutExpired as expired:
        code, output = 124, expired.stdout or b""
    records = [
        json.loads(line[len(_MARK) :])
        for line in output.decode("utf-8", "replace").splitlines()
        if line.startswith(_MARK)
    ]
    return code, records


def _sweep(source: Path | None, only_tab: int | None) -> int:
    with tempfile.TemporaryDirectory(prefix="omni-button-sweep-") as directory:
        cwd = Path(directory)
        if source is None:
            source = cwd / "fixture.csv"
            source.write_text(
                "تاريخ,مبلغ,وصف\n2026-01-03,1500,إيداع\n2026-01-04,-220.5,سحب\n"
                "2026-01-05,75.25,رسوم\n",
                encoding="utf-8-sig",
            )
        code, tabs = _run(-1, source, cwd)
        if code or not tabs:
            print(f"FAIL | tab discovery | process exit {code}")
            return 1
        passed = failed = 0
        print("Tab | Button | Result | Effect | Exception", flush=True)
        for _, index, name in tabs:
            if only_tab is not None and int(index) != only_tab:
                continue
            code, records = _run(int(index), source, cwd)
            last = "setup or cleanup"
            outcomes = 0
            for state, tab, button, *detail in records:
                if state == "START":
                    last = button
                    continue
                print(" | ".join([tab, button, state, *detail]), flush=True)
                outcomes += 1
                passed += state == "PASS"
                failed += state == "FAIL"
            if code:
                failed += 1
                print(f"{name} | {last} | FAIL | process exit {code}", flush=True)
            elif not outcomes:
                print(f"{name} | | NO ENABLED CONTROLS | initial state", flush=True)
        print(f"{passed} passed, {failed} failed")
        return int(bool(failed) or not passed)


def main() -> int:
    """Run the gate or the subprocess for a single tab."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path)
    parser.add_argument("--tab", type=int)
    parser.add_argument("--child", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    source = args.file.resolve(strict=True) if args.file else None
    if args.child is not None:
        if source is None:
            parser.error("--child requires --file")
        return _child(args.child, source)
    return _sweep(source, args.tab)


if __name__ == "__main__":
    sys.exit(main())
