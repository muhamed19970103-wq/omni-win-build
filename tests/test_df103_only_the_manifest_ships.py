"""DF-103: الحزمة بتشحن `source-manifest.json` بس من `docs/sources`.

القياس اللي سجّل العيب: `du -sb docs/sources` = **10,566,587 بايت** بتتحزّم كاملة،
وجوّاها `spc-cran-sixsigma-shewhart-constants.pdf` (vignette حزمة CRAN تحت GPL) و
`aicpa-mus-appendix-c.txt` (نص AICPA محمي)، والبرنامج مش بيقرا غير المانيفست.
"""

from __future__ import annotations

import re
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1] / "packaging" / "omnianalyzer.spec"


def test_the_whole_research_folder_is_not_shipped() -> None:
    text = SPEC.read_text(encoding="utf-8")
    shipped_dirs = re.findall(r'\(\s*str\(ROOT\s*/\s*"docs"\s*/\s*"sources"\s*\)\s*,', text)
    assert shipped_dirs == [], "المجلد كله بيتحزّم؛ المفروض المانيفست بس"


def test_the_manifest_itself_still_ships() -> None:
    text = SPEC.read_text(encoding="utf-8")
    assert re.search(r'"sources"\s*/\s*"source-manifest\.json"', text), (
        "المانيفست مش في الحزمة، وفحص السلامة المالية بيقراه وقت التشغيل"
    )


def test_the_manifest_exists_in_the_tree() -> None:
    manifest = SPEC.parents[1] / "docs" / "sources" / "source-manifest.json"
    assert manifest.is_file(), manifest
    assert manifest.stat().st_size > 0
