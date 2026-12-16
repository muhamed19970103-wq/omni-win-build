"""Derive the high-contrast colour set from the dark one, by the role each colour plays.

The first attempt classified a token by its *name* (`bg_` = background, `text_` = text)
and produced an unreadable theme: the shell uses some tokens outside the role their name
suggests, so a background colour was darkened while being used as text, and the brand
heading came out at 3.14:1 on the page. The role is not in the name; it is in the
stylesheet, on the property that uses the colour:

* `background` / `background-color` → a background: push lightness down to the floor;
* `color`                            → text: push lightness up until it reaches 7:1;
* `border*`                          → a border: push up until it reaches 3:1.

When one token is used in more than one role, it is split into one token per role, each
starting from the original value and named so the role is obvious (`name__text`). Every
split is recorded in the output and in the commit.

    python scripts/derive_high_contrast.py --write
    python scripts/derive_high_contrast.py --check
"""

from __future__ import annotations

import argparse
import colorsys
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
THEME_DIR = ROOT / "src" / "omni" / "ui" / "assets" / "theme"
TOKENS = THEME_DIR / "tokens.json"
DARK_QSS = THEME_DIR / "omnianalyzer-b-dark.qss"

TEXT_TARGET = 7.0
BORDER_TARGET = 3.0
#: النص الأبهت في الشاشة (`text_faint`) ليه هدف أعلى: الوضع التالت معمول
#: للناس اللي محتاجة تباين عالي، و٧:١ «عدّت بالعافية» مش كفاية ليه.
FAINT_TARGET = 9.0
BACKGROUND_CEILING = 0.055
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
#: The role a colour plays, most specific first when a line uses it twice.
ROLE_ORDER = ("background", "border", "text")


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


def _lightness(colour: str) -> float:
    red, green, blue = (part / 255 for part in _rgb(colour))
    return colorsys.rgb_to_hls(red, green, blue)[1]


def _with_lightness(colour: str, lightness: float) -> str:
    red, green, blue = (part / 255 for part in _rgb(colour))
    hue, _lightness, saturation = colorsys.rgb_to_hls(red, green, blue)
    return _hex(*colorsys.hls_to_rgb(hue, lightness, saturation))


def is_hex(colour: object) -> bool:
    """True when the value is a six-digit hex colour this script can derive from."""
    return isinstance(colour, str) and len(colour) == 7 and bool(HEX.fullmatch(colour))


def role_of_property(name: str) -> str:
    """The role a property paints."""
    if name.startswith("border"):
        return "border"
    if name == "color":
        return "text"
    return "background"


def usage(qss: str) -> dict[str, Counter[str]]:
    """For every literal in the stylesheet, how often each role uses it."""
    found: dict[str, Counter[str]] = defaultdict(Counter)
    for line in qss.splitlines():
        for match in re.finditer(r"([a-z-]+)\s*:\s*([^;]*)", line):
            name, value = match.group(1).lower(), match.group(2)
            for literal in HEX.findall(value):
                found[literal.upper()][role_of_property(name)] += 1
    return found


#: استدعاء اللون من كود بايثون: `design.colour("text_primary", self._mode)`.
PY_COLOUR = re.compile(r"design\.colour\(\s*[\"']([a-z0-9_]+)[\"']")


def role_of_python_line(line: str) -> str:
    """دور اللون من الطريقة اللي الكود بيرسم بيها، مش من اسم التوكِن.

    تعبئة/فرشاة = خلفية · قلم = نص. والاسم بيغلب في حالة الحدود: توكِن اسمه
    `border_*` حتى لو اترسم بقلم هو حد.
    """
    lowered = line.lower()
    if any(marker in lowered for marker in ("fillrect", "setbrush", "qbrush", "fill =")):
        return "background"
    return "text"


def python_usage(root: Path = ROOT / "src" / "omni") -> dict[str, Counter[str]]:
    """لكل توكِن، كام مرة استُخدم في كود بايثون وبأي دور.

    الـQSS مش المستهلك الوحيد للتوكنات: الشل بيرسم نصوص وأعمدة بـ
    `design.colour("…")` مباشرة. التصنيف من الـQSS لوحده غمّق `text_primary`
    لأنه أكتر استخداماته هناك خلفية، والكود بيرسم بيه عنوان، فالعنوان طلع 3.06:1.
    """
    found: dict[str, Counter[str]] = defaultdict(Counter)
    for path in sorted(root.rglob("*.py")):
        for line in path.read_text(encoding="utf-8").splitlines():
            for match in PY_COLOUR.finditer(line):
                found[match.group(1)][role_of_python_line(line)] += 1
    return found


def derive_one(colour: str, role: str, background: str) -> str:
    """The same colour moved only in lightness until its role's target is met."""
    if role == "background":
        return _with_lightness(colour, min(BACKGROUND_CEILING, _lightness(colour)))
    target = BORDER_TARGET if role == "border" else TEXT_TARGET
    best, best_ratio = colour, ratio(colour, background)
    for step in range(1, 101):
        candidate = _with_lightness(colour, min(1.0, _lightness(colour) + step / 100))
        achieved = ratio(candidate, background)
        if achieved > best_ratio:
            best, best_ratio = candidate, achieved
        if achieved >= target:
            break
    return best


