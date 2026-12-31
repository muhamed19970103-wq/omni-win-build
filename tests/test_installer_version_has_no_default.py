"""The Windows packaging job may not invent a version when the gate summary is missing.

DF-182 (12 December 2026): `$version = "0.1.5"` sat under the packaging step as the
fallback, so a run whose gate summary was never written produced an installer named
`OmniAnalyzer-Setup-0.1.5.exe` and said nothing. The delivery workflow
(`public-build.yml`) already reads `pyproject.toml` and throws when the line is
missing; this keeps the Windows job honest too.
"""

from __future__ import annotations

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "windows.yml"
LITERAL = re.compile(r'(?m)^\s*\$version\s*=\s*"[^"]*"\s*$')


def test_the_packaging_version_is_never_a_hardcoded_default() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    found = LITERAL.findall(text)
    assert found == [], "نسخة المثبت ليها افتراضي مكتوب بالسليم: " + " · ".join(found)


def test_a_missing_version_stops_the_packaging_step() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "named no version" in text, "مفيش وقفة لما الملخص ما يقولش النسخة"
