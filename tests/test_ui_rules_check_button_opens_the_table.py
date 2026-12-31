"""زرار «افحص القواعد» الحقيقي بيفتح جدول الملاحظات، والجدول مقروء.

DF-21 (٢٥ ديسمبر ٢٠٢٦): الحارس القديم كان بينادي `show_rules(...)` مباشرة، فكان
بيثبت إن الدالة شغالة — مش إن زرار بيوصّلها. الصف ده بيضغط الزرار اللي على
الشاشة (`RulesCheckRun`) على ملف حقيقي، وبيسأل نفس السؤال اللي بيسأله المستخدم:
الجدول بان؟ وفيه كام سطر؟ وارتفاعه يكفي إنه يتقرا؟
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.shell.assurance_screen import AssuranceScreen

#: A table that trips two rules: a money column holding an unreadable value, and a
#: duplicated row. Written as one SQL literal so the guard reads the same rows a
#: person would see, with nothing built from variables.
SQL = """CREATE TABLE sales AS SELECT * FROM (VALUES
    ('2026-01-01', '100.50', 'Cairo'),
    ('2026-01-02', '', 'Giza'),
    ('2026-01-03', '-50', 'Cairo'),
    ('2026-01-03', '-50', 'Cairo'),
    ('2026-01-04', 'abc', 'Alex')
) t(txn_date, amount, city)"""


@pytest.fixture(scope="module")
def app():
    """One application for the module."""
    from omni.ui.app import create_app  # noqa: PLC0415

    return create_app([])


def _screen_with_a_table() -> AssuranceScreen:
    import duckdb  # noqa: PLC0415

    connection = duckdb.connect()
    connection.execute(SQL)
    screen = AssuranceScreen("light")
    screen.set_source(connection, "sales")
    screen.resize(1280, 800)
    screen.show()
    return screen


def test_the_button_on_the_screen_opens_the_findings_table(app: object) -> None:
    screen = _screen_with_a_table()
    button = screen.findChild(object, "RulesCheckRun")
    assert button is not None, "مفيش زرار RulesCheckRun على الشاشة"
    button.click()
    app.processEvents()
    table = screen._rules_table
    assert table.isVisible(), "الجدول لسه مخفي بعد الضغط على الزرار"
    rows = screen.rules_rows()
    assert len(rows) >= 2, f"الملاحظات مش في الجدول: {len(rows)} صف"
    row_height = table.view.verticalHeader().defaultSectionSize() or table.view.rowHeight(0)
    assert row_height > 0, "مفيش ارتفاع سطر أقدر أقيس بيه"
    assert table.view.viewport().height() >= 3 * row_height, (
        f"الجزء المرئي من الجدول {table.view.viewport().height()}px، "
        f"و٣ سطور محتاجة {3 * row_height}px"
    )
    screen.close()


def test_the_button_says_why_when_no_table_is_open(app: object) -> None:
    """الزرار على شاشة فاضية مايسكتش: بيقول إن فيه جدول لازم يتفتح."""
    screen = AssuranceScreen("light")
    screen.show()
    button = screen.findChild(object, "RulesCheckRun")
    assert button is not None
    button.click()
    app.processEvents()
    assert screen._rules_table.isVisible() is False
    assert screen.rules_summary(), "الزرار ماسكتش ولا قال السبب"
    screen.close()
