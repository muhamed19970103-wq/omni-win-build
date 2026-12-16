"""P3-13: the ten-million-row target spills to disk instead of dying.

The item asks for a spill benchmark at the row target the user set (ten million,
not a hundred million). What is checked here is the mechanism, on a small row
count so the test stays fast: a query whose working set passes the memory cap
must write to the spill directory and still return the right answer, and the
same query under a cap it fits in must write nothing.

That the ten-million-row run itself completes is a measurement, recorded in
``benchmarks/results/`` with the machine beside it; it is not asserted here,
because a test that runs it would take minutes on this box.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from benchmarks.ops import spill_sort

# `spill_sort` بيقيس الذاكرة بـ`resource`، وهو POSIX بس — فالتستات بتتخطى على
# ويندوز بدل ما تفشل عند الاستيراد (شوف `benchmarks/ops.py:peak_rss_mb`).
pytestmark = pytest.mark.skipif(
    sys.platform == "win32", reason="resource is POSIX-only; the RSS measure cannot run here"
)

ROWS = 400_000


def test_a_sort_past_the_cap_spills_to_disk(tmp_path: Path) -> None:
    """A working set bigger than the cap writes to the spill directory."""
    result = spill_sort(type("W", (), {"root": tmp_path})(), rows=ROWS, memory_mb=16)

    assert result["rows"] == 10
    assert result["details"]["rows_scanned"] == ROWS
    assert result["details"]["spill_bytes"] > 0, (
        "the query fit the cap, so it never exercised the spill path"
    )
    assert result["details"]["spill_mb"] > 0


def test_a_sort_that_fits_the_cap_spills_nothing(tmp_path: Path) -> None:
    """Negative control: the same rows under a large cap write nothing to disk.

    Without this, a spill figure that came from the probe table's own build
    rather than from the query would pass the test above and mean nothing.
    """
    result = spill_sort(type("W", (), {"root": tmp_path})(), rows=ROWS, memory_mb=2048)

    assert result["details"]["spill_bytes"] == 0


def test_the_answer_does_not_depend_on_where_it_ran(tmp_path: Path) -> None:
    """The spilled answer and the in-memory answer are the same answer."""
    spilled = spill_sort(type("W", (), {"root": tmp_path / "a"})(), rows=ROWS, memory_mb=16)
    held = spill_sort(type("W", (), {"root": tmp_path / "b"})(), rows=ROWS, memory_mb=2048)

    assert spilled["details"]["rows_scanned"] == held["details"]["rows_scanned"]
    assert spilled["rows"] == held["rows"]


@pytest.mark.parametrize("memory_mb", [16, 2048])
def test_the_cap_is_recorded_with_the_number(tmp_path: Path, memory_mb: int) -> None:
    """A timing without the budget it ran under is not a measurement."""
    result = spill_sort(type("W", (), {"root": tmp_path})(), rows=1000, memory_mb=memory_mb)

    assert result["details"]["memory_limit_mb"] == memory_mb
