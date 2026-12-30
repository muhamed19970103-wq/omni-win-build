"""Fail when a register row still calls a defect open after it was fixed.

The register lags the tree: on 14 December 2026 four rows said "not found" while the
artifact existed, and one row described a defect that had already been fixed. A stale
number already fails the gate; a stale claim about a defect should fail it the same way.

The rule is narrow on purpose: only a row that says a defect is open (`DF-12 مفتوح`,
`DF-12 — مفتوح`, «عيب مفتوح DF-12») is checked, because rows also cite a closed defect
as the reason a rule exists, and that is not a claim that it is still open.

    python scripts/check_register_staleness.py          # report and exit 1 on a stale row
    python scripts/check_register_staleness.py --check  # same, for the gate
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "docs" / "register" / "OMNI-PROMPTS-REGISTER-370-items.md"
DEFECTS = ROOT / "docs" / "OPEN-DEFECTS.md"

OPEN_STATUSES = ("جزئي", "ناقص", "لم يُختبر")
FIXED_WORDS = ("اتصلح", "مغلق")


def defect_status() -> dict[str, str]:
    """The last status line of every defect section."""
    text = DEFECTS.read_text(encoding="utf-8")
    # العيوب المنفصلة بتاخد لاحقة حرفية: `DF-08a` و`DF-08b` عيوب مستقلة عن
    # `DF-08`، وبلا اللاحقة في النمط كان قسم `DF-08` بيبلع الاتنين وبياخد آخر
    # سطر حالة فيهم — فبند مفتوح (`DF-08`) كان بيتقري مقفول عشان أخوه اتقفل.
    parts = re.split(r"^## (DF-\d+[a-z]?)", text, flags=re.M)
    status: dict[str, str] = {}
    for index in range(1, len(parts), 2):
        found = re.findall(r"الحالة:\s*([^\n]*)", parts[index + 1])
        status[parts[index]] = found[-1].strip() if found else ""
    return status


def open_claims(evidence: str) -> set[str]:
    """The defects this row itself calls open."""
    claimed = set()
    for match in re.finditer(r"(DF-\d+[a-z]?)[^\n]{0,40}", evidence):
        tail = evidence[match.start() : match.start() + 80]
        if "مفتوح" in tail:
            claimed.add(match.group(1))
    return claimed


def stale_rows() -> list[tuple[str, str, list[str]]]:
    """Rows whose open-status text claims a defect that the defects file calls fixed."""
    status = defect_status()
    offenders: list[tuple[str, str, list[str]]] = []
    for line in REGISTER.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| P"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        row, state, evidence = cells[0], cells[3], cells[4]
        if not state.startswith(OPEN_STATUSES):
            continue
        fixed = [
            defect
            for defect in open_claims(evidence)
            if defect in status and any(word in status[defect] for word in FIXED_WORDS)
        ]
        if fixed:
            offenders.append((row, state, sorted(fixed)))
    return offenders


def missing_commits() -> list[tuple[str, str, list[str]]]:
    """Rows citing a commit that is not in the repository."""
    offenders: list[tuple[str, str, list[str]]] = []
    for line in REGISTER.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| P"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        absent = []
        for sha in set(re.findall(r"`([0-9a-f]{7})`", cells[4])):
            found = subprocess.run(
                ["git", "cat-file", "-e", f"{sha}^{{commit}}"],
                cwd=ROOT,
                capture_output=True,
                check=False,
            )
            if found.returncode != 0:
                absent.append(sha)
        if absent:
            offenders.append((cells[0], cells[3], sorted(absent)))
    return offenders


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail on a stale row (the gate's mode)"
    )
    parser.parse_args(argv)
    problems = stale_rows() + missing_commits()
    if not problems:
        print("no register row claims a fixed defect or cites a missing commit")
        return 0
    for row, state, items in problems:
        print(f"{row} [{state}]: {', '.join(items)}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
