"""DF-104: ضغط الذاكرة بيتقال في الشريط، ومش بيمنع فتح أي حاجة.

قرار محمد بالحرف: «متخلّيهاش رفض — خلّيها تحذير واضح مع اختيار «افتح على
مسؤوليتي»». الاختبار ده بيقيس الحاجتين: إن السطر بيظهر بالكلام الصح، وإن
النافذة وهي في أقصى ضغط لسه بتعرض بياناتها وكل زرار فيها شغال.
"""

from __future__ import annotations

import os

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.storage.budget import LEVEL_HARD, LEVEL_OK, LEVEL_SOFT, MemoryBudgetManager, pressure_note
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

MIB = 1024 * 1024

#: كلام رفض — لو ظهر في نص التحذير يبقى القرار اتكسر.
REFUSAL_WORDS = ("ممنوع", "مش هينفع", "لا يمكن", "هيتقفل", "الملف مقفول")


@pytest.fixture(scope="module", autouse=True)
def app():
    return create_app([])


def test_nothing_is_said_when_memory_is_fine() -> None:
    assert pressure_note(LEVEL_OK) == ""


@pytest.mark.parametrize("level", [LEVEL_SOFT, LEVEL_HARD])
def test_the_warning_says_the_cost_not_a_refusal(level: str) -> None:
    note = pressure_note(level)
    assert note, f"مفيش تحذير عند {level}"
    for word in REFUSAL_WORDS:
        assert word not in note, f"نص {level} فيه كلمة رفض: {word}"


def test_the_hard_warning_offers_opening_anyway() -> None:
    assert "على مسؤوليتك" in pressure_note(LEVEL_HARD)


def test_hard_pressure_slows_the_work_and_does_not_stop_it() -> None:
    manager = MemoryBudgetManager(limit_bytes=100 * MIB, probe=lambda: 99 * MIB)
    assert manager.level() == LEVEL_HARD
    assert manager.fetch_share == 0.25, "لازم يقلّل الدفعة، مش يوقف الشغل"


def test_the_window_shows_the_line_and_keeps_working(monkeypatch: pytest.MonkeyPatch) -> None:
    """نافذة حقيقية في أقصى ضغط: السطر ظاهر، والجدول لسه فيه صفوفه."""
    frame = pd.DataFrame({"قيمة": [float(row) for row in range(12)]})
    connection = duckdb.connect()
    connection.register("src", frame)
    win = main_window(DuckTableModel(connection, "src"), dataset_label="اختبار", with_shell=True)
    try:
        win._memory_budget = MemoryBudgetManager(limit_bytes=100 * MIB, probe=lambda: 99 * MIB)
        win.refresh_memory_note()
        label = getattr(win, "memory_label", None)
        assert label is not None, "سطر التحذير مش ظاهر في الشريط"
        assert label.text() == pressure_note(LEVEL_HARD)
        assert win.grid.model().rowCount() == 12, "الجدول اتفضّى — ده رفض مش تحذير"
        assert win.tabs.count() > 0

        # ولما الضغط يروح، السطر يختفي.
        win._memory_budget = MemoryBudgetManager(limit_bytes=100 * MIB, probe=lambda: 1 * MIB)
        win.refresh_memory_note()
        assert getattr(win, "memory_label", None) is None
    finally:
        win.close()
