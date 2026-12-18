"""المحرّك بياخد الرقم الخام من الملف، والجدول كله أو يقول إنه عيّنة.

عيبان اتقفلوا هنا، والاتنين كانوا بيغيّروا النتيجة في صمت:

1. `_rows()` كانت بتقرا `DisplayRole` — يعني **الرقم بعد التقريب بخانتين** —
   وبعدها تحوّله رقم تاني. مجموع ٣ صفوف × 1234.5678 كان بيطلع 3703.70 بدل
   3703.7034، و0.0049 كان بيوصل 0.00.
2. `SAMPLE_ROWS` كانت بتخلي المحرك يشتغل على أول ٥٠٠ صف، والجدول كله قدام
   المستخدم، من غير أي سطر يقول كده.

التستات دي بتقيس الحد الفاصل: اللي بيوصل المحرك بالحرف، واللي بيظهر على الشاشة.
"""

from __future__ import annotations

import os

import duckdb
import pytest
from PySide6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.datasci.baseline import SplitError, time_split
from omni.engines.adapters import run_engine
from omni.ui.grid import DuckTableModel
from omni.ui.shell import engines_panel
from omni.ui.shell.engines_panel import EnginesPanel

pytestmark = pytest.mark.usefixtures("app")


@pytest.fixture(scope="module")
def app():
    """QApplication واحدة للاختبارات دي، لأن التبويب ويدجت حقيقي."""
    return QApplication.instance() or QApplication([])


def _model(groups: int, amount: float, other: float, pairs: int) -> DuckTableModel:
    """جدول فيه عمود نصي وعمود مبلغ: صفوف من رقم، وصفوف من رقم تاني."""
    connection = duckdb.connect()
    connection.execute("CREATE TABLE src (وصف VARCHAR, مبلغ DOUBLE)")
    rows = [("س", amount)] * groups + [("ص", other)] * pairs
    connection.executemany("INSERT INTO src VALUES (?, ?)", rows)
    return DuckTableModel(connection, "src")


def _panel() -> EnginesPanel:
    """التبويب على الجدول اللي فيه 1234.5678 و0.0049."""
    return EnginesPanel(_model(3, 1234.5678, 0.0049, 3), "light")


def test_a_four_decimal_number_reaches_the_engine_verbatim() -> None:
    """الرقم بـ٤ خانات عشرية بيوصل المحرك زي ما هو، والمجموع بيطلع بالحرف.

    الضابط السالب: القراءة من نص العرض بترجّع `3703.70` و`0.00`، فالتست بيسقط.
    """
    panel = _panel()
    rows = panel._rows()
    assert [str(row[1]) for row in rows] == ["1234.5678"] * 3 + ["0.0049"] * 3

    result = run_engine("aggregate", panel._columns(), rows)
    assert result.rows[0] == ("س", "3", "3703.7034", "1234.5678")
    assert result.rows[1] == ("ص", "3", "0.0147", "0.0049")


def test_a_result_over_part_of_the_table_says_so(monkeypatch) -> None:
    """لما المحرك يشتغل على جزء، الشاشة بتقول كام صف من إجمالي كام."""
    monkeypatch.setattr(engines_panel, "FULL_ROWS", 4)
    panel = _panel()
    key = panel.picker.findData("aggregate")
    assert key >= 0
    panel.picker.setCurrentIndex(key)
    result = panel.run_selected()
    assert result is not None
    shown_notes = panel.notes.text()
    assert "4" in shown_notes
    assert "6" in shown_notes
    assert "20,000" not in shown_notes


def test_a_result_over_the_whole_table_says_nothing_extra() -> None:
    """الجدول اللي كله اتقرا مفيش عليه سطر تحذير — التحذير مش زينة ثابتة."""
    panel = _panel()
    key = panel.picker.findData("aggregate")
    panel.picker.setCurrentIndex(key)
    assert panel.run_selected() is not None
    assert "صف من إجمالي" not in panel.notes.text()


def test_the_exported_file_carries_the_sample_warning(monkeypatch, tmp_path) -> None:
    """الملف المصدَّر بيحمل نفس التحذير، لأن اللي يفتحه بعدين مش شايف الشاشة."""
    monkeypatch.setattr(engines_panel, "FULL_ROWS", 4)
    panel = _panel()
    key = panel.picker.findData("aggregate")
    panel.picker.setCurrentIndex(key)
    assert panel.run_selected() is not None
    target = tmp_path / "result.csv"
    assert panel.export_result(str(target)) is not None
    lines = target.read_text(encoding="utf-8-sig").splitlines()
    # العناوين أول صف زي أي CSV، والتحذير آخر صف بعد سطر فاضي.
    assert lines[0] == ",".join(panel._result.columns)
    assert lines[-2] == ""
    assert lines[-1].startswith("# ")
    assert "4" in lines[-1]
    assert "6" in lines[-1]
    assert not any(line.startswith("#") for line in lines[:-1])


def test_the_baseline_split_takes_a_float_fraction() -> None:
    """`test_fraction=0.2` عادي مش استثناء: الـAPI بتقرا الـfloat اللي اتكتب."""
    rows = [{"ts": day} for day in range(1, 11)]
    split = time_split(rows, test_fraction=0.2)
    assert split.to_dict()["test_rows"] == 2


def test_a_non_finite_fraction_is_still_refused() -> None:
    """الـNaN واللانهاية مالهمش صورة عشرية مضبوطة، فبيترفضوا برسالة مفهومة."""
    rows = [{"ts": day} for day in range(1, 11)]
    with pytest.raises(SplitError, match="finite"):
        time_split(rows, test_fraction=float("nan"))
