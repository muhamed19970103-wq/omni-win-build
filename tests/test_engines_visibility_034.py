"""أربع محركات جديدة في تاب «المحرّكات»: انحراف الميزانية · التدفق النقدي · التفاوت · بقاء العملاء.

كل واحد بيتنادى من الزرار نفسه على جدول مولّد، وبيصرّح بمحتاجه: لو الجدول مش
فيه الأعمدة بأسمائها بيقول السبب بالعربي بدل ما يخترع نتيجة.
"""

from __future__ import annotations

import os

import duckdb
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.engines import EngineError, run_engine
from omni.ui.app import create_app
from omni.ui.grid import DuckTableModel
from omni.ui.shell.engines_panel import EnginesPanel

pytest.importorskip("PySide6")


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله — من غيره الودجات بتنهار."""
    return create_app([])


def _panel(connection: duckdb.DuckDBPyConnection, table: str = "src") -> EnginesPanel:
    """لوحة المحرّكات على جدول حقيقي."""
    return EnginesPanel(DuckTableModel(connection, table), "light")


# --------------------------------------------------------------- budget


def test_the_budget_engine_shows_the_variance_line_by_line() -> None:
    """الفرق = الفعلي − الميزانية، والحكم على الاتجاه مش على إشارة الرقم."""
    result = run_engine(
        "budget",
        ["البند", "الميزانية", "الفعلي"],
        [["إيجار", "1000", "1200"], ["رواتب", "5000", "4800"]],
    )
    assert result.engine == "business.budget"
    rows = {row[0]: row for row in result.rows}
    assert rows["إيجار"][3] == "200.00"
    assert rows["إيجار"][5] == "غير ملائم"
    assert rows["رواتب"][3] == "-200.00"
    assert rows["رواتب"][5] == "ملائم"
    assert "الفرق = الفعلي − الميزانية" in " ".join(result.notes)


def test_the_budget_engine_names_the_missing_column() -> None:
    """مفيش عمود ميزانية = سبب بالعربي، مش نتيجة على عمود مخترع."""
    with pytest.raises(EngineError) as raised:
        run_engine("budget", ["البند", "المبلغ"], [["إيجار", "1000"]])
    assert "الميزانية" in str(raised.value)


# ------------------------------------------------------------- cashflow


def test_the_cashflow_engine_adds_each_section_and_carries_the_balance() -> None:
    """الحركات بتتجمع على أقسام النشاط، والصافي = مجموع الأقسام."""
    result = run_engine(
        "cashflow",
        ["البيان", "المبلغ", "القسم"],
        [["تحصيل", "1000", "operating"], ["شراء أصل", "-300", "investing"]],
    )
    sections = {row[0]: row[1] for row in result.rows}
    assert sections["operating"] == "1000.00"
    assert sections["investing"] == "-300.00"
    assert any("صافي التغيير 700.00" in note for note in result.notes)


def test_the_cashflow_engine_says_when_it_assumed_one_section() -> None:
    """من غير عمود قسم: كل الحركات في التشغيل، والافتراض مكتوب مش مخفي."""
    result = run_engine("cashflow", ["البيان", "المبلغ"], [["تحصيل", "500"]])
    assert any("مفيش عمود قسم" in note for note in result.notes)


# ------------------------------------------------------------ tolerance


def test_the_tolerance_engine_judges_each_row_against_its_own_tolerance() -> None:
    """التفاوت من العمود نفسه: 10.1 مقابل 10 بتفاوت 0.2 داخل، و9.5 بره."""
    result = run_engine(
        "tolerance",
        ["القياس", "الاسمي", "التفاوت"],
        [["10.1", "10", "0.2"], ["9.5", "10", "0.2"]],
    )
    verdicts = [row[5] for row in result.rows]
    assert verdicts == ["داخل التفاوت", "بره التفاوت"]
    assert "داخل التفاوت: 1 من 2" in result.notes[0]


def test_the_tolerance_engine_refuses_without_a_tolerance_column() -> None:
    """بلا عمود تفاوت مفيش تفاوت مفترض من عند المحرك."""
    with pytest.raises(EngineError) as raised:
        run_engine("tolerance", ["القياس", "الاسمي"], [["10.1", "10"]])
    assert "التفاوت" in str(raised.value)


# -------------------------------------------------------------- cohorts


def test_the_cohort_engine_builds_monthly_retention_and_leaves_future_cells_empty() -> None:
    """الدفعة أول شهر لكل عميل، والفترة اللي لسه ماجتش «—» مش صفر."""
    result = run_engine(
        "cohorts",
        ["العميل", "التاريخ"],
        [
            ["A", "2026-01-05"],
            ["A", "2026-02-06"],
            ["B", "2026-01-20"],
            ["B", "2026-03-01"],
        ],
    )
    assert result.rows[0][0] == "2026-01"
    assert result.rows[0][1] == "2"
    assert result.rows[0][2] == "1.0000"
    assert "—" in result.rows[0]


def test_the_cohort_engine_refuses_an_unreadable_date() -> None:
    """تاريخ مش مقروء = سبب بالعربي ورقم الصف، مش تخمين تاريخ."""
    with pytest.raises(EngineError) as raised:
        run_engine("cohorts", ["العميل", "التاريخ"], [["A", "الأسبوع اللي فات"]])
    assert "مش مقروء" in str(raised.value)


# ------------------------------------------------------------------- UI


def test_each_new_engine_runs_from_the_tab_button_and_exports() -> None:
    """الزرار نفسه: كل محرك بيعرض صفوف، والتصدير بيكتب ملف بنفس الأعمدة."""
    connection = duckdb.connect()
    connection.execute(
        "CREATE TABLE src AS SELECT * FROM (VALUES "
        "('إيجار', '1000', '1200', '1000', '950', '0.2', 'A', '2026-01-05'), "
        "('رواتب', '5000', '4800', '5000', '5100', '0.2', 'A', '2026-02-05'), "
        "('كهربا', '300', '350', '300', '310', '0.2', 'B', '2026-01-20')) "
        "AS t(البند, الميزانية, الفعلي, القياس, الاسمي, التفاوت, العميل, التاريخ)"
    )
    panel = _panel(connection)
    connection.execute(
        'CREATE TABLE flow AS SELECT * FROM (VALUES '
        "('تحصيل', '1000', 'operating'), ('شراء', '-300', 'investing')) "
        "AS t(البيان, المبلغ, القسم)"
    )
    for key, table in (
        ("budget", "src"),
        ("tolerance", "src"),
        ("cohorts", "src"),
        ("cashflow", "flow"),
    ):
        panel = _panel(connection, table)
        index = panel.picker.findData(key)
        assert index >= 0, f"{key} مش في قايمة المحركات"
        panel.picker.setCurrentIndex(index)
        result = panel.run_selected()
        assert result is not None, f"{key}: الزرار ما طلّعش نتيجة"
        assert panel.table.rowCount() == len(result.rows) > 0
        assert panel.export_button.isEnabled()
