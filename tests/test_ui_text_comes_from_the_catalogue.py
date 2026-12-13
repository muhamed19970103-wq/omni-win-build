"""كلام الواجهة كله من الكتالوج، مش مكتوب جوه الكود.

نص عربي مكتوب في `setText("...")` بيفضل عربي في أي بناء إنجليزي، ولهجته بتفترق
عن الكتالوج اللي بيترجم. التست ده بيقرا شجرة `src/omni/ui` بـAST وبيتأكد إن
نداءات النص القياسية مابتمررش نص عربي حرفي.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui"

#: النداءات اللي بتوصل كلام للمستخدم على طول.
TEXT_CALLS = frozenset(
    {
        "setText",
        "setToolTip",
        "setPlaceholderText",
        "setAccessibleName",
        "setStatusTip",
        "setWindowTitle",
    }
)

ARABIC = re.compile(r"[\u0600-\u06FF]")


def arabic_literals() -> list[tuple[str, int, str]]:
    """كل نص عربي حرفي بيتمرر لنداء واجهة: الملف، السطر، والنص."""
    found: list[tuple[str, int, str]] = []
    for path in sorted(UI.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "attr", None) or getattr(node.func, "id", None)
            if name not in TEXT_CALLS:
                continue
            for argument in node.args[:1]:
                if not (isinstance(argument, ast.Constant) and isinstance(argument.value, str)):
                    continue
                if ARABIC.search(argument.value):
                    found.append(
                        (str(path.relative_to(UI.parents[2])), node.lineno, argument.value[:40])
                    )
    return found


def test_no_ui_call_carries_arabic_text_of_its_own() -> None:
    found = arabic_literals()
    assert not found, "نص عربي مكتوب جوه الكود، مكانه الكتالوج:\n" + "\n".join(
        f"  {where}:{line}  {text!r}" for where, line, text in found
    )
