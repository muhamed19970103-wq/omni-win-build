"""The docs a person builds from do not carry a number that stopped being true.

DF-177 (12 December 2026): `docs/dev/guide.md` and `docs/START-HERE.md` said
`ruff check` was `All checks passed!`, `ruff format --check` covered 739 files and
the suite collected 4820 tests with 11 errors — all measured on an older tree.
Run reports under `docs/00-phase*.md` quote the day's numbers on purpose and are
not touched here; the living docs are.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVING = [
    ROOT / "README.md",
    ROOT / "README-BUILD.md",
    ROOT / "CI.md",
    ROOT / "docs" / "START-HERE.md",
]
LIVING += sorted((ROOT / "docs" / "dev").glob("*.md"))
LIVING += sorted((ROOT / "docs" / "user").glob("*.md"))
#: Claims that were true once and are not any more. Each one names what replaced it.
STALE = {
    "All checks passed": "ruff check has findings; DF-313 is open",
    "739 files already formatted": "ruff format --check counts files on the current tree",
    "4820 tests collected": "the collected count depends on the installed extras",
}
MEASURED = re.compile(r"آخر قياس مسجّل")


def test_no_living_doc_repeats_a_claim_that_stopped_being_true() -> None:
    found: list[str] = []
    for doc in LIVING:
        if not doc.exists():
            continue
        for number, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), start=1):
            for claim, why in STALE.items():
                if claim in line:
                    found.append(f"{doc.relative_to(ROOT)}:{number} · «{claim}» — {why}")
    assert found == [], " · ".join(found)


def test_every_measurement_block_names_the_commit_it_was_taken_at() -> None:
    missing: list[str] = []
    for doc in LIVING:
        if not doc.exists():
            continue
        lines = doc.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if not MEASURED.search(line):
                continue
            window = " ".join(lines[index : index + 3])
            if "كوميت" not in window and "رن `" not in window:
                missing.append(f"{doc.relative_to(ROOT)}:{index + 1}")
    assert missing == [], "بلوكات قياس من غير كوميت أو رقم رن: " + " · ".join(missing)
