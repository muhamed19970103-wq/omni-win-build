"""Derive the high-contrast colour set from the dark one, mechanically.

P17-15 needs a third theme the shell can actually paint. Inventing 76 colours by
taste would be a design decision; deriving them is arithmetic: every colour keeps
its hue and saturation and only its lightness moves, and only as far as the
contrast target requires. Light and dark are left byte-identical.

    python scripts/derive_high_contrast.py --write   # writes color.high_contrast
    python scripts/derive_high_contrast.py --check   # exits 1 if the stored set differs

The targets are AAA where a reader has to read the text (7:1) and 3:1 for a border,
which only has to be seen. A colour that cannot reach its target without leaving its
role is reported by name instead of being forced.
"""

from __future__ import annotations

import argparse
import colorsys
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "src" / "omni" / "ui" / "assets" / "theme" / "tokens.json"

TEXT_TARGET = 7.0
BORDER_TARGET = 3.0
BACKGROUND_CEILING = 0.055


def _rgb(colour: str) -> tuple[int, int, int]:
    value = colour.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _hex(red: float, green: float, blue: float) -> str:
    parts = (round(max(0.0, min(1.0, channel)) * 255) for channel in (red, green, blue))
    return "#" + "".join(f"{part:02X}" for part in parts)


def _luminance(colour: str) -> float:
    def channel(value: int) -> float:
        share = value / 255
        return share / 12.92 if share <= 0.03928 else ((share + 0.055) / 1.055) ** 2.4

    red, green, blue = (channel(part) for part in _rgb(colour))
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def ratio(one: str, other: str) -> float:
    """WCAG contrast ratio between two colours."""
    first, second = _luminance(one), _luminance(other)
    lighter, darker = max(first, second), min(first, second)
    return (lighter + 0.05) / (darker + 0.05)


def _with_lightness(colour: str, lightness: float) -> str:
    red, green, blue = (part / 255 for part in _rgb(colour))
    hue, _lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
    return _hex(*colorsys.hls_to_rgb(hue, lightness, saturation))


def _is_hex(colour: str) -> bool:
    """True when the value is a six-digit hex colour this script can derive from."""
    if not isinstance(colour, str) or len(colour) != 7 or not colour.startswith("#"):
        return False
    return all(character in "0123456789ABCDEFabcdef" for character in colour[1:])


def _is_background(key: str) -> bool:
    return key.startswith("bg_") or key.endswith("_bg") or "background" in key


def _is_border(key: str) -> bool:
    return key.startswith("border") or key.endswith("_border") or "divider" in key


def derive(source: dict[str, str], background: str) -> tuple[dict[str, str], list[str]]:
    """The derived set, and the keys that could not reach their target."""
    derived: dict[str, str] = {}
    exceptions: list[str] = []
    for key, colour in source.items():
        if not _is_hex(colour):
            # A token that names another token or a palette entry is not a colour to
            # derive from: it stays as it is, and it is listed so nobody thinks it moved.
            derived[key] = colour
            exceptions.append(f"{key}: not a hex colour ({colour!r}), left unchanged")
            continue
        if _is_background(key):
            derived[key] = _with_lightness(colour, min(BACKGROUND_CEILING, _lightness(colour)))
            continue
        target = BORDER_TARGET if _is_border(key) else TEXT_TARGET
        base = _with_lightness(colour, _lightness(colour))
        best = base
        best_ratio = ratio(base, background)
        for step in range(1, 101):
            candidate = _with_lightness(colour, min(1.0, _lightness(colour) + step / 100))
            achieved = ratio(candidate, background)
            if achieved > best_ratio:
                best, best_ratio = candidate, achieved
            if achieved >= target:
                break
        if best_ratio < target:
            exceptions.append(f"{key}: {best_ratio:.2f} < {target:.1f}")
        derived[key] = best
    return derived, exceptions


def _lightness(colour: str) -> float:
    red, green, blue = (part / 255 for part in _rgb(colour))
    return colorsys.rgb_to_hls(red, green, blue)[1]


def build() -> tuple[dict[str, Any], list[str]]:
    """The token file with `color.high_contrast` filled in, plus the exceptions."""
    data = json.loads(TOKENS.read_text(encoding="utf-8"))
    dark = data["color"]["dark"]
    derived, exceptions = derive(dark, dark["bg_app"])
    data["color"]["high_contrast"] = derived
    return data, exceptions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    data, exceptions = build()
    if args.check:
        current = json.loads(TOKENS.read_text(encoding="utf-8"))["color"].get("high_contrast")
        if current != data["color"]["high_contrast"]:
            print("color.high_contrast is stale: run scripts/derive_high_contrast.py --write")
            return 1
        below = [line for line in exceptions if "not a hex colour" not in line]
        print(f"high contrast current; {len(below)} key(s) below target")
        return 0
    if args.write:
        TOKENS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"derived {len(data['color']['high_contrast'])} colours, {len(exceptions)} exception(s)")
    for line in exceptions:
        print("  exception:", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