def derive(
    dark: dict[str, str], qss: str, code_roles: dict[str, Counter[str]] | None = None
) -> tuple[dict[str, str], list[tuple[str, str, str]], list[str]]:
    """The derived set, the role splits, and the tokens that could not reach a target.

    ``code_roles`` هي استخدامات كود بايثون لكل توكِن. بتوزن **ضعف** استخدامات
    الـQSS، لأن اللي الكود بيرسمه هو اللي المستخدم بيشوفه؛ والباقي بيتفرّع
    لتوكِن بدوره (`name__background`).
    """
    roles = usage(qss)
    code_roles = code_roles or {}
    background = derive_one(dark["bg_app"], "background", dark["bg_app"])
    derived: dict[str, str] = {}
    splits: list[tuple[str, str, str]] = []
    exceptions: list[str] = []
    primary_roles: dict[str, str] = {}
    for key, colour in dark.items():
        if not is_hex(colour):
            derived[key] = colour
            continue
        counts = roles.get(colour.upper(), Counter())
        code = code_roles.get(key, Counter())
        if not counts and not code:
            derived[key] = derive_one(colour, "text", background)
            continue
        primary = max(
            ROLE_ORDER,
            key=lambda role: (
                2 * code.get(role, 0) + counts.get(role, 0),
                -ROLE_ORDER.index(role),
            ),
        )
        derived[key] = derive_one(colour, primary, background)
        primary_roles[key] = primary
        for role in ROLE_ORDER:
            if role == primary or not (counts.get(role) or code.get(role)):
                continue
            name = f"{key}__{role}"
            derived[name] = derive_one(colour, role, background)
            splits.append((key, name, role))
    for key, value in derived.items():
        if not is_hex(value):
            continue
        role = (
            "border"
            if key.endswith("__border")
            else ("text" if key.endswith("__text") else primary_roles.get(key))
        )
        if role not in ("text", "border"):
            continue
        target = BORDER_TARGET if role == "border" else TEXT_TARGET
        if ratio(value, background) < target:
            exceptions.append(f"{key}: {ratio(value, background):.2f} < {target:.1f}")
    return derived, splits, exceptions


def build() -> tuple[dict[str, Any], list[tuple[str, str, str]], list[str]]:
    """The token file with `color.high_contrast` filled in, plus splits and exceptions."""
    data = json.loads(TOKENS.read_text(encoding="utf-8"))
    dark = data["color"]["dark"]
    derived, splits, exceptions = derive(dark, DARK_QSS.read_text(encoding="utf-8"), python_usage())
    # الحبر اللي بيتكتب على الـaccent بيفضل غامق: الوضع التالت معمول للناس اللي
    # محتاجة تباين عالي، وتفتيح الحبر ده بيخلّي النص على الـaccent شبه غير مقروء.
    if "text_on_accent" in derived:
        derived["text_on_accent"] = dark["text_on_accent"]
    # وخلفيات الاختيار بتفضل بدرجة الـaccent، مش بتغمّق لحد ما الاختيار يختفي.
    for key, source in (("nav_selected", "accent_primary"), ("nav_hover", "accent_hover")):
        if key in derived and source in derived:
            derived[key] = derived[source]
    # والحبر لازم يوصل ٧:١ على الخلفية الزاهية دي؛ لو قرب، بيغمّق للأسود.
    ink = derived.get("text_on_accent")
    if ink and ratio(ink, derived["nav_selected"]) < TEXT_TARGET:
        derived["text_on_accent"] = "#000000"
    # النص الأبهت بيترفع لحد ٩:١ على الخلفية، وبيغيّر الإضاءة بس.
    for key, value in list(derived.items()):
        if key.split("__")[0] != "text_faint" or not is_hex(value):
            continue
        background = derived.get("bg_app", "#000000")
        if ratio(value, background) >= FAINT_TARGET:
            continue
        for step in range(1, 101):
            candidate = _with_lightness(value, min(1.0, _lightness(value) + step / 100))
            if ratio(candidate, background) >= FAINT_TARGET:
                derived[key] = candidate
                break
    data["color"]["high_contrast"] = derived
    return data, splits, exceptions


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    data, splits, exceptions = build()
    if args.check:
        current = json.loads(TOKENS.read_text(encoding="utf-8"))["color"].get("high_contrast")
        if current != data["color"]["high_contrast"]:
            print("color.high_contrast is stale: run scripts/derive_high_contrast.py --write")
            return 1
        print(f"high contrast current; {len(splits)} role split(s), {len(exceptions)} below target")
        return 0
    if args.write:
        TOKENS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"derived {len(data['color']['high_contrast'])} colours, {len(splits)} role split(s)")
    for original, split, role in splits:
        print(f"  split: {original} used as {role} -> {split}")
    for line in exceptions:
        print("  below target:", line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
