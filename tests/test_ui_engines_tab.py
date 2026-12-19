"""تبويب «المحرّكات»: المحرك بيشتغل على الجدول المفتوح، والنتيجة تتصرّف.

المحركات كانت مبنية وجوّه الريبو وبلا طريق من الشاشة، والتبويب ده هو الطريق.
التستات بتفتح التبويب فعلًا على جدول حقيقي وبتدوس الزرار — مش بتقرا الكود.
"""

from __future__ import annotations

import os

import duckdb
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.engines.adapters import status_cards
from omni.ui.app import main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.engines_panel import EnginesPanel


@pytest.fixture
def model() -> DuckTableModel:
    """جدول فيه عمود مبلغ ووصف — الشكل اللي محرك `bank` بيتعامل معاه."""
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE src AS SELECT * FROM (VALUES "
        "('2026-01-03', 1500.0, 'إيداع عميل'), "
        "('2026-01-04', -220.5, 'سحب نقدي'), "
        "('2026-01-05', 75.25, 'رسوم بنك')) AS t(تاريخ, مبلغ, وصف)"
    )
    return DuckTableModel(connection, "src")


def test_the_window_has_an_engines_tab_and_it_is_extra(model: DuckTableModel) -> None:
    """التبويب موجود في النافذة الحقيقية، وإضافي — مش بديل لأي تبويب."""
    window = main_window(model, dataset_label="اختبار", with_shell=False)
    titles = [window.tabs.tabText(index) for index in range(window.tabs.count())]
    assert "المحرّكات" in titles
    # التبويب إضافي: بييجي بعد تابات الملف الأساسية. في 0.1.17 اتضاف تاب
    # «جداول المستند» بعده، فبقى مش آخر واحد في القايمة — الشرط بقى إنه بعد
    # «البيانات» ومش بديل عنها.
    assert titles.index("المحرّكات") > titles.index("البيانات")
    assert "البيانات" in titles
    window.close()


def test_running_an_engine_on_the_open_table_shows_rows(model: DuckTableModel) -> None:
    """«شغّل» بيملا جدول النتيجة من الجدول المفتوح، والنتيجة قابلة للتصدير."""
    panel = EnginesPanel(model, "light")
    key = panel.picker.findData("baseline")
    assert key >= 0
    panel.picker.setCurrentIndex(key)
    result = panel.run_selected()
    assert result is not None
    assert panel.table.rowCount() == len(result.rows) > 0
    assert panel.table.columnCount() == len(result.columns)
    assert panel.export_button.isEnabled()


def test_an_engine_that_cannot_run_says_why_and_shows_nothing(model: DuckTableModel) -> None:
    """لو المحرك مش قادر، السبب بيظهر بالعربي ومفيش تصدير ولا صفوف وهمية."""
    panel = EnginesPanel(model, "light")
    key = panel.picker.findData("kpi")
    assert key >= 0
    panel.picker.setCurrentIndex(key)
    assert panel.run_selected() is None
    assert "مش قادر يشتغل" in panel.notes.text()
    assert panel.table.rowCount() == 0
    assert not panel.export_button.isEnabled()


def test_every_status_card_says_it_is_not_wired_and_names_real_work() -> None:
    """الكروت بتقول الحقيقة: مش موصولة، وكل واحدة بتسمّي وظايفها الحقيقية."""
    cards = status_cards()
    assert cards
    for card in cards:
        assert "مش موصول للواجهة" in card.title
        assert card.rows, f"{card.key} بلا وظايف — الكارت هيبقى كذبة"


def test_export_writes_the_result_to_a_file(model: DuckTableModel, tmp_path) -> None:
    """«صدّر النتيجة» بيكتب ملف فيه نفس الأعمدة والصفوف."""
    panel = EnginesPanel(model, "light")
    panel.picker.setCurrentIndex(panel.picker.findData("baseline"))
    result = panel.run_selected()
    assert result is not None
    written = panel.export_result(str(tmp_path / "نتيجة.csv"))
    assert written is not None
    text = written.read_text(encoding="utf-8-sig")
    assert result.columns[0] in text
    assert len(text.strip().splitlines()) == len(result.rows) + 1
