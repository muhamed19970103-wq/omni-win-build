"""مفيش موديول جديد بلا طريق للمستخدم من غير ما حد ياخد باله.

DF-164 (١٢ ديسمبر ٢٠٢٦): ٨٢ موديول كانت موجودة في الشجرة ومالهاش طريق من شاشة
أو أمر، والسجل كان بيعدّها «خلص». القاعدة من هنا ورايح: القايمة اللي في
`docs/access-map-orphans.baseline` هي المسموح، وأي موديول جديد مالوش طريق بيسقط
التست؛ ولما موديول يتوصل بيتشال من القايمة في نفس الكوميت، فالتقدّم بيبان.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs" / "access-map-orphans.baseline"


def _orphans() -> set[str]:
    sys.path.insert(0, str(ROOT / "scripts"))
    import access_map  # noqa: PLC0415 - the script is the tool, loaded on demand

    report = access_map.build(ROOT)
    return {row["module"] for row in report["orphan_rows"]}


def _baseline() -> set[str]:
    return {
        line.strip()
        for line in BASELINE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    }


def test_a_new_unreachable_module_fails_the_suite() -> None:
    new = sorted(_orphans() - _baseline())
    assert new == [], f"موديولات جديدة مالهاش طريق من شاشة أو أمر: {new}"


def test_the_baseline_does_not_keep_modules_that_got_a_path() -> None:
    """القايمة بتتقلّص: الموديول اللي اتوصل بيتشال منها في نفس الكوميت."""
    stale = sorted(_baseline() - _orphans())
    assert stale == [], f"دول بقى لهم طريق، شيلهم من {BASELINE.name}: {stale}"
