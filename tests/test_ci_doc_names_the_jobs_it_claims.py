"""`CI.md` بيسمّي لكل وركفلو الجوبات اللي جواه فعلًا.

DF-119 (١٢ ديسمبر ٢٠٢٦): الجدول في `CI.md` كان بيدّعي إن الليلية فيها فحص + سوك +
بنشمارك، والملف كان فيه جوب فازنج واحد. الأرقام دي القارئ بيبني عليها قرار «إيه
اللي بيرن لو حاجة باظت»، فلازم تتطابق مع `jobs:` في الملف نفسه.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
CI_DOC = ROOT / "CI.md"

_ROW = re.compile(r"^\|\s*`([\w.-]+\.yml)`\s*\|([^|]*)\|([^|]*)\|", re.MULTILINE)


def _jobs_of(path: Path) -> set[str]:
    """أسماء الجوبات تحت `jobs:` في ملف الوركفلو."""
    jobs: set[str] = set()
    inside = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("jobs:"):
            inside = True
            continue
        if inside:
            if line and not line.startswith(" "):
                break
            match = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)
            if match:
                jobs.add(match.group(1))
    return jobs


def _documented() -> dict[str, set[str]]:
    documented: dict[str, set[str]] = {}
    for name, _triggers, jobs in _ROW.findall(CI_DOC.read_text(encoding="utf-8")):
        documented[name] = set(re.findall(r"`([^`]+)`", jobs))
    return documented


def test_every_documented_workflow_exists() -> None:
    missing = [name for name in _documented() if not (WORKFLOWS / name).is_file()]
    assert missing == [], missing


def test_the_documented_jobs_are_the_jobs_in_the_file() -> None:
    wrong = []
    for name, documented in _documented().items():
        path = WORKFLOWS / name
        if not path.is_file():
            continue
        actual = _jobs_of(path)
        if documented != actual:
            wrong.append(f"{name}: CI.md says {sorted(documented)}, the file has {sorted(actual)}")
    assert wrong == [], wrong
