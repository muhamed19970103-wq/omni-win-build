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

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.datasci.baseline import SplitError, time_split
from omni.engines.adapters import run_engine
from omni.ui.grid import DuckTableModel
from omni.ui.shell import engines_panel
from omni.ui.shell.engines_panel import EnginesPanel


@pytest.fixture
def app():
    """QApplication واحدة للاختبارات دي، لأن التبويب ويدجت حقيقي."""
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def _model(groups: int, amount: float, other: float, pairs: int) -> DuckTableModel:
    """جدول فيه عمود نصي وعمود مبلغ: ٣ صفوف من رقم، و٣ من رقم تاني."""
    values = ",".join([f"('س', {amount})"] * groups + [f"('ص', {other})"] * pairs)
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE src AS SELECT * FROM (SELECT * FROM (VALUES " + values + ") AS t(وصف, مبلغ))"
    )
    return DuckTableModel(connection, "src")


def test_a_four_decimal_number_reaches_the_engine_verbatim(app) -> None:
    """الرقم بـ٤ خانات عشرية بيوصل المحرك زي ما هو، والمجموع بيطلع بالحرف.

    الضابط السالب: القراءة من نص العرض بترجّع `3703.70` و`0.00`، فالتست بيسقط.
    """
    panel = EnginesPanel(_model(3, 1234.5678, 0.0049, 3), "light")
    rows = panel._rows()
    assert [str(row[1]) for row in rows] == ["1234.5678"] * 3 + ["0.0049"] * 3

    result = run_engine("aggregate", panel._columns(), rows)
    assert result.rows[0] == ("س", "3", "3703.7034", "1234.5678"), result.rows[0]
    assert result.rows[1] == ("ص", "3", "0.0147", "0.0049"), result.rows[1]


def test_a_result_over_part_of_the_table_says_so(app, monkeypatch) -> None:
    """لما المحرك يشتغل على جزء، الشاشة بتقول كام صف من إجمالي كام."""
    monkeypatch.setattr(engines_panel, "FULL_ROWS", 4)
    panel = EnginesPanel(_model(3, 1234.5678, 0.0049, 3), "light")
    key = panel.picker.findData("aggregate")
    assert key >= 0
    panel.picker.setCurrentIndex(key)
    result = panel.run_selected()
    assert result is not None
    shown_notes = panel.notes.text()
    assert "4" in shown_notes and "6" in shown_notes, shown_notes
    assert "20,000" not in shown_notes


def test_a_result_over_the_whole_table_says_nothing_extra(app) -> None:
    """الجدول اللي كله اتقرا مفيش عليه سطر تحذير — التحذير مش زينة ثابتة."""
    panel = EnginesPanel(_model(3, 1234.5678, 0.0049, 3), "light")
    key = panel.picker.findData("aggregate")
    panel.picker.setCurrentIndex(key)
    assert panel.run_selected() is not None
    assert "صف من إجمالي" not in panel.notes.text()


def test_the_exported_file_carries_the_sample_warning(app, monkeypatch, tmp_path) -> None:
    """الملف المصدَّر بيحمل نفس التحذير، لأن اللي يفتحه بعدين مش شايف الشاشة."""
    monkeypatch.setattr(engines_panel, "FULL_ROWS", 4)
    panel = EnginesPanel(_model(3, 1234.5678, 0.0049, 3), "light")
    key = panel.picker.findData("aggregate")
    panel.picker.setCurrentIndex(key)
    assert panel.run_selected() is not None
    target = tmp_path / "result.csv"
    assert panel.export_result(str(target)) is not None
    first = target.read_text(encoding="utf-8-sig").splitlines()[0]
    assert first.startswith("# ") and "4" in first and "6" in first, first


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
