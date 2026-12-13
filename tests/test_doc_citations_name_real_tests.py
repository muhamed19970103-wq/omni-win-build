"""كل إحالة `tests/…py::test_…` في السجل والدفects بتشاور على تست موجود فعلًا.

عدسة أمانة السجل لقت إحالتين لملف مش موجود وإحالة لتست مش موجود. الحارس ده
بيمنع الرجوع: الملف لازم يكون في الشجرة، والدالة لازم تكون في الملف.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    ROOT / "docs" / "OPEN-DEFECTS.md",
    ROOT / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md",
)

#: `tests/whatever.py::test_name` — الملف والدالة المطلوبين.
CITATION = re.compile(r"`(tests/[A-Za-z0-9_/]+\.py)::(test_[A-Za-z0-9_]+)`")


def test_every_cited_test_exists() -> None:
    missing: list[str] = []
    for document in DOCS:
        text = document.read_text(encoding="utf-8")
        for path, name in CITATION.findall(text):
            target = ROOT / path
            if not target.exists():
                missing.append(f"{document.name}: {path} is not in the tree")
                continue
            if not re.search(rf"^def {name}\b", target.read_text(encoding="utf-8"), re.M):
                missing.append(f"{document.name}: {path} has no {name}")
    assert missing == [], missing
