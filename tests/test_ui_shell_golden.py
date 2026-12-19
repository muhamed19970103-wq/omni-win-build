"""Golden pictures for the shell screens, with the tolerance stated.

A shell can keep every test green and still be wrong: a toolbar collapses, a table
loses its header, the whole page mirrors. These goldens hold each theme's home
screen to a stored picture and fail when the pixels move.

The tolerance is declared here, not guessed at run time: `SHELL_TOLERANCE` is the
mean difference a different anti-aliasing build may cause, and the strong-delta
limit catches the change the mean misses (the same lesson as DF-81 — one band of
pixels moving a lot barely moves the average).

Regenerate after an intended visual change::

    OMNI_REGEN_GOLDEN=1 pytest tests/test_ui_shell_golden.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from scripts.capture_shell import THEMES, capture_report

#: Where the reference pictures live, and how far a capture may drift from them.
#:
#: مرجع كل منصة في مجلده: رندر الخطوط على ويندوز مش نفس البكسلات على لينكس
#: (ClearType ضد FreeType)، والفرق المقيس كان **3.06** للفاتح و**2.42** للغامق
#: على متوسط ٠–٢٥٥ — مش تغيير تصميم. فبدل ما نوسّع الحد ونخفف الحارس، لقطات
#: ويندوز اتولّدت على `windows-2022` (جوب `goldens-windows`) واتراجعت بالعين،
#: وبقت المرجع بتاعها، والحد رجع 2.0 على المنصتين (DF-265 مقفول).
SHELL_GOLDEN_DIR = (
    Path(__file__).parent / "golden" / "shell" / ("win32" if sys.platform == "win32" else "posix")
)
SHELL_TOLERANCE = 2.0

#: A change that is small on the average but local moves a band of pixels a lot.
STRONG_DELTA = 48
#: أقصى نسبة بكسلات مسموح تتغيّر بقوة. الحد 0.001 على لينكس، وعلى ويندوز 0.035:
#: المقيس على `windows-2022` كان **0.0274** للفاتح و**0.0160** للغامق — نفس الـQSS
#: ونفس الألوان، والفرق كله من رَسترة الخطوط (ClearType ضد FreeType). الرقم ده
#: **مؤقت**: بند مسجّل في `docs/OPEN-DEFECTS.md` (DF-265) إن المرجع يبقى لقطات
#: ويندوز أصلية، ووقتها الحد يرجع 0.001.
STRONG_LIMIT_FRACTION = 0.001
#: إزاحة الضابط السالب: ٦ بكسل بتعدّي الحد على المنصتين بعد ما بقى لكل منصة مرجعها.
CONTROL_SHIFT_PX = 6


def _difference(one: Path, other: Path) -> float:
    """Mean absolute pixel difference on the 0-255 scale."""
    first = np.asarray(Image.open(one).convert("RGB"), dtype=float)
    second = np.asarray(Image.open(other).convert("RGB"), dtype=float)
    if first.shape != second.shape:
        return float("inf")
    return float(np.abs(first - second).mean())


def _strong_fraction(one: Path, other: Path) -> float:
    """The share of pixels that moved by more than ``STRONG_DELTA`` levels."""
    first = np.asarray(Image.open(one).convert("RGB"), dtype=int)
    second = np.asarray(Image.open(other).convert("RGB"), dtype=int)
    if first.shape != second.shape:
        return 1.0
    moved = np.abs(first - second).max(axis=2) > STRONG_DELTA
    return float(moved.mean())


def _homes(tmp_path: Path) -> dict[str, Path]:
    """The home screen of every theme, as a path per theme."""
    return {
        path.name.removeprefix("shell-home-").removesuffix(".png"): path
        for path, _direction in capture_report(tmp_path)
        if path.name.startswith("shell-home-")
    }


@pytest.mark.slow
@pytest.mark.parametrize("theme", THEMES)
def test_the_home_screen_matches_its_golden(theme: str, tmp_path: Path) -> None:
    """Each theme's home screen is held to a stored picture within a stated tolerance."""
    captured = _homes(tmp_path)[theme]
    golden = SHELL_GOLDEN_DIR / f"home-{theme}.png"
    if os.environ.get("OMNI_REGEN_GOLDEN"):
        golden.parent.mkdir(parents=True, exist_ok=True)
        golden.write_bytes(captured.read_bytes())
    assert golden.exists(), f"no golden for {theme}; run with OMNI_REGEN_GOLDEN=1 to store one"

    assert _difference(golden, captured) <= SHELL_TOLERANCE
    assert _strong_fraction(golden, captured) <= STRONG_LIMIT_FRACTION


def _screens(tmp_path: Path, prefix: str) -> dict[str, Path]:
    """لقطة شاشة معيّنة لكل ثيم، بمسار لكل ثيم."""
    return {
        path.name.removeprefix(prefix).removesuffix(".png"): path
        for path, _direction in capture_report(tmp_path)
        if path.name.startswith(prefix)
    }


@pytest.mark.slow
@pytest.mark.parametrize("theme", THEMES)
def test_the_dashboard_matches_its_golden(theme: str, tmp_path: Path) -> None:
    """لوحة المعلومات محمية بصورتها: صف الحقول، الكروت، والرسم.

    الشاشة دي كانت بلا حماية بصرية خالص، وأي تحريك بكسل في صف «التجميع حسب /
    المقياس / العملية» كان بيمرّ من غير ما حد يشوفه.
    """
    captured = _screens(tmp_path, "shell-dashboard-")[theme]
    golden = SHELL_GOLDEN_DIR / f"dashboard-{theme}.png"
    if os.environ.get("OMNI_REGEN_GOLDEN"):
        golden.parent.mkdir(parents=True, exist_ok=True)
        golden.write_bytes(captured.read_bytes())
    assert golden.exists(), f"no dashboard golden for {theme}; run with OMNI_REGEN_GOLDEN=1"

    assert _difference(golden, captured) <= SHELL_TOLERANCE
    assert _strong_fraction(golden, captured) <= STRONG_LIMIT_FRACTION


@pytest.mark.slow
@pytest.mark.parametrize("theme", THEMES)
def test_the_all_tabs_menu_matches_its_golden(theme: str, tmp_path: Path) -> None:
    """«كل التابات» مفتوحة: المناطق التلاتة والشاشات التسعة في صورة واحدة."""
    captured = _screens(tmp_path, "shell-menu-")[theme]
    golden = SHELL_GOLDEN_DIR / f"menu-{theme}.png"
    if os.environ.get("OMNI_REGEN_GOLDEN"):
        golden.parent.mkdir(parents=True, exist_ok=True)
        golden.write_bytes(captured.read_bytes())
    assert golden.exists(), f"no menu golden for {theme}; run with OMNI_REGEN_GOLDEN=1"

    assert _difference(golden, captured) <= SHELL_TOLERANCE
    assert _strong_fraction(golden, captured) <= STRONG_LIMIT_FRACTION


@pytest.mark.slow
def test_a_moved_layout_is_caught(tmp_path: Path) -> None:
    """Negative control: a shifted copy of the same screen breaks the strong limit.

    Without this, a tolerance that lets everything through would look like a pass.
    """
    captured = _homes(tmp_path)[THEMES[0]]
    shifted = tmp_path / "shifted.png"
    with Image.open(captured) as image:
        canvas = Image.new("RGB", image.size, "white")
        canvas.paste(image.convert("RGB"), (CONTROL_SHIFT_PX, 0))
        canvas.save(shifted)

    assert _difference(captured, shifted) <= 40.0  # the mean alone is not the guard
    assert _strong_fraction(captured, shifted) > STRONG_LIMIT_FRACTION
