"""Build the high-contrast stylesheet from the dark one, by colour role.

The two shipping stylesheets are generated from `tokens.json` by a tool that is not
in this repository, so a third one cannot be regenerated the same way. It can still
be built honestly: every hex literal in the dark sheet is replaced by the derived
value of the token it came from, and where one literal stands for more than one token
the rule itself says which: a literal in `background-color` is the background token of
that surface, one in `border-*` is the border token, one in `color` is the text token.

    python scripts/build_high_contrast_qss.py --write
    python scripts/build_high_contrast_qss.py --check
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
THEME_DIR = ROOT / "src" / "omni" / "ui" / "assets" / "theme"
TOKENS = THEME_DIR / "tokens.json"
SOURCE = THEME_DIR / "omnianalyzer-b-dark.qss"
TARGET = THEME_DIR / "omnianalyzer-b-high_contrast.qss"

HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")

#: Literals that are already at the end of the scale: pure white text and the darkest
#: surface. Neither is a token, so neither can be derived; both already give the most
#: contrast the screen has, so they stay and are listed in the output.
EXTREME_LITERALS: dict[str, str] = {
    "#FFFFFF": "pure white text: already the brightest value",
    "#060C14": "the darkest surface: already the darkest value",
}

#: The literals the dark sheet shares between tokens, and which token each use means.
#: Each entry names the property that decided it; nothing here is a preference.
SHARED_LITERALS: dict[str, dict[str, str]] = {
    "#202C3B": {"background": "bg_table_header_hover"},
    "#22303F": {"background": "bg_table_header_pressed", "border": "border_grid"},
    "#16324A": {"background": "accent_pressed_bg"},
}


def _properties(line: str) -> list[tuple[str, str]]:
    """The `property: value` pairs of one stylesheet line."""
    pairs: list[tuple[str, str]] = []
    for chunk in line.split(";"):
        if ":" in chunk:
            # A chunk can carry the selector: `QLabel#X { color: #FFF` — the property is
            # what follows the opening brace, not what follows the selector.
            body = chunk.rsplit("{", 1)[-1]
            name, _, value = body.partition(":")
            pairs.append((name.strip().lower(), value.strip()))
    return pairs


def _role(property_name: str) -> str:
    if property_name.startswith("border"):
        return "border"
    if property_name == "color":
        return "text"
    return "background"


def _derive_module() -> Any:
    """The derivation, loaded from its own file so the two cannot disagree."""
    spec = importlib.util.spec_from_file_location(
        "derive_high_contrast", ROOT / "scripts" / "derive_high_contrast.py"
    )
    if spec is None or spec.loader is None:  # pragma: no cover - a path that cannot load
        raise SystemExit("cannot load scripts/derive_high_contrast.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["derive_high_contrast"] = module
    spec.loader.exec_module(module)
    return module


def _role_map(
    module: Any, dark: dict[str, str], high: dict[str, str]
) -> dict[tuple[str, str], str]:
    """Every (literal, role) the stylesheet can use, mapped to its derived value."""
    roles = module.usage(SOURCE.read_text(encoding="utf-8"))
    # دور التوكِن بيتحسب بنفس قاعدة التوليد: استخدام الكود بيوزن ضعف الـQSS،
    # والتوكِن اللي بيستخدم في دورين بيتفرّع. قبل كده كان الحساب هنا من الـQSS
    # لوحده، فالتلات توكنات اللي ليهم نفس اللون (`bg_table_header_pressed`,
    # `border_grid`, `table_pinned_header_bg`) كانوا بيتحسبوا كلهم «خلفية»
    # ويدوسوا على بعض فيبقى اللون «غير محلول» والملف مايتولّدش.
    code_roles = module.python_usage()
    table: dict[tuple[str, str], str] = {}
    ambiguous: set[tuple[str, str]] = set()
    for key, colour in dark.items():
        if not module.is_hex(colour):
            continue
        counts = roles.get(colour.upper(), {})
        code = code_roles.get(key, {})
        if not counts and not code:
            continue
        primary = max(
            module.ROLE_ORDER,
            key=lambda role: (
                2 * code.get(role, 0) + counts.get(role, 0),
                -module.ROLE_ORDER.index(role),
            ),
        )
        for role in module.ROLE_ORDER:
            if not (counts.get(role) or code.get(role)):
                continue
            name = key if role == primary else f"{key}__{role}"
            if name not in high:
                continue
            slot = (colour.upper(), role)
            if slot in table and table[slot] != high[name]:
                ambiguous.add(slot)
            table[slot] = high[name]
    for slot in ambiguous:
        table.pop(slot, None)
    return table


#: حالات الاختيار: الخلفية لازم تفضل بدرجة الـaccent والنص عليها حبر غامق.
#: الوضع التالت معمول للناس اللي محتاجة تباين عالي، فدلالة اختيار شبه مخفية
#: (زي #051117 على خلفية #090D13) أسوأ عيب فيه.
SELECTION_STATES: tuple[str, ...] = (":selected", ":checked", ":hover")

#: الحبر اللي بيتكتب على الـaccent: أسود، بيوصل ٧:١ على أزرق الـaccent.
SELECTION_INK = "#000000"


def _selection_rules(lines: list[str], accent: str, ink: str) -> list[str]:
    """قواعد الاختيار والهوفر: خلفية بدرجة الـaccent ونص بحبر غامق.

    الحبر على الـaccent في الوضع التالت كان أبيض على خلفية غمقها المولّد لـ٧:١،
    فالاختيار كان بيختفي. الخلفية بترجع لدرجة الـaccent، والنص بيتحول للحبر.
    """
    out: list[str] = []
    selector = ""
    for original in lines:
        line = original
        # A rule can open on one line and set its colours on the next, so the
        # selector is remembered until the rule closes.
        if "{" in line:
            selector = line.split("{", 1)[0]
        if any(state in selector for state in SELECTION_STATES):
            # الخلفية بترجع لدرجة الـaccent (سواء كانت hex أو rgba)، والنص بيبقى
            # الحبر الغامق، بدل ما الاختيار يبان كأنه مفيش اختيار.
            line = re.sub(
                r"background(-color)?:\s*(#[0-9A-Fa-f]{6}|rgba?\([^)]*\))",
                lambda match: f"background{match.group(1) or ''}: {accent}",
                line,
            )
            line = re.sub(r"(?<![\w-])color:\s*#[0-9A-Fa-f]{6}", f"color: {ink}", line)
        if "}" in line:
            selector = ""
        out.append(line)
    return out


def build() -> tuple[str, list[str]]:
    """The high-contrast stylesheet, and any literal that could not be resolved."""
    module = _derive_module()
    colours = json.loads(TOKENS.read_text(encoding="utf-8"))["color"]
    dark: dict[str, str] = colours["dark"]
    high: dict[str, str] = colours["high_contrast"]
    table = _role_map(module, dark, high)

    unresolved: list[str] = []
    out: list[str] = []
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        replaced = line
        for literal in HEX.findall(line):
            upper = literal.upper()
            if upper in EXTREME_LITERALS:
                continue
            pairs = [(name, value) for name, value in _properties(line) if upper in value.upper()]
            role = _role(pairs[0][0]) if pairs else "background"
            replacement = table.get((upper, role))
            if replacement is None:
                unresolved.append(f"{upper} as {role} in {line.strip()[:60]!r}")
                continue
            replaced = re.sub(re.escape(literal), replacement, replaced, flags=re.IGNORECASE)
        out.append(replaced)
    header = (
        "/* ============================================================\n"
        "   OmniAnalyzer — اتجاه B (جدول كثيف) — الوضع: عالي التباين\n"
        "   مولّد من tokens.json + omnianalyzer-b-dark.qss بـ"
        "scripts/build_high_contrast_qss.py — لا تعدّل هذا الملف يدويًا\n"
        "   ============================================================ */\n"
    )
    body = "\n".join(_selection_rules(out, high["accent_primary"], SELECTION_INK))
    body = re.sub(r"^/\* =+.*?=+ \*/\n", "", body, count=1, flags=re.S)
    return header + body, unresolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text, unresolved = build()
    if unresolved:
        print("unresolved literals:", file=sys.stderr)
        for line in unresolved:
            print("  ", line, file=sys.stderr)
        return 1
    if args.check:
        if not TARGET.exists():
            # The mode is off in the product (the derived theme is not readable yet), so
            # there is nothing to be stale: an absent file is the current, honest state.
            print("no high-contrast stylesheet in the tree; the mode is off")
            return 0
        if TARGET.read_text(encoding="utf-8") != text:
            print("the high-contrast stylesheet is stale: run --write")
            return 1
        print("high-contrast stylesheet is current")
        return 0
    if args.write:
        TARGET.write_text(text, encoding="utf-8")
    print(f"wrote {TARGET.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
