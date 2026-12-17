"""كل عيب «مفتوح» في OPEN-DEFECTS: التست اللي بيشاور عليه موجود فعلًا.

السجل بيدّعي إن كل عيب مفتوح معاه تست بيفتح عليه. السكربت ده بيقيس الدعوة:
كل مسار تست مذكور في مدخل مفتوح لازم يكون موجود في الشجرة، وكل اسم تست
مذكور بعد `::` لازم يكون موجود جوه الملف. وبيطبع عدّاد: كام مدخل مفتوح
بيشاور على تست وكام لأ — الرقم ده هو اللي لازم ينزل، مش يطلع.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEFECTS = REPO / "docs" / "OPEN-DEFECTS.md"
#: خط الأساس: أعلى عدد مسموح من العيوب المفتوحة اللي من غير تست. الرقم ده
#: بينزل بس — عيب مفتوح جديد بلا تست بيرفعه، والبوابة بترفض.
BASELINE = REPO / "docs" / "open-defects-without-tests.baseline"
OPEN = "الحالة: مفتوح"
ENTRY = re.compile(r"^## (DF-[0-9A-Za-z]+)", re.MULTILINE)
TEST_PATH = re.compile(r"(tests/[\w./-]+\.py)")
TEST_NAME = re.compile(r"(tests/[\w./-]+\.py)::(\w+)")


def entries(text: str) -> list[tuple[str, str]]:
    """(اسم العيب، نصه) لكل مدخل في الملف."""
    marks = [(match.group(1), match.start()) for match in ENTRY.finditer(text)]
    found: list[tuple[str, str]] = []
    for index, (name, start) in enumerate(marks):
        end = marks[index + 1][1] if index + 1 < len(marks) else len(text)
        found.append((name, text[start:end]))
    return found


def check() -> int:
    """اطبع المشاكل، وارجع 1 لو فيه إشارة تست مش موجودة."""
    text = DEFECTS.read_text(encoding="utf-8")
    problems: list[str] = []
    open_entries = 0
    with_test = 0
    for name, body in entries(text):
        if OPEN not in body:
            continue
        open_entries += 1
        cited = TEST_PATH.findall(body)
        if cited:
            with_test += 1
        for path in sorted(set(cited)):
            target = REPO / path
            if not target.is_file():
                problems.append(f"{name}: يشاور على تست مش موجود: {path}")
        for path, test in sorted(set(TEST_NAME.findall(body))):
            target = REPO / path
            if not target.is_file():
                continue  # اتقال فوق
            if f"def {test}(" not in target.read_text(encoding="utf-8"):
                problems.append(f"{name}: يقول {path}::{test} والاسم مش موجود في الملف")
    without = open_entries - with_test
    print(f"open entries: {open_entries} · citing a test: {with_test} · without: {without}")
    for problem in problems:
        print(f"  {problem}", file=sys.stderr)
    allowed = _baseline()
    if allowed is None:
        print(f"خط الأساس مش موجود: {BASELINE.name} — لازم رقم مكتوب", file=sys.stderr)
        return 1
    if without > allowed:
        print(
            f"عيب مفتوح جديد بلا تست: كان {allowed} وبقى {without}."
            " اكتب التست اللي بيفتح على العيب، أو اقفل العيب — مفيش رفع لخط الأساس.",
            file=sys.stderr,
        )
        return 1
    if without < allowed:
        print(
            f"خط الأساس {allowed} والواقع {without} — نزّل الرقم في {BASELINE.name} عشان ما يترجعش.",
            file=sys.stderr,
        )
    return 1 if problems else 0


def _baseline() -> int | None:
    """أعلى عدد مسموح من العيوب المفتوحة بلا تست، أو None لو الملف مش رقم."""
    if not BASELINE.is_file():
        return None
    text = BASELINE.read_text(encoding="utf-8").strip()
    return int(text) if text.isdigit() else None


if __name__ == "__main__":
    raise SystemExit(check())
