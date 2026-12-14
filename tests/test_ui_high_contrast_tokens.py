"""P17-15: the high-contrast colours are derived, and every derived pair passes AAA.

The shell can only paint a mode whose colours exist. Instead of inventing 76 values
by taste, `scripts/derive_high_contrast.py` takes the dark set and moves only the
lightness of each colour until it reaches its contrast target, keeping hue and
saturation. This file holds the result to that promise, and holds light and dark to
being untouched.
"""

from __future__ import annotations

import colorsys
import importlib.util
import json
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "src" / "omni" / "ui" / "assets" / "theme" / "tokens.json"
SCRIPT = ROOT / "scripts" / "derive_high_contrast.py"


def _script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("derive_high_contrast", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    module.__dict__["__name__"] = "derive_high_contrast"
    spec.loader.exec_module(module)
    return module


def _colours() -> dict[str, dict[str, str]]:
    return json.loads(TOKENS.read_text(encoding="utf-8"))["color"]


def _hue(colour: str) -> float:
    red, green, blue = (int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5))
    return colorsys.rgb_to_hls(red, green, blue)[0]


def test_every_text_colour_passes_aaa_against_the_background() -> None:
    """A reader has to read the text: 7:1, no exceptions among the colour tokens."""
    module = _script()
    colours = _colours()
    derived = colours["high_contrast"]
    background = derived["bg_app"]
    failing = {
        key: round(module.ratio(value, background), 2)
        for key, value in derived.items()
        if module._is_hex(value)
        and not module._is_background(key)
        and not module._is_border(key)
        and module.ratio(value, background) < module.TEXT_TARGET
    }
    assert not failing, failing


def test_every_border_is_visible_against_the_background() -> None:
    """A border only has to be seen: 3:1."""
    module = _script()
    derived = _colours()["high_contrast"]
    background = derived["bg_app"]
    failing = {
        key: round(module.ratio(value, background), 2)
        for key, value in derived.items()
        if module._is_hex(value)
        and module._is_border(key)
        and module.ratio(value, background) < module.BORDER_TARGET
    }
    assert not failing, failing


def test_the_derived_set_keeps_each_colours_hue() -> None:
    """Deriving lightness is allowed; changing what the colour means is not."""
    module = _script()
    colours = _colours()
    moved = []
    for key, value in colours["high_contrast"].items():
        source = colours["dark"].get(key)
        if not module._is_hex(value) or not module._is_hex(source or ""):
            continue
        if abs(_hue(value) - _hue(source)) > 0.02:
            moved.append(key)
    assert not moved, f"hue moved for {moved}"


def test_light_and_dark_are_untouched() -> None:
    """The two shipping themes must stay byte-identical: the derivation only adds."""
    module = _script()
    data, _exceptions = module.build()
    colours = _colours()
    assert data["color"]["light"] == colours["light"]
    assert data["color"]["dark"] == colours["dark"]


def test_the_stored_set_is_the_one_the_script_derives() -> None:
    """A hand-edited high-contrast value would drift from the derivation."""
    module = _script()
    data, _exceptions = module.build()
    assert data["color"]["high_contrast"] == _colours()["high_contrast"]
