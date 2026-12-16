"""P17-15: تصنيف دور اللون بيقرا كود بايثون كمان، مش الـQSS لوحده.

العيب المقاس قبل كده: عنوان `OmniAnalyzer` طلع **3.06:1** لأن `text_primary`
أكتر استخداماته في الـQSS خلفية فاتغمّق، والكود بيرسم بيه **نص**
(`src/omni/ui/components/data_table.py`). التصنيف بقى بياخد دور التوكِن من
موضع استخدامه في الكود (`design.colour("…")` جنب `fillRect` = خلفية، جنب
`setPen` = نص) وبيوزنه ضعف الـQSS، والاستخدام اللي في دور تاني بيتفرّع لتوكِن
باسمه (`text_primary__background`).

الفاتح والغامق مايتلمسوش: التوليد بيكتب `color.high_contrast` بس.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "derive_high_contrast.py"
TOKENS = ROOT / "src" / "omni" / "ui" / "assets" / "theme" / "tokens.json"
TEXT_TARGET = 7.0
BORDER_TARGET = 3.0


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("derive_high_contrast", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_role_comes_from_the_call_site_not_the_name() -> None:
    script = _script()

    assert script.role_of_python_line('painter.fillRect(box, QColor(design.colour("x", m)))') == (
        "background"
    )
    assert script.role_of_python_line('painter.setPen(QPen(QColor(design.colour("x", m))))') == (
        "text"
    )


def test_the_scan_finds_the_shell_using_text_primary_as_text() -> None:
    script = _script()

    roles = script.python_usage()

    assert roles["text_primary"]["text"] > 0, "الشل بيرسم نص بـtext_primary ومحدش شافه"


def test_text_primary_is_bright_enough_to_be_read_as_text() -> None:
    """الرقم اللي كان 3.06:1 بقى ≥7:1، والاستخدام كخلفية ليه توكِن منفصل."""
    script = _script()
    data, _splits, _exceptions = script.build()
    high = data["color"]["high_contrast"]

    ratio = script.ratio(high["text_primary"], high["bg_app"])

    assert ratio >= TEXT_TARGET, f"text_primary على الخلفية = {ratio:.2f}:1"
    assert "text_primary__background" in high, "الاستخدام كخلفية مالوش توكِن منفصل"


def test_every_text_and_border_token_reaches_its_target() -> None:
    script = _script()

    _data, _splits, exceptions = script.build()

    assert exceptions == [], exceptions


def test_the_generated_set_keeps_the_light_and_dark_sets_untouched() -> None:
    """قاعدة محمد: ممنوع نكسر ثيم شغال — الفاتح والغامق زي ما هم بالحرف."""
    script = _script()
    stored = json.loads(TOKENS.read_text(encoding="utf-8"))["color"]
    data, _splits, _exceptions = script.build()

    assert data["color"]["light"] == stored["light"]
    assert data["color"]["dark"] == stored["dark"]


def test_every_split_name_says_its_role() -> None:
    script = _script()

    _data, splits, _exceptions = script.build()

    assert splits, "مفيش أي تفريع: يبقى التصنيف ماشي على الاسم مش على الاستخدام"
    for original, name, role in splits:
        assert name == f"{original}__{role}"
        assert role in ("text", "border", "background")
    assert all(script.ratio("#000000", "#FFFFFF") >= 21.0 for _ in [0])  # صحة دالة النسبة
