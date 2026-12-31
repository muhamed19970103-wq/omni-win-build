"""أرقام `OPEN-DEFECTS.md` محسوبة من الملف، والتست بيمنع إنها تتكتب بإيد تاني.

الفقرة كانت بتقول «24 بند مقفول» والملف فيه 87 — يعني وثيقة بتشهد لنفسها بغير
الحقيقة (DF-178 صنف). الحساب بقى في `scripts/count_open_defects.py`، والتست
بيشغّله ويقارن أرقامه بالنص.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "OPEN-DEFECTS.md"
SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "count_open_defects.py"


def _counter() -> object:
    spec = importlib.util.spec_from_file_location("count_open_defects", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_the_doc_states_the_numbers_the_file_actually_holds() -> None:
    numbers = _counter().counts()
    text = DOC.read_text(encoding="utf-8")
    stated = re.search(
        r"\*\*(\d+) إدخال\*\* — \*\*(\d+) مقفول\*\*، \*\*(\d+) مفتوح\*\*،\s*\*\*(\d+)\*\*",
        text,
    )
    assert stated, "the count paragraph is gone or changed shape; update this test with it"
    entries, closed, open_, neither = (int(value) for value in stated.groups())
    assert (entries, closed, open_, neither) == (
        numbers["entries"],
        numbers["closed"],
        numbers["open"],
        numbers["neither"],
    ), f"the doc says {stated.group(0)}; the file holds {numbers}"


def test_the_classifier_on_the_real_statuses_in_the_file() -> None:
    """العدّاد كان بيصنّف غلط: «اتصلح جزئيًا» مقفول، و«partly» بلا حالة.

    التست ده على الحالات الحقيقية اللي في الملف، مش على شكل الفقرة.
    """
    counter = _counter()
    cases = {
        "اتصلح — 13 ديسمبر 2026": "closed",
        "مقفول ومتحقق": "closed",
        "مفتوح — مستني قرار": "open",
        "اتصلح جزئيًا (التست) — 13 ديسمبر 2026": "open",
        "partly · open for محمد — مسجّل 2026-12-12": "open",
        "**مؤقت** — أول رن ويندوز بيسجّل": "neither",
        # سطر بيبدأ بكلمة «مفتوح» وبعدها بيوصف جزء اتصلح: البند لسه مفتوح.
        "مفتوح — **العناوين اتصلحت (٣١ ديسمبر ٢٠٢٦)، وفاضل حقلين**": "open",
        "**مفتوح بحدود أضيق** — 17 ديسمبر 2026": "open",
        "open — مؤجّل بقرار الوالد ٢٨ ديسمبر ٢٠٢٦": "open",
        None: "neither",
    }
    for status, expected in cases.items():
        assert counter.classify(status) == expected, (status, expected)


def test_headings_that_are_not_defects_are_not_counted() -> None:
    """قرارات وجداول وجولات مراجعة كانت بتتعدّ عيوب، فزيدت الرقم بستة."""
    counter = _counter()
    text = (
        "## DEC-01 — نص المستخدم بيترسم زي ما كتبه\n- الحالة: مفتوح\n"
        "## Gate numbers\n- الحالة: مفتوح\n"
        "## DF-1 [S1] — عيب حقيقي\n- الحالة: مفتوح\n"
        "## XSRC-PANES-1 — عيب حقيقي\n- الحالة: اتصلح\n"
    )
    numbers = counter.counts(text)
    assert numbers["entries"] == 2, numbers
    assert numbers["open"] == 1
    assert numbers["closed"] == 1
