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
