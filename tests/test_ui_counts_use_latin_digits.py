"""كل عدّاد على الشاشة بيكتب أرقام لاتينية، زي باقي الواجهة.

البرنامج بيحسب ويكتب بالأرقام اللاتينية على الشاشة، والعدّاد اللي بيطلع
«٣ صفوف» وسط سطر فيه 3 و11 بيكسر السطر. `count_of` بتاخد `latin`، والافتراضي
بتاعها عربي-هندي (لأن التقارير المطبوعة كده)، فأي نداء في الواجهة لازم يطلبها
بنفسه. التست بيقرا الشجرة، مش بيدوّر على نص.
"""

from __future__ import annotations

import ast
from pathlib import Path

UI = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui"


def count_calls() -> list[tuple[str, int, bool]]:
    """كل نداء `count_of` في الواجهة: الملف، السطر، وهل طلب أرقام لاتينية."""
    found: list[tuple[str, int, bool]] = []
    for path in sorted(UI.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = getattr(func, "attr", None) or getattr(func, "id", None)
            if name != "count_of":
                continue
            latin = any(
                keyword.arg == "latin"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value is True
                for keyword in node.keywords
            )
            found.append((str(path.relative_to(UI.parents[2])), node.lineno, latin))
    return found


def test_every_count_on_a_screen_asks_for_latin_digits() -> None:
    calls = count_calls()
    assert calls, "مافيش نداء count_of في الواجهة؟ التست ده بقى أعمى"
    missing = [(where, line) for where, line, latin in calls if not latin]
    assert not missing, "عدّاد في الواجهة بلا latin=True فهيطلع أرقام عربية-هندية:\n" + "\n".join(
        f"  {where}:{line}" for where, line in missing
    )
