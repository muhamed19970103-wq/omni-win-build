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
#: بند العيب بادئته كود: `DF-12` أو `XSRC-3`. العناوين التانية في الملف قرارات
#: (`DEC-`) وجولات مراجعة وجداول، وعدّها كعيوب كان بيخلي الرقم 238 وهو 232.
_DEFECT = re.compile(r"^(DF|XSRC)-[A-Z0-9]+-?\d*")
_CLOSED = ("اتصلح", "مقفول")
_OPEN = ("مفتوح",)
#: «اتصلح جزئيًا» مش مقفول: البند لسه ناقص حاجة، فبيتعدّ مفتوح.
_PARTIAL = ("جزئي", "partly", "partial")


def statuses(text: str) -> list[str | None]:
    """حالة كل **عيب**، بترتيب الملف. `None` يعني إدخال مالوش سطر حالة أصلاً.

    العنوان اللي مش بادئته كود عيب بيتخطّى: الملف فيه قرارات وجولات مراجعة
    وجداول بين البنود، وعدّها كان بيزوّد الرقم بستة.
    """
    out: list[str | None] = []
    pending = False
    for line in text.splitlines():
        if line.startswith("## "):
            if _DEFECT.match(line[3:].strip()):
                out.append(None)
                pending = True
            else:
                pending = False
            continue
        if pending:
            match = _STATUS.match(line)
            if match:
                out[-1] = match.group(2).strip()
                pending = False
    return out


def classify(status: str | None) -> str:
    """حالة البند: مقفول، مفتوح، أو بلا حالة.

    الترتيب مقصود: الجزئي قبل المقفول («اتصلح جزئيًا» فيه كلمة «اتصلح»)،
    والمقفول قبل المفتوح، وأي كلمة مش معروفة بتسيب البند «بلا حالة» عشان
    تبان وتتصلح في الملف نفسه.
    """
    if status is None:
        return "neither"
    lowered = status.lower()
    checks: tuple[tuple[tuple[str, ...], str], ...] = (
        (_PARTIAL, "open"),
        (_CLOSED, "closed"),
        (_OPEN, "open"),
        (("fixed", "closed"), "closed"),
        (("open", "still open"), "open"),
    )
    for words, kind in checks:
        if any(word in status or word in lowered for word in words):
            return kind
    return "neither"


def counts(text: str | None = None) -> dict[str, int]:
    text = DOC.read_text(encoding="utf-8") if text is None else text
    result = {"entries": 0, "closed": 0, "open": 0, "partial": 0, "neither": 0}
    for status in statuses(text):
        result["entries"] += 1
        kind = classify(status)
        result[kind] += 1
        # الجزئي جزء من المفتوح: البند لسه محتاج شغل، بس رقمه مفيد لوحده.
        # «جزئي» و«partly» الاتنين جزئي: DF-230 مكتوب «partly · open for محمد»
        # والعدّاد كان بيعدّ العربي بس، فالفقرة قالت ٣ والملف فيه ٤.
        if (
            kind == "open"
            and status
            and any(word in status or word in status.lower() for word in _PARTIAL)
        ):
            result["partial"] += 1
    return result


if __name__ == "__main__":
    numbers = counts()
    print(
        "entries={entries} closed={closed} open={open} partial={partial} neither={neither}".format(
            **numbers
        )
    )
