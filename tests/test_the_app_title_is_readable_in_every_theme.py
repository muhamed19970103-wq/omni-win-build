"""عنوان البرنامج على الشريط: لونه من الثيم، ومقروء في التلاتة.

DF-257 (١٤ ديسمبر ٢٠٢٦): اللافتة كانت `setObjectName("BrandMark")` والـQSS كله
بيسtyle `BrandTitle`، فماكانش ليها أي قاعدة — واللون اللي طلع في ثيم عالي التباين
كان `#496180` على `#090D13` = **3.06:1**، يعني عنوان مش باين. والقاعدة المكتوبة
نفسها كانت `#FFFFFF` على شريط أبيض في الثيم الفاتح = **1.0:1**، فمجرد مطابقة
الاسم كانت هتخفي العنوان في الفاتح.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

THEME_DIR = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui" / "assets" / "theme"
SHELL = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui" / "shell" / "b_shell.py"

THEMES = {
    "omnianalyzer-b-light.qss": ("light", 4.5),
    "omnianalyzer-b-dark.qss": ("dark", 4.5),
    "omnianalyzer-b-high_contrast.qss": ("high_contrast", 7.0),
}

_HEX = re.compile(r"#([0-9A-Fa-f]{6})")


def _luminance(colour: str) -> float:
    raw = colour.lstrip("#")
    channels = [int(raw[index : index + 2], 16) / 255 for index in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(foreground: str, background: str) -> float:
    first, second = _luminance(foreground), _luminance(background)
    high, low = max(first, second), min(first, second)
    return round((high + 0.05) / (low + 0.05), 2)


def _rule_colour(stylesheet: str, selector: str, property_name: str) -> str:
    pattern = rf"{re.escape(selector)}\s*\{{[^}}]*{property_name}:\s*(#[0-9A-Fa-f]{{6}})"
    match = re.search(pattern, stylesheet)
    assert match is not None, f"{selector} مش لاقي {property_name} في الستايل"
    return match.group(1)


def _tokens() -> dict:
    return json.loads((THEME_DIR / "tokens.json").read_text(encoding="utf-8"))


def test_the_brand_label_uses_the_name_the_stylesheets_style() -> None:
    source = SHELL.read_text(encoding="utf-8")
    assert 'setObjectName("BrandMark")' in source, (
        "لافتة البرنامج لازم تحمل الاسم اللي الـQSS بيستايله"
    )
    for stylesheet in THEMES:
        text = (THEME_DIR / stylesheet).read_text(encoding="utf-8")
        assert "QLabel#BrandMark" in text, stylesheet


#: خلفية الشريط اللي اللافتة قاعدة عليه، مقروءة من بكسلات لقطة حقيقية للـSideNav
#: (`/downloads/df257-{mode}-brand.png`، ١ يناير ٢٠٢٧): اللون الغالب في مربع
#: اللافتة نفسه، مش لون من الستايل.
BAR_BACKGROUND = {
    "light": "#0F2C49",
    "dark": "#0F2C49",
    "high_contrast": "#050E17",
}

MINIMUM = {"light": 4.5, "dark": 4.5, "high_contrast": 7.0}


def test_the_title_is_readable_on_the_bar_it_sits_on_in_every_theme() -> None:
    """الخلفية مقاسة من الشاشة، واللون من الستايل: التباين بينهم هو الحكم."""
    failures = []
    for stylesheet, (theme, _minimum) in THEMES.items():
        text = (THEME_DIR / stylesheet).read_text(encoding="utf-8")
        title = _rule_colour(text, "QLabel#BrandMark", "color")
        measured = contrast(title, BAR_BACKGROUND[theme])
        if measured < MINIMUM[theme]:
            failures.append(
                f"{theme}: {title} على {BAR_BACKGROUND[theme]} = {measured}:1 "
                f"(المطلوب {MINIMUM[theme]}:1)"
            )
    assert failures == [], failures


def test_the_rule_changes_only_the_colour_and_not_the_layout() -> None:
    """قاعدة اللون بس: الحجم والوزن مايتغيّروش.

    القاعدة الأولى كانت `QLabel#BrandTitle` بحجم ١٢٫٥ ووزن عريض، فلما اتطبّقت
    اتحرّك كل صف في السايدبار تحتها — فرق ويندوز طلّع **١٨ شريط صف** متغيّرين،
    مش العنوان بس (١ يناير ٢٠٢٧).
    """
    for stylesheet in THEMES:
        text = (THEME_DIR / stylesheet).read_text(encoding="utf-8")
        rule = re.search(r"QLabel#BrandMark\s*\{([^}]*)\}", text)
        assert rule is not None, stylesheet
        body = rule.group(1)
        assert "font-size" not in body, (stylesheet, body.strip())
        assert "font-weight" not in body, (stylesheet, body.strip())
