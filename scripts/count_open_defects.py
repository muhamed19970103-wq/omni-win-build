"""عدّ بنود `docs/OPEN-DEFECTS.md` من الملف نفسه، مش من الذاكرة.

الملف كان بيدّعي إن أرقامه محسوبة من الملف، وهي مكتوبة بإيد وبتخالف اللي جواه.
السكربت ده هو الحساب الوحيد: كل إدخال يبدأ بـ`## `، وأول سطر `الحالة:` أو
`Status:` بعده هو حالته. الاختبار `tests/test_open_defects_count_is_true.py`
بيشغّل نفس الدالة ويقارنها بالفقرة اللي في الملف، فأي إدخال جديد أو قفل جديد
بيخلّي الفقرة تتحدّث في نفس الكوميت.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "OPEN-DEFECTS.md"

_STATUS = re.compile(r"\s*[-\s]*\*?\*?(الحالة|Status)\*?\*?\s*:?\s*(.+)")
#: بند العيب بادئته كود: `DF-12` أو `XSRC-3`. العناوين التانية في الملف قرارات
#: (`DEC-`) وجولات مراجعة وجداول، وعدّها كعيوب كان بيخلي الرقم 238 وهو 232.
_DEFECT = re.compile(r"^(DF|XSRC)-[A-Z0-9]+-?\d*")
#: «مرفوض بقراري» بند مقفول: القرار هو الحل، مش شغل لسه.
_CLOSED = ("اتصلح", "مقفول", "مرفوض")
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


def entries(text: str | None = None) -> list[tuple[str, str | None]]:
    """كود كل عيب وحالته، بترتيب الملف — عشان الفقرة تعدّ وتسمّي في نفس الوقت."""
    text = DOC.read_text(encoding="utf-8") if text is None else text
    out: list[tuple[str, str | None]] = []
    pending = False
    for line in text.splitlines():
        if line.startswith("## "):
            title = line[3:].strip()
            if _DEFECT.match(title):
                out.append((title.split()[0], None))
                pending = True
            else:
                pending = False
            continue
        if pending:
            match = _STATUS.match(line)
            if match:
                out[-1] = (out[-1][0], match.group(2).strip())
                pending = False
    return out


#: الفقرة اللي بتتولّد. أي تعديل في شكلها لازم يتعدّل معاها الاختبار اللي بيقارنها.
#: بادئة السطر «العدّ» بس، من غير تاريخ: السطر كان بيبدأ بتاريخ اليوم (UTC)،
#: فأي تشغيل بعد نص الليل بيفشل الاختبار من غير أي عيب حقيقي (2026-12-20).
_PARAGRAPH = re.compile(r"^العدّ .*$", re.M)


def paragraph(text: str | None = None) -> str:
    """سطر العدّ كامل، مولّد من الملف نفسه — مفيش رقم مكتوب بإيد."""
    text = DOC.read_text(encoding="utf-8") if text is None else text
    numbers = counts(text)
    rows = entries(text)
    partial = [
        code
        for code, status in rows
        if status
        and classify(status) == "open"
        and any(word in status or word in status.lower() for word in _PARTIAL)
    ]
    neither = [code for code, status in rows if classify(status) == "neither"]
    line = (
        "العدّ (مولّد بـ`scripts/count_open_defects.py`): "
        f"**{numbers['entries']} إدخال** — **{numbers['closed']} مقفول**، "
        f"**{numbers['open']} مفتوح**، **{numbers['neither']}** بلا حالة"
    )
    if neither:
        line += f" ({'، '.join(neither)})"
    line += "."
    if partial:
        line += f" ومن الـ{numbers['open']} مفتوح، **{len(partial)}** جزئي: {' · '.join(partial)}."
    return line


def write(text: str | None = None) -> str:
    """استبدل فقرة العدّ في الملف بسطر مولّد، وارجع النص الجديد."""
    text = DOC.read_text(encoding="utf-8") if text is None else text
    fresh = paragraph(text)
    if not _PARAGRAPH.search(text):
        raise SystemExit("فقرة العدّ مش موجودة في docs/OPEN-DEFECTS.md")
    return _PARAGRAPH.sub(lambda _match: fresh, text, count=1)


def classify(status: str | None) -> str:
    """حالة البند: مقفول، مفتوح، أو بلا حالة.

    الترتيب مقصود: الجزئي قبل المقفول («اتصلح جزئيًا» فيه كلمة «اتصلح»)،
    والمقفول قبل المفتوح، وأي كلمة مش معروفة بتسيب البند «بلا حالة» عشان
    تبان وتتصلح في الملف نفسه.
    """
    if status is None:
        return "neither"
    lowered = status.lower()
    # A line that opens with the word says what it is: «مفتوح — … اتصلحت العناوين
    # وفاضل حقلين» is open, and the closed-word inside it is describing a part that
    # got done. Reading the words in tuple order made that line closed, and made
    # «**مفتوح بحدود أضيق**» closed too (31 December 2026).
    opening = status.lstrip("*").strip().lower()
    if opening.startswith(_OPEN) or opening.startswith("open"):
        return "open"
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
    if "--write" in sys.argv[1:]:
        DOC.write_text(write(), encoding="utf-8")
        print(paragraph())
        raise SystemExit(0)
    if "--check" in sys.argv[1:]:
        # الفقرة أرتيفاكت مولّد: تتقارن بالملف، ومفيش «اكتبها بالإيد».
        current = DOC.read_text(encoding="utf-8")
        expected = write()
        if current != expected:
            print(
                "the OPEN-DEFECTS paragraph does not match the file it is generated from: "
                "run scripts/count_open_defects.py --write"
            )
            raise SystemExit(1)
        print("the OPEN-DEFECTS paragraph matches the file")
        raise SystemExit(0)
    numbers = counts()
    print(
        "entries={entries} closed={closed} open={open} partial={partial} neither={neither}".format(
            **numbers
        )
    )
