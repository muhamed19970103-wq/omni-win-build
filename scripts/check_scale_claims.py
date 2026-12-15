"""قاعدة ١٥ ديسمبر ٢٠٢٦: رقم ١٠٠ مليون مايطلعش في واجهة أو نص للمستخدم بلا مساره.

ملفات المكتب ١٠٤–١٠٦ صف، و١٠٠ مليون رقم مسار البث وحده. أي سطر عربي في `src/omni`
بيذكر الرقم لازم يذكر معاه «بث» أو `stream`، وإلا السطر بيدّعي قدرة على المسار اللي
مش بيشيلها. الأرقام في `docs/` و`register` مش داخلة هنا: دي بتتراجع بمراجعة السجل.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: كل الطرق اللي الرقم بيتكتب بيها في نص عربي.
PATTERNS = (
    "100_000_000",
    "100,000,000",
    "100000000",
    "100 million",
    "١٠٠ مليون",
    "100 مليون",
)

#: الكلمة اللي لازم تبان في نفس السطر مع الرقم.
PATH_WORDS = ("بث", "stream")

ARABIC = re.compile(r"[\u0600-\u06ff]")


def claim_problem(line: str) -> str | None:
    """The problem with one line, or ``None`` when the line is fine."""
    if not any(pattern in line for pattern in PATTERNS):
        return None
    if not ARABIC.search(line):
        return None  # كود إنجليزي: التعريف الثابت مش ادعاء
    if any(word in line for word in PATH_WORDS):
        return None
    return "الرقم ١٠٠ مليون في سطر عربي من غير ما يذكر مسار البث"


def scan(root: Path = ROOT / "src" / "omni") -> list[str]:
    """Every offending ``path:line: text`` under ``root``."""
    problems: list[str] = []
    for path in sorted(root.rglob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            problem = claim_problem(line)
            if problem is not None:
                problems.append(f"{path.relative_to(ROOT)}:{number}: {problem}: {line.strip()}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail on any offending line")
    parser.parse_args(argv)
    problems = scan()
    for problem in problems:
        print(problem)
    if problems:
        print(f"\n{len(problems)} سطر بيذكر ١٠٠ مليون من غير مسار البث")
        return 1
    print("كل سطر بيذكر ١٠٠ مليون بيقول إنه مسار بث")
    return 0


if __name__ == "__main__":
    sys.exit(main())
