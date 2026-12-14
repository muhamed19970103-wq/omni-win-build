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
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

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
            name, _, value = chunk.partition(":")
            pairs.append((name.strip().lower(), value.strip()))
    return pairs


def _role(property_name: str) -> str:
    if property_name.startswith("border"):
        return "border"
    if property_name == "color":
        return "text"
    return "background"


def build() -> tuple[str, list[str]]:
    """The high-contrast stylesheet, and any literal that could not be resolved."""
    colours = json.loads(TOKENS.read_text(encoding="utf-8"))["color"]
    dark: dict[str, str] = colours["dark"]
    high: dict[str, str] = colours["high_contrast"]

    by_literal: dict[str, set[str]] = defaultdict(set)
    for key, value in dark.items():
        if isinstance(value, str) and HEX.fullmatch(value):
            by_literal[value.upper()].add(key)

    unresolved: list[str] = []
    out: list[str] = []
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        replaced = line
        for literal in HEX.findall(line):
            upper = literal.upper()
            if upper in EXTREME_LITERALS:
                continue
            pairs = [(name, value) for name, value in _properties(line) if upper in value.upper()]
            keys = by_literal.get(upper, set())
            if len({high[key].upper() for key in keys}) == 1 and keys:
                replacement = high[next(iter(keys))]
            else:
                role = _role(pairs[0][0]) if pairs else None
                token = SHARED_LITERALS.get(upper, {}).get(role or "")
                if token is None:
                    unresolved.append(f"{upper} in {line.strip()[:60]!r} (role {role})")
                    continue
                replacement = high[token]
            replaced = re.sub(re.escape(literal), replacement, replaced, flags=re.IGNORECASE)
        out.append(replaced)
    header = (
        "/* ============================================================\n"
        "   OmniAnalyzer — اتجاه B (جدول كثيف) — الوضع: عالي التباين\n"
        "   مولّد من tokens.json + omnianalyzer-b-dark.qss بـ"
        "scripts/build_high_contrast_qss.py — لا تعدّل هذا الملف يدويًا\n"
        "   ============================================================ */\n"
    )
    body = "\n".join(out)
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
        if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != text:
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
