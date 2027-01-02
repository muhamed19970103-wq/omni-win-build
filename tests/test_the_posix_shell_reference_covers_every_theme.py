"""مرجع الشل على لينكس لازم يغطي كل ثيم بيتم تصويره.

`scripts/capture_shell.py` بيصوّر تلات ثيمات، و`test_ui_shell_golden.py` بيلف
عليهم كلهم. مرجع `posix` فيه أربع صور بس (فاتح وغامق × شاشتين)، فالتست بيسقط
على لينكس بـ«no golden for high_contrast» قبل ما يقارن أي بكسل. البند مسجّل
DF-318، وده التست اللي بيفتح عليه — **xfail لحد ما المرجع يتولّد على رنر لينكس**
زي ما لقطات win32 اتولّدت على `windows-2022`.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.capture_shell import THEMES

POSIX_GOLDENS = Path(__file__).parent / "golden" / "shell" / "posix"


@pytest.mark.xfail(reason="DF-318: مرجع posix مالوش لقطة high_contrast", strict=False)
def test_every_theme_has_a_posix_home_and_dashboard_reference() -> None:
    missing = [
        f"{screen}-{theme}.png"
        for theme in THEMES
        for screen in ("home", "dashboard")
        if not (POSIX_GOLDENS / f"{screen}-{theme}.png").is_file()
    ]
    assert not missing, f"posix reference is missing {missing}"
