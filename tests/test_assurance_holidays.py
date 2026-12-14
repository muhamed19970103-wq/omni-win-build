"""The holiday code does what `docs/signoff/audit-holidays.md` says it does.

What this proves: every stored page still hashes to its recorded digest, a year with
no stored document is reported as uncovered rather than filled in from a guess, a year
whose decisions are known but not stored is not called uncovered, and each stored day
is graded by the source actually behind it.

What this does not prove: that any holiday in the list is legally a holiday. That rests
on the published decision itself, and the record stays `unreviewed` until a person
compares it.
"""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

import pytest

from omni.assurance import holidays

COVERED_YEAR = 2026
KNOWN_ONLY_YEAR = 2025
NO_YEAR = 2031


def test_the_stored_pages_still_hash_to_their_recorded_digest() -> None:
    """The year with stored documents matches its digests, and it has days to show."""
    assert holidays.source_sha256_matches(COVERED_YEAR) is True
    assert len(holidays.official_holidays(COVERED_YEAR)) == 21


def test_one_changed_byte_makes_the_digest_check_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Negative control: the check recomputes the digest, it does not just return True."""
    stored = tmp_path / "data"
    shutil.copytree(holidays.DATA, stored)
    monkeypatch.setattr(holidays, "DATA", stored)

    assert holidays.source_sha256_matches(COVERED_YEAR) is True

    target = stored / holidays.SOURCES[COVERED_YEAR]["file"]
    target.write_bytes(target.read_bytes() + b"\n")

    assert holidays.source_sha256_matches(COVERED_YEAR) is False


def test_a_year_with_no_stored_document_is_reported_as_uncovered() -> None:
    """An uncovered year says so; it is never filled in from the year before."""
    assert holidays.official_holidays(NO_YEAR) == ()
    said = holidays.coverage(NO_YEAR)
    assert said.startswith("غير مغطاة"), said


def test_a_known_but_unstored_year_is_not_called_uncovered() -> None:
    """A decision that exists and is missing here reads as partial, with the decision named."""
    said = holidays.coverage(KNOWN_ONLY_YEAR)
    assert said.startswith("مغطاة جزئيًا"), said
    assert "294" in said, said
    assert holidays.official_holidays(KNOWN_ONLY_YEAR) == ()


def test_every_stored_day_is_graded_by_the_source_behind_it() -> None:
    """Two of the year's days rest on a gazette decision; the rest on the lower-grade page."""
    counted = holidays.grades(COVERED_YEAR)
    assert counted[holidays.GRADE_GAZETTE] == 2
    assert sum(counted.values()) == len(holidays.official_holidays(COVERED_YEAR))
    assert holidays.grade_for(date(2026, 1, 7)) == holidays.GRADE_GAZETTE
    assert holidays.grade_for(date(2026, 3, 19)) == holidays.GRADE_PRESIDENCY
    assert holidays.coverage(COVERED_YEAR).startswith("مغطاة جزئيًا"), holidays.coverage(
        COVERED_YEAR
    )


def test_without_a_gazette_decision_the_year_falls_to_the_lower_grade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Negative control: the grade follows the retrieved decisions, not a fixed label."""
    monkeypatch.setattr(holidays, "DECISIONS", {})

    assert holidays.grades(COVERED_YEAR).get(holidays.GRADE_GAZETTE, 0) == 0
    assert holidays.coverage(COVERED_YEAR) == ("مغطاة بمصدر أدنى درجة فقط (صفحة رئاسة الجمهورية)")
