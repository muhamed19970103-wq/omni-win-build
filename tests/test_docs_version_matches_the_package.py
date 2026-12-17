"""الوثائق التشغيلية بتقول الإصدار اللي البرنامج بيقوله فعلًا.

DF-172: خطوات التحقق في `START-HERE.md` و`dev/guide.md` كانت مكتوبة على `omni 0.1.8`
والإصدار الفعلي `0.1.10` — فالمستخدم بيدوّر على ناتج مش موجود. الرقم بيتولّد من
`omni.__version__`، والتست ده هو اللي بيمنع الرقم إنه يتخلّف تاني.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

import omni

ROOT = Path(__file__).resolve().parents[1]
#: الوثائق اللي بيتنفّذ منها التحقق. تقارير المراحل القديمة مش جزء منها: بتوصف
#: تاريخ، والرقم القديم فيها هو الصح.
OPERATIONAL = (ROOT / "docs" / "START-HERE.md", ROOT / "docs" / "dev" / "guide.md")

VERSION_LINE = re.compile(r"omni (\d+\.\d+\.\d+) \(engine \d+\.\d+\.\d+\)")


def _claims(path: Path) -> list[str]:
    return VERSION_LINE.findall(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", OPERATIONAL, ids=lambda p: p.name)
def test_every_expected_output_names_the_current_version(path: Path) -> None:
    claims = _claims(path)
    assert claims, f"{path.name} مابيقولش أي إصدار — التست مش بيقيس حاجة"
    wrong = sorted({claim for claim in claims if claim != omni.__version__})
    assert wrong == [], (
        f"{path.name} بيقول {wrong} والإصدار الفعلي {omni.__version__}: "
        "الرقم بيتكتب من الحزمة، مش بإيد"
    )


def test_the_installer_name_in_the_docs_is_not_a_pinned_old_number() -> None:
    """اسم مثبّت بإصدار قديم مسموح في سطر تاريخي بس (سطر بيشاور على BUILD-RECORD)."""
    stale = []
    for path in OPERATIONAL:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for found in re.findall(r"OmniAnalyzer-Setup-(\d+\.\d+\.\d+)\.exe", line):
                # سطر مقتبس (`>`) في بلوك «مصدر الأرقام» بيوصف بناء تاني
                # بالاسم، والاسم القديم فيه هو الصح — مش تعليمات للشجرة دي.
                historical = "BUILD-RECORD" in line or line.lstrip().startswith(">")
                if found == omni.__version__ or historical:
                    continue
                stale.append(f"{path.name}:{number}: {found}")
    assert stale == [], f"اسم مثبّت بإصدار قديم: {stale}"
