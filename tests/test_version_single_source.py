"""رقم النسخة مصدره واحد: `pyproject.toml` — ومفيش رقم مكتوب بالإيد في الوركفلو.

رقم في مكانين بيفضل واحد منهم غلط، والغلط بيوصل لمحمد في اسم الملف المثبّت.
"""

from __future__ import annotations

import re
from pathlib import Path

import omni

REPO = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((REPO / ".github" / "workflows").glob("*.yml"))


def _pyproject_version() -> str:
    """الرقم اللي في `pyproject.toml`."""
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    found = re.search(r'^version = "([^"]+)"', text, re.MULTILINE)
    assert found is not None, "pyproject.toml has no version line"
    return found.group(1)


def test_the_program_reports_the_version_pyproject_declares() -> None:
    """`omni.__version__` و`pyproject.toml` رقم واحد مش رقمين."""
    assert omni.__version__ == _pyproject_version()


def test_no_workflow_hardcodes_a_version_to_compare_against() -> None:
    """مفيش وركفلو بيقارن `--version` برقم مكتوب بالإيد — بيقراه من pyproject."""
    offenders: list[str] = []
    pattern = re.compile(r"OmniAnalyzer\s*\\?\.?\s*[0-9]\\?\.[0-9]")
    for workflow in WORKFLOWS:
        for number, line in enumerate(workflow.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            if pattern.search(line):
                offenders.append(f"{workflow.name}:{number}: {line.strip()}")
    assert offenders == [], "\n".join(offenders)


def test_every_workflow_that_checks_the_version_reads_it_from_pyproject() -> None:
    """أي وركفلو بيتأكد من `--version` بيقرا الرقم من `pyproject.toml`."""
    readers = [
        workflow.name
        for workflow in WORKFLOWS
        if "--version" in workflow.read_text(encoding="utf-8")
        and "pyproject.toml" in workflow.read_text(encoding="utf-8")
        and "version = " in workflow.read_text(encoding="utf-8")
    ]
    checkers = [
        workflow.name
        for workflow in WORKFLOWS
        if re.search(r"-notmatch\s+.*OmniAnalyzer", workflow.read_text(encoding="utf-8"))
    ]
    assert checkers, "مفيش وركفلو بيتأكد من --version — التست ده فقد موضوعه"
    missing = [name for name in checkers if name not in readers]
    assert missing == [], f"وركفلوهات بتقارن --version من غير ما تقرا الرقم: {missing}"
