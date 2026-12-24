"""كارت «فحص القواعد» في تاب «فحص الجدول»: طبقة التحقق على الجدول المفتوح.

`omni.validation` كانت مبنية ومتستة بالكامل، والشاشة كانت بتفحص بقواعد الضمان
بس. الاختبار بيدوس الزرار من نافذة كاملة، ويتأكد إن اللي ظهر جاي من الطبقة:
كود، جملة عربية، دليل، وقاعدة. وبيتأكد من التلات حالات: جدول فيه ملاحظات،
جدول نظيف، ومفيش جدول أصلًا (رفض بصوت، مش زرار ساكت).
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("openpyxl")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.shell.assurance_screen import AssuranceScreen


def _open_window(frame: pd.DataFrame) -> tuple[object, duckdb.DuckDBPyConnection]:
    """نافذة كاملة على الجدول، والاتصال اللي الشاشة هتقرا منه."""
    connection = duckdb.connect()
    connection.register("src", frame)
    window = main_window(DuckTableModel(connection, "src"), dataset_label="فواتير", with_shell=True)
    return window, connection


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


@pytest.fixture
def messy():
    """جدول فيه عمود فلوس بقيمة مش مقروءة — ملاحظة واحدة على الأقل."""
    frame = pd.DataFrame(
        {
            "رقم الفاتورة": ["A-1", "A-1", "A-2"],
            "التاريخ": ["2026-09-10", "2026-09-01", "2026-12-31"],
            "المبلغ": ["100.50", "-25", "abc"],
        }
    )
    win, connection = _open_window(frame)
    yield win, connection
    win.close()


@pytest.fixture
def clean():
    """جدول سليم: مفيش ملاحظات، والشاشة لازم تقول كده مش تسكت."""
    frame = pd.DataFrame({"رقم الفاتورة": ["A-1", "A-2"], "المبلغ": ["100.50", "25.00"]})
    win, connection = _open_window(frame)
    yield win, connection
    win.close()


def _open(shell, connection: duckdb.DuckDBPyConnection, source: str = "src") -> None:
    shell.assurance.set_source(connection, source)


def test_the_button_reports_what_the_validation_layer_found(messy) -> None:
    """الضغط على «افحص القواعد» بيعرض ملاحظة بكودها وجملتها العربية."""
    window, connection = messy
    shell = window.shell
    _open(shell, connection)
    shell.assurance._rules_check_run.click()

    rows = shell.assurance.rules_rows()
    assert rows, "الجدول فيه قيمة فلوس مش مقروءة والشاشة فاضية"
    assert all(row["code"].startswith("OMNI-VAL-") for row in rows)
    assert any("abc" in row["evidence"] for row in rows)
    verdict = shell.assurance.rules_verdict()
    assert verdict is not None
    assert verdict.decision != "admit"
    assert shell.assurance.rules_summary() == verdict.summary_ar()


def test_a_clean_table_says_clean_instead_of_staying_silent(clean) -> None:
    """الجدول النظيف بيطلع «مفيش ملاحظات» وعدد الفحوصات، مش جدول فاضي بس."""
    window, connection = clean
    shell = window.shell
    _open(shell, connection)
    shell.assurance._rules_check_run.click()

    assert shell.assurance.rules_rows() == []
    summary = shell.assurance.rules_summary()
    assert "مفيش ملاحظات" in summary
    assert "فحص" in summary
    assert shell.assurance.rules_verdict() is not None


def test_without_a_table_the_button_refuses_out_loud() -> None:
    """مفيش جدول = رفض بصوت مسموع، مش زرار بيبلع الضغطة."""
    screen = AssuranceScreen("light")
    heard: list[str] = []
    screen.refused.connect(heard.append)

    screen._rules_check_run.click()

    assert heard, "الزرار ما قالش سبب الرفض"
    assert "جدول" in heard[0]
    assert screen.rules_rows() == []
    assert screen.rules_verdict() is None
    assert not screen._rules_check_export.isEnabled()


def test_the_export_writes_the_findings_it_showed(messy, tmp_path: Path) -> None:
    """التصدير بيكتب نفس الملاحظات اللي على الشاشة، بعناوينها وقرارها."""
    window, connection = messy
    shell = window.shell
    _open(shell, connection)
    shell.assurance._rules_check_run.click()
    rows = shell.assurance.rules_rows()
    assert rows

    target = shell.assurance.export_rules(tmp_path / "rules.xlsx")
    workbook = openpyxl.load_workbook(target)
    sheet = workbook.active
    values = list(sheet.iter_rows(values_only=True))

    assert values[0][0] == "الكود"
    assert values[1][0] == rows[0]["code"]
    assert values[1][1] == rows[0]["message"]
    assert any(row[0] == "القرار" for row in values)
