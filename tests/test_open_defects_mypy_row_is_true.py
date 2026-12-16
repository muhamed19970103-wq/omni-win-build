"""DF-20 / DF-255: أرقام صف mypy في `docs/OPEN-DEFECTS.md` لازم تكون هي الصح.

الصف كان بيعكس الرقمين: «66 errors حسب ملخص mypy · السكربت بيعدّ 62 · السقف
66/19»، والواقع على `67c83bf` إن `python -m mypy` نفسه بيقول 62، و66 هو السقف
المسجّل في `ci/mypy-baseline.txt`. حد يقرا الصف كان هيدوّر على فرق مش موجود.

الحارس هنا بيمسك القلب: السقف اللي في الصف لازم يكون سقف الملف، والدين لازم
يكون أقل من السقف، والرقم اللي في DF-255 لازم يكون نفسه اللي في صف البوابة.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "OPEN-DEFECTS.md"
BASELINE = ROOT / "ci" / "mypy-baseline.txt"

#: صف البوابة اللي بيتكلم عن أخطاء الأنواع في الشجرة كلها.
ROW_PATTERN = re.compile(r"^\| Type errors, whole tree \(DF-20\) \|.*$", re.M)
DEBT_PATTERN = re.compile(r"الدين الحالي \*\*(\d+)\*\*")
CAP_PATTERN = re.compile(r"السقف المسجّل \*\*(\d+)/(\d+)\*\*")


def baseline_cap() -> tuple[int, int]:
    """(السقف، عدد الملفات) من `ci/mypy-baseline.txt`.

    الملف: سطر `# total<TAB>66` بعدد الأخطاء المسجّلة، وبعده سطر لكل ملف فيه
    أخطاء. عدد الملفات هو عدد السطور دي، مش رقم مكتوب في الهيدر.
    """
    lines = BASELINE.read_text(encoding="utf-8").splitlines()
    total = None
    files = 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            match = re.match(r"#\s*total\s+(\d+)", stripped)
            if match:
                total = int(match.group(1))
            continue
        if stripped:
            files += 1
    if total is None:
        raise AssertionError("ci/mypy-baseline.txt has no '# total N' line")
    return total, files


def row_problems(text: str) -> list[str]:
    """القلب والتناقض في صف البوابة؛ `text` بيتحدد في التستات بالتحكم السالب."""
    problems: list[str] = []
    row = ROW_PATTERN.search(text)
    if row is None:
        return ["the DF-20 gate row is gone"]
    line = row.group(0)
    debt = DEBT_PATTERN.search(line)
    cap = CAP_PATTERN.search(line)
    if debt is None:
        problems.append("the row does not state the current debt as «الدين الحالي **N**»")
    if cap is None:
        problems.append("the row does not state the recorded cap as «السقف المسجّل **N/M**»")
    if debt is None or cap is None:
        return problems
    recorded = (int(cap.group(1)), int(cap.group(2)))
    if recorded != baseline_cap():
        problems.append(
            f"the row says the cap is {recorded[0]}/{recorded[1]} but "
            f"ci/mypy-baseline.txt says {baseline_cap()[0]}/{baseline_cap()[1]}"
        )
    if int(debt.group(1)) > recorded[0]:
        problems.append(
            f"the row says the debt is {debt.group(1)}, above the cap {recorded[0]}: "
            "the two numbers are reversed"
        )
    return problems


def test_the_mypy_row_does_not_reverse_the_two_numbers() -> None:
    assert row_problems(DOC.read_text(encoding="utf-8")) == []


def test_the_df_255_entry_agrees_with_the_gate_row() -> None:
    """الرقم في DF-255 (إدخال العدّاد) والرقم في صف البوابة واحد."""
    text = DOC.read_text(encoding="utf-8")
    row = ROW_PATTERN.search(text)
    assert row is not None
    debt = DEBT_PATTERN.search(row.group(0))
    assert debt is not None
    entry = text.partition("## DF-255")[2].partition("## DF-254")[0]
    assert "مقفول" in entry, "DF-255 should say it is closed, not still open"
    assert f"بيقولوا {debt.group(1)}" in entry or f"{debt.group(1)} error" in entry, (
        "DF-255 does not name the same debt the gate row names"
    )


def test_a_reversed_row_is_refused() -> None:
    """التحكم السالب: الصف القديم (66 دين و62 سقف) لازم يحمرّ."""
    text = DOC.read_text(encoding="utf-8")
    reversed_row = (
        "| Type errors, whole tree (DF-20) | الدين الحالي **66** error في 19 ملف · "
        "السقف المسجّل **62/19** | `python -m mypy` | mypy 2.4.1 | 2026-12-13 |"
    )
    broken = ROW_PATTERN.sub(lambda _match: reversed_row, text, count=1)
    problems = row_problems(broken)
    assert any("reversed" in problem for problem in problems), problems
