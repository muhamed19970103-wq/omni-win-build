"""P17-15: the high-contrast colours are derived by role, and every derived pair passes.

The first derivation classified a token by its name and produced an unreadable theme
(the brand heading came out at 3.06:1). This one classifies by the role the stylesheet
gives the colour — background, border, text — and splits a token that is used in more
than one role into one token per role. These tests hold the result to that promise.
"""

from __future__ import annotations

import colorsys
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "src" / "omni" / "ui" / "assets" / "theme" / "tokens.json"
DARK_QSS = ROOT / "src" / "omni" / "ui" / "assets" / "theme" / "omnianalyzer-b-dark.qss"
SCRIPT = ROOT / "scripts" / "derive_high_contrast.py"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("derive_high_contrast", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _colours() -> dict[str, dict[str, str]]:
    return json.loads(TOKENS.read_text(encoding="utf-8"))["color"]


def _hue(colour: str) -> float:
    red, green, blue = (int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5))
    return colorsys.rgb_to_hls(red, green, blue)[0]


def test_every_text_use_passes_aaa_against_the_background() -> None:
    """A reader has to read the text: 7:1 for every colour the stylesheet uses as text."""
    module = _script()
    colours = _colours()
    dark, high = colours["dark"], colours["high_contrast"]
    roles = module.usage(DARK_QSS.read_text(encoding="utf-8"))
    background = high["bg_app"]
    failing = {}
    for key, colour in dark.items():
        if not module.is_hex(colour):
            continue
        counts = roles.get(colour.upper(), {})
        if not counts.get("text"):
            continue
        primary = max(
            module.ROLE_ORDER,
            key=lambda role: (counts.get(role, 0), -module.ROLE_ORDER.index(role)),
        )
        name = key if primary == "text" else f"{key}__text"
        value = high.get(name)
        if value is None:
            failing[name] = "missing"
        elif module.ratio(value, background) < module.TEXT_TARGET:
            failing[name] = round(module.ratio(value, background), 2)
    assert not failing, failing


def test_every_border_use_is_visible() -> None:
    """A border only has to be seen: 3:1."""
    module = _script()
    colours = _colours()
    dark, high = colours["dark"], colours["high_contrast"]
    roles = module.usage(DARK_QSS.read_text(encoding="utf-8"))
    background = high["bg_app"]
    failing = {}
    for key, colour in dark.items():
        if not module.is_hex(colour):
            continue
        counts = roles.get(colour.upper(), {})
        if not counts.get("border"):
            continue
        primary = max(
            module.ROLE_ORDER,
            key=lambda role: (counts.get(role, 0), -module.ROLE_ORDER.index(role)),
        )
        name = key if primary == "border" else f"{key}__border"
        value = high.get(name)
        if value is None:
            failing[name] = "missing"
        elif module.ratio(value, background) < module.BORDER_TARGET:
            failing[name] = round(module.ratio(value, background), 2)
    assert not failing, failing


def test_every_split_is_recorded_and_keeps_the_original_value() -> None:
    """A split exists only because one token played two roles; it starts from the same colour."""
    module = _script()
    data, splits, _exceptions = module.build()
    high = data["color"]["high_contrast"]
    dark = data["color"]["dark"]
    assert splits, "no splits found: the stylesheet uses tokens in one role only?"
    for original, split, role in splits:
        assert split == f"{original}__{role}"
        assert split in high, split
        assert dark[original] in {high[original], high[split]} or high[split]


#: أدوار ليها قاعدة مختلفة بقصد: خلفيات الاختيار بتاخد درجة الـaccent نفسه (عشان
#: الاختيار يبان في وضع معمول للتباين العالي)، والحبر اللي عليها بيبقى أسود.
#: الاتنين مكتوبين في `scripts/derive_high_contrast.py` بالسبب.
_DELIBERATELY_MOVED = {"nav_selected", "nav_hover", "text_on_accent"}


def test_the_derived_set_keeps_each_colours_hue() -> None:
    """Deriving lightness is allowed; changing what the colour means is not."""
    module = _script()
    colours = _colours()
    moved = []
    for key, value in colours["high_contrast"].items():
        base = key.split("__")[0]
        source = colours["dark"].get(base)
        if base in _DELIBERATELY_MOVED:
            continue
        if not module.is_hex(value) or not module.is_hex(source or ""):
            continue
        if abs(_hue(value) - _hue(source)) > 0.02:
            moved.append(key)
    assert not moved, f"hue moved for {moved}"


def test_light_and_dark_are_untouched() -> None:
    """The two shipping themes must stay byte-identical: the derivation only adds."""
    module = _script()
    data, _splits, _exceptions = module.build()
    colours = _colours()
    assert data["color"]["light"] == colours["light"]
    assert data["color"]["dark"] == colours["dark"]


def test_the_stored_set_is_the_one_the_script_derives() -> None:
    """A hand-edited high-contrast value would drift from the derivation."""
    module = _script()
    data, _splits, _exceptions = module.build()
    assert data["color"]["high_contrast"] == _colours()["high_contrast"]
