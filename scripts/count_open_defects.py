"""عدّ بنود `docs/OPEN-DEFECTS.md` من الملف نفسه، مش من الذاكرة.

الملف كان بيدّعي إن أرقامه محسوبة من الملف، وهي مكتوبة بإيد وبتخالف اللي جواه.
السكربت ده هو الحساب الوحيد: كل إدخال يبدأ بـ`## `، وأول سطر `الحالة:` أو
`Status:` بعده هو حالته. الاختبار `tests/test_open_defects_count_is_true.py`
بيشغّل نفس الدالة ويقارنها بالفقرة اللي في الملف، فأي إدخال جديد أو قفل جديد
بيخلّي الفقرة تتحدّث في نفس الكوميت.
"""

from __future__ import annotations

import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "OPEN-DEFECTS.md"

_STATUS = re.compile(r"\s*[-\s]*\*?\*?(الحالة|Status)\*?\*?\s*:?\s*(.+)")
_CLOSED = ("اتصلح", "مقفول")
_OPEN = ("مفتوح",)


def statuses(text: str) -> list[str | None]:
    """حالة كل إدخال، بترتيب الملف. `None` يعني إدخال مالوش سطر حالة أصلاً."""
    out: list[str | None] = []
    pending = False
    for line in text.splitlines():
        if line.startswith("## "):
            out.append(None)
            pending = True
            continue
        if pending:
            match = _STATUS.match(line)
            if match:
                out[-1] = match.group(2).strip()
                pending = False
    return out


def classify(status: str | None) -> str:
    if status is None:
        return "neither"
    if any(word in status for word in _CLOSED):
        return "closed"
    if any(word in status for word in _OPEN):
        return "open"
    lowered = status.lower()
    if lowered.startswith(("fixed", "closed")):
        return "closed"
    if lowered.startswith(("open", "still open")):
        return "open"
    return "neither"


def counts(text: str | None = None) -> dict[str, int]:
    text = DOC.read_text(encoding="utf-8") if text is None else text
    result = {"entries": 0, "closed": 0, "open": 0, "neither": 0}
    for status in statuses(text):
        result["entries"] += 1
        result[classify(status)] += 1
    return result


if __name__ == "__main__":
    numbers = counts()
    print("entries={entries} closed={closed} open={open} neither={neither}".format(**numbers))
