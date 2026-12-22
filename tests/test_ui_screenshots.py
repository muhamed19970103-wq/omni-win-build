"""The shell's screens can be captured, and what is captured is a real grab."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from scripts.capture_shell import THEMES, _model, capture, capture_report

from omni.samples import open_demo_project
from omni.samples import payloads as sample_payloads
from omni.templates import as_payload as template_payloads
from omni.ui.app import create_app, main_window


@pytest.mark.slow
def test_every_theme_yields_five_readable_screens(tmp_path: Path) -> None:
    # خمس شاشات لكل ثيم بعد ما اتضافت لوحة المعلومات وقايمة «كل التابات»
    # وسطر الإشعارات للقطات (كانوا ٣: الرئيسية والقايمة والتبويبات).
    written = capture(tmp_path)
    # 4 مش 5 (2026-12-22): لقطة «كل التابات» اتشالت مع الزرار نفسه — محمد
    # قال «مفيش تاب اسمها كده في البرنامج أصلا»، فالقايمة خرجت من المنتج.
    assert len(written) == 4 * len(THEMES)
    for path in written:
        assert path.is_file()
        assert path.stat().st_size > 1_000, f"{path.name} is too small to be a screen"
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


@pytest.mark.slow
def test_every_screen_is_drawn_right_to_left(tmp_path: Path) -> None:
    """P19-15: a grab that says nothing about its direction can be LTR and still pass.

    The images are the evidence, so the direction each one was drawn in is asserted
    here rather than assumed from the file being a PNG.
    """
    written = capture_report(tmp_path)
    assert written
    wrong = [(path.name, direction) for path, direction in written if direction != "rtl"]
    assert not wrong, f"screens drawn left-to-right: {wrong}"


@pytest.mark.slow
def test_the_grab_follows_the_direction_it_was_drawn_in(tmp_path: Path) -> None:
    """Negative control: forcing the window to LTR changes the pixels.

    Without this, the assertion above would pass on a grab that ignores direction
    altogether, and the test would prove nothing about what the user sees.
    """
    create_app([])
    demo = open_demo_project(str(tmp_path / "demo"), "ledger-sample")
    window = main_window(
        _model(),
        dataset_label="دفتر أستاذ تجريبي",
        theme_name=THEMES[0],
        templates=template_payloads(),
        samples=sample_payloads(),
        demo=demo,
    )
    window.resize(1440, 900)
    window.show()
    window.repaint()
    as_drawn = tmp_path / "as-drawn.png"
    window.grab().save(str(as_drawn))
    assert window.layoutDirection() == Qt.LayoutDirection.RightToLeft

    window.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
    window.repaint()
    forced = tmp_path / "forced-ltr.png"
    window.grab().save(str(forced))
    window.close()

    assert as_drawn.read_bytes() != forced.read_bytes(), (
        "the grab is identical in both directions, so it does not show the direction"
    )
