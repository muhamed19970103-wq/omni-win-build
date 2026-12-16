"""هل الشجرة دي مستودع بناء بشجرة واحدة (كوميت واحد) — سؤال واحد.

مستودع البناء العام بياخد **شجرة** الرأس بس، من غير تاريخ: `git archive` ←
`git init` ← كوميت واحد. وفيه تستات بتتحقق إن الكوميتات المذكورة في
`docs/START-HERE.md` و`docs/OPEN-DEFECTS.md` والسجل موجودة **في تاريخ المستودع**
— ودي مستحيلة في مستودع بشجرة واحدة، ومش عيب في المنتج: التاريخ الحقيقي في
المستودع الأصلي. الاختبارات دي بتتخطى هنا بعلّة مكتوبة، وبترجع تشتغل على أي
مستودع فيه تاريخ.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: علّة التخطي، واحدة عشان الرسالة تبقى زي بعضها في كل ملف.
REASON = "مستودع بناء بشجرة واحدة — الهيستوري في المستودع الأصلي"


def commit_count() -> int:
    """عدد الكوميتات في تاريخ الـHEAD، أو 0 لو مفيش تاريخ خالص."""
    try:
        result = subprocess.run(  # noqa: S603 - git المحلي، مش input من برّه
            [shutil.which("git") or "git", "rev-list", "--count", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):  # pragma: no cover - مش مستودع
        return 0
    text = result.stdout.strip()
    return int(text) if text.isdigit() else 0


def is_single_commit_tree() -> bool:
    """`True` لو المستودع كوميت واحد أو مفيش تاريخ — يعني شجرة بناء."""
    return commit_count() < 2
