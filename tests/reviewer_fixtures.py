"""قايمة خبراء مؤقتة للاختبارات: الملف المسلَّم مش فيه أسماء، فالتستات بتكتب قايمتها.

`config/reviewers.json` بيتشحن **فاضي** بقصد: الاسم اللي بيتطبع على تسجيل الحزمة
هو اسم المكتب اللي اشترى النسخة، ومكانه نسخة المستخدم مش الشجرة. الاختبارات اللي
محتاجة خبراء بتكتب قايمتها في مجلد مؤقت من هنا، فمفيش تست بيفترض أسماء في الملف
المسلَّم.
"""

from __future__ import annotations

import json
from pathlib import Path

__all__ = ["SAMPLE_NAMES", "SAMPLE_REVIEWERS", "write_reviewers"]

#: صفوف مكان في ملف مؤقت: المعرّفات ثابتة، والأسماء للعرض في التست بس.
SAMPLE_REVIEWERS: tuple[tuple[str, str, str], ...] = (
    ("reviewer-1", "خبير مثال أ", "Example reviewer A"),
    ("reviewer-2", "خبير مثال ب", "Example reviewer B"),
    ("reviewer-3", "خبير مثال ج", "Example reviewer C"),
)

SAMPLE_NAMES: tuple[str, ...] = tuple(name_ar for _, name_ar, _ in SAMPLE_REVIEWERS)


def write_reviewers(
    path: Path,
    entries: tuple[tuple[str, str, str], ...] = SAMPLE_REVIEWERS,
) -> Path:
    """اكتب قايمة خبراء في ``path`` وأرجع المسار.

    ``entries`` ثلاثيات (المعرّف، الاسم العربي، الاسم الإنجليزي)، وكلهم متوقفين
    زي الملف المسلَّم القديم، عشان التست يفعّل اللي محتاجه بنفسه.
    """
    body = {
        "schema": 1,
        "reviewers": [
            {"id": reviewer_id, "name_ar": name_ar, "name_en": name_en, "active": False}
            for reviewer_id, name_ar, name_en in entries
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
