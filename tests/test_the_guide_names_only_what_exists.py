"""The user guide may only name tabs and shortcuts the program actually has.

The guide said five ribbon tabs while the window had fifteen screens, and a
guide that names a door that is not there is worse than no guide.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import duckdb
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
GUIDE = (ROOT / "docs" / "user" / "guide-ar.md").read_text(encoding="utf-8")
UI_SOURCES = "\n".join(
    path.read_text(encoding="utf-8") for path in (ROOT / "src" / "omni" / "ui").rglob("*.py")
)


def _guide_tabs() -> list[str]:
    for line in GUIDE.splitlines():
        if line.startswith("| **تبويبات الشاشات**"):
            cell = line.split("|")[-2]
            return [part.strip() for part in cell.split("·") if part.strip()]
    raise AssertionError("the guide has no row listing the screen tabs")


def _guide_shortcuts() -> set[str]:
    found: set[str] = set()
    for line in GUIDE.splitlines():
        if not line.startswith("| `"):
            continue
        for code in re.findall(r"`([^`]+)`", line):
            found.update(part.strip() for part in code.split("/") if part.strip())
    return found


def _registered_shortcuts() -> set[str]:
    """Every shortcut the application binds, including Qt's standard keys."""
    codes = set(re.findall(r'QKeySequence\("([^"]+)"\)', UI_SOURCES))
    for name in re.findall(r"QKeySequence\.StandardKey\.(\w+)", UI_SOURCES):
        try:
            from PySide6.QtGui import QKeySequence  # noqa: PLC0415 - يحتاج Qt

            codes.add(QKeySequence(getattr(QKeySequence.StandardKey, name)).toString())
        except Exception:  # noqa: BLE001 - مفتاح مش معروف على المنصة دي
            continue
    return codes


@pytest.fixture
def app():
    from omni.ui.app import create_app  # noqa: PLC0415 - يحتاج Qt

    yield create_app([])


def test_every_tab_the_guide_names_exists_in_the_window(app) -> None:
    # النافذة اللي البرنامج بيبنيها فعلًا (بالقوالب والعينات)، مش نافذة فاضية:
    # العدّاد بيفرق ١٥ و١٧ حسب اللي النافذة اتبنت بيه، والدليل لازم يوصف
    # اللي محمد بيشوفه.
    from omni.desktop import build_window  # noqa: PLC0415 - يحتاج Qt

    _app, window, _facts = build_window(["--demo", "--check"])
    try:
        order = [window.tabs.tabText(index) for index in range(window.tabs.count())]
        # الترتيب نفسه جزء من المطابقة: الدليل اللي بيسمّي التابات بترتيب
        # مختلف بيخلي اللي بيقراه يدوّر في مكان غلط.
        assert _guide_tabs() == order, (
            f"the guide lists the tabs in another order: guide={_guide_tabs()} window={order}"
        )
        real = set(order)
        named = set(_guide_tabs())
        missing = named - real
        assert not missing, f"the guide names tabs the window does not have: {sorted(missing)}"
        unnamed = real - named
        assert not unnamed, f"the window has screens the guide never mentions: {sorted(unnamed)}"
    finally:
        window.close()


def test_every_shortcut_the_guide_names_is_registered() -> None:
    real = _registered_shortcuts()
    named = {code for code in _guide_shortcuts() if "+" in code or code == "F1"}
    missing = named - real
    assert not missing, f"the guide names shortcuts nothing registers: {sorted(missing)}"
