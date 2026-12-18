"""أيقونات الضلع لازم تبان في الثيمين: لون صريح وتباين مقيس.

العيب اللي الحارس ده بيمنعه: `QLabel#NavIcon` مكنش ليه لون في `qss` الثيم الفاتح،
فالليبل ورث لون النص الافتراضي (غامق) ورسم على خلفية الضلع الكحلي — يعني الأيقونة
كانت موجودة في الشجرة ومش موجودة على الشاشة. في الثيم الغامق كان اللون الموروث
فاتح فبانت، فالعيب ماكانش بيظهر غير في الفاتح (وهو الافتراضي لمحمد).

الحارس بيقرا اللونين من ملف الـqss نفسه ويحسب نسبة التباين (WCAG) — مش بيتأكد
إن السطر موجود، بيتأكد إن النتيجة تتقري.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

THEMES = ("light", "dark")
STYLE_DIR = Path(__file__).parent.parent / "src" / "omni" / "ui" / "assets" / "theme"

#: نسبة التباين المطلوبة للنص الصغير على خلفية ملونة (WCAG AA).
MINIMUM_CONTRAST = 4.5


def _qss(theme: str) -> str:
    return (STYLE_DIR / f"omnianalyzer-b-{theme}.qss").read_text(encoding="utf-8")


def _colour(selector: str, qss: str) -> str:
    """اللون المكتوب في قاعدة محددة، أو فشل واضح لو القاعدة مش موجودة."""
    block = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", qss)
    assert block is not None, f"مفيش قاعدة {selector}"
    found = re.search(r"color:\s*(#[0-9A-Fa-f]{6})", block.group(1))
    assert found is not None, f"قاعدة {selector} مفيهاش لون صريح"
    return found.group(1)


def _luminance(colour: str) -> float:
    channels = [int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [
        value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
        for value in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(first: str, second: str) -> float:
    high, low = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("theme", THEMES)
def test_the_sidebar_icon_colour_contrasts_with_the_sidebar(theme: str) -> None:
    """لون الأيقونة بيتقري على خلفية الضلع في الثيم ده، مش بيغيب فيها."""
    qss = _qss(theme)
    icon = _colour("QLabel#NavIcon", qss)
    background = _colour("QFrame#Sidebar", qss)
    ratio = _contrast(icon, background)
    assert ratio >= MINIMUM_CONTRAST, (
        f"{theme}: الأيقونة {icon} على الضلع {background} = تباين {ratio:.2f}، "
        f"والحد {MINIMUM_CONTRAST}"
    )


@pytest.mark.parametrize("theme", THEMES)
def test_the_icon_is_white_like_the_dark_theme(theme: str) -> None:
    """الأيقونة بيضا صريحة في الثيمين — مش رمادية باهتة على الكحلي."""
    assert _colour("QLabel#NavIcon", _qss(theme)) == "#FFFFFF"


def test_a_theme_without_the_rule_is_caught() -> None:
    """الضابط السالب: نفس الملف من غير قاعدة الأيقونة لازم يسقط."""
    broken = _qss("light").replace("QLabel#NavIcon { color: #FFFFFF; }", "")
    with pytest.raises(AssertionError, match="NavIcon"):
        _colour("QLabel#NavIcon", broken)
