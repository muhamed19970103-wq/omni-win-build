"""No test may prove a code sits inside a sentence a person reads.

DF-206b took «OMNI-EXT-017» out of the refusal sentence and put it in the
tooltip. Three tests kept asserting the code was in the status label, and the
next build failed on them: the tests were proving the old behaviour, so the fix
looked like a regression.

The rule is not «no code»; it is «a code may not cut a sentence». A code is
allowed as a trailing tag at the end of a line («مش قادر أفتح x — OMNI-IO-015»)
and banned in the middle of Arabic. A test proves the trailing shape with
``endswith``/``startswith``; ``assert "CODE" in some.text()`` proves only that
the code is somewhere, so it fails this guard.
"""

from __future__ import annotations

import re
from pathlib import Path

TESTS = Path(__file__).resolve().parent

#: A code the catalogue or the reader raises: OMNI-EXT-017, OMNI-RDR-077, DF-21.
CODE = re.compile(r"[\"']((?:OMNI-[A-Z]+-\d+)|(?:DF-\d+[a-z]?))[\"']")

#: Expressions that end up in front of a person, as opposed to a log or a tooltip.
SENTENCE = re.compile(r"\.text\(\)|\bstatus\b|\blabel\b|\bheadline\b|\bmessage\b")

#: Lines that ask for a code to be absent are the rule, not a violation.
ABSENT = re.compile(r"\bnot\s+in\b|assertNotIn")

#: The trailing-tag shape: the code at the very end (or the very start) of the line.
TRAILING = re.compile(r"endswith\(|startswith\(")


def _offending_lines() -> list[str]:
    found: list[str] = []
    for path in sorted(TESTS.glob("test_*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.lstrip().startswith(("assert", "self.assert")):
                continue
            if ABSENT.search(line) or not CODE.search(line):
                continue
            if not SENTENCE.search(line):
                continue
            if re.search(r"toolTip|tooltip|log|str\(|repr\(|\[\s*[\"']", line):
                continue
            if TRAILING.search(line):
                continue
            found.append(f"{path.name}:{number}: {line.strip()}")
    return found


def test_no_test_proves_a_code_sits_inside_a_sentence() -> None:
    offending = _offending_lines()
    assert not offending, (
        "these tests prove a code is somewhere in a sentence, not that it is a "
        "trailing tag; assert endswith/startswith instead, or assert its absence:\n"
        + "\n".join(offending)
    )
