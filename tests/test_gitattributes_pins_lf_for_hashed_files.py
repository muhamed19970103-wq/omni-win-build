"""البصمات المحسوبة على الملفات لازم تفضل نفس البايتات على أي منصة.

`config/packs/*.json` و`rules/jurisdictions/**/SOURCES.md` و`docs/sources/**` و
`docs/prompts-18-verbatim.md` كلها ملفات بتتحسب بصمة `sha256` ليها وبتتقارن
بالشجرة. لو git حوّل نهايات السطور على ويندوز (`CRLF`)، البصمة تتغيّر والاختبار
يفشل على ويندوز وهو سليم على لينكس — ده اللي حصل فعلًا (DF-259).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: ملفات بتتحسب بصمتها وبتتقارن بالشجرة.
HASHED = (
    "config/packs/accounting-eg-2026.json",
    "config/packs/eg-vat-2026.json",
    "docs/prompts-18-verbatim.md",
    "docs/sources/eg-income-art27-fahmqanon-2026-12-11.md",
    "rules/jurisdictions/EG/SOURCES.md",
)


def _attr(name: str, path: str) -> str:
    result = subprocess.run(  # noqa: S603 - git المحلي، مش input من برّه
        [shutil.which("git") or "git", "check-attr", name, "--", path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.rsplit(": ", 1)[-1].strip()


def test_every_hashed_file_is_checked_out_with_lf() -> None:
    """`eol: lf` لكل ملف بتتحسب بصمته — على أي منصة."""
    missing = [path for path in HASHED if not (ROOT / path).is_file()]
    assert not missing, f"ملفات مذكورة في الاختبار مش في الشجرة: {missing}"
    wrong = {path: _attr("eol", path) for path in HASHED if _attr("eol", path) != "lf"}
    assert not wrong, f"ملفات بتتحسب بصمتها ومش مثبّتة على LF: {wrong}"


def test_the_golden_files_keep_their_own_rules() -> None:
    """الاستثناءات القديمة ما اتغيّرتش: الـJSON نصّي، والـPNG باينري."""
    assert _attr("text", "tests/golden/report_golden.json") == "set"
    assert _attr("eol", "tests/golden/report_golden.json") == "lf"
    assert _attr("text", "tests/golden/viz/bar.png") == "unset"


def test_the_working_tree_is_not_crlf() -> None:
    r"""الشجرة الحالية نفسها: مفيش `\r\n` في الملفات اللي بتتحسب بصمتها."""
    offenders = [path for path in HASHED if b"\r\n" in (ROOT / path).read_bytes()]
    assert not offenders, f"ملفات فيها CRLF: {offenders}"
