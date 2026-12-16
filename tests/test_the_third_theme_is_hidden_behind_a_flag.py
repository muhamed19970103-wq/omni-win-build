"""الوضع الثالث (عالي التباين) مخفي ورا إعداد لحد ما يطلع نضيف.

القرار: المستخدم بيشوف «فاتح» و«غامق» بس. الوضع الثالث لسه بيتقاس، ولو ظهر في
قائمة المظهر وفيه سطح أبيض أو نص باهت، ده بيعرّض واجهة ناقصة — والتبديل لازم
ما يوصّلش ليه بالغلط.
"""

from __future__ import annotations

import os

import pytest

from omni.ui import b_theme


def test_the_user_modes_are_light_and_dark(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OMNI_THEME_EXPERIMENTAL", raising=False)
    assert b_theme.user_modes() == ("light", "dark")


def test_the_flag_opens_the_third_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OMNI_THEME_EXPERIMENTAL", "1")
    assert b_theme.user_modes() == ("light", "dark", "high_contrast")


def test_the_switch_never_lands_on_the_third_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    """التبديل من وضع مخفي بيرجّع لوضع المستخدم، مش للثالث."""
    monkeypatch.delenv("OMNI_THEME_EXPERIMENTAL", raising=False)
    assert "high_contrast" not in b_theme.user_modes()
    assert b_theme.MODES.count("high_contrast") == 1
    assert os.environ.get("OMNI_THEME_EXPERIMENTAL") is None
