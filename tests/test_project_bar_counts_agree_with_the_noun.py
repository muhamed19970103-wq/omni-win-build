"""شرايح شريط المشروع بتكتب العدد بصيغته الصح (DF-192).

الشريط كان بيحط «{rows} صفًا • {columns} عمودًا» على أي عدد، فـ٣ صفوف بتطلع
«3 صفًا» (صيغة 11-99). الصيغة بقت من العدّاد `count_of` اللي بيفرّق بين
المفرد والمثنى وجمع 3-10 و11-99 والمئة.
"""

from __future__ import annotations

import re
from pathlib import Path

from omni.branding.counts import count_of

UI = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui"


def test_three_rows_and_five_columns_read_correctly() -> None:
    assert count_of(3, "shell.project.rows", latin=True, group=True) == "3 صفوف"
    assert count_of(5, "shell.project.columns", latin=True) == "5 أعمدة"


def test_the_other_arabic_forms_still_hold() -> None:
    assert count_of(1, "shell.project.rows", latin=True) == "صف واحد"
    assert count_of(2, "shell.project.rows", latin=True) == "صفّان"
    assert count_of(11, "shell.project.rows", latin=True) == "11 صفًا"
    assert count_of(100, "shell.project.rows", latin=True, group=True) == "100 صف"


def test_no_screen_writes_the_noun_into_an_f_string() -> None:
    """مفيش شاشة بتحط «صفًا»/«عمودًا» جوّه f-string — الصيغة من العدّاد بس."""
    offenders = []
    for path in UI.rglob("*.py"):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not re.search(r'f"[^"]*\{[^}]*\}[^"]*(صفًا|عمودًا)', line):
                continue
            offenders.append(f"{path.relative_to(UI.parents[2])}:{number}")
    assert not offenders, offenders
