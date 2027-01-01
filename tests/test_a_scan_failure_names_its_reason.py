"""عطل في الفحص بيقول سببه، مش جملة واحدة عن «عمود أرقام فيه نص».

DF-159 (١٢ ديسمبر ٢٠٢٦): أي استثناء في `run_scan` كان بيتشخّص بنفس الجملة
«عمود المفروض يكون أرقام فيه قيم مش أرقام»، فملف مقفول أو اتصال واقع كان بيبعت
المستخدم ينضّف عمود سليم. التست ده بيسقط الفحص بأسباب مختلفة وبيسأل الشاشة
عن السبب اللي قالته.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.ui.shell import assurance_screen as module  # noqa: E402

FIXED_SENTENCE = "عمود المفروض يكون أرقام فيه قيم مش أرقام"


@pytest.fixture(scope="module")
def app():
    from omni.ui.app import create_app  # noqa: PLC0415

    return create_app([])


def _screen_with_a_table():
    import duckdb  # noqa: PLC0415

    connection = duckdb.connect()
    connection.execute("CREATE TABLE ledger AS SELECT 1 AS amount, 'Cairo' AS city")
    screen = module.AssuranceScreen("light")
    screen.set_source(connection, "ledger")
    screen.resize(1280, 800)
    screen.show()
    return screen


def _scan_failure(app, monkeypatch: pytest.MonkeyPatch, error: Exception) -> str:
    def boom(*_args, **_kwargs):
        raise error

    monkeypatch.setattr(module, "run_assurance", boom)
    screen = _screen_with_a_table()
    screen.run_scan()
    app.processEvents()
    summary = screen._summary  # noqa: SLF001 - الحصيلة معروضة على الشاشة
    screen.close()
    return summary


def test_a_locked_file_is_reported_as_a_locked_file(app, monkeypatch: pytest.MonkeyPatch) -> None:
    summary = _scan_failure(app, monkeypatch, PermissionError("الملف مقفول في برنامج تاني"))
    assert "مقفول" in summary, summary
    assert FIXED_SENTENCE not in summary, f"الشاشة رجعت للجملة الثابتة: {summary}"


def test_two_different_failures_do_not_read_the_same(app, monkeypatch: pytest.MonkeyPatch) -> None:
    locked = _scan_failure(app, monkeypatch, PermissionError("الملف مقفول في برنامج تاني"))
    dropped = _scan_failure(app, monkeypatch, ConnectionError("الاتصال بالخدمة اتقطع"))
    assert locked != dropped, f"عطلين مختلفين بنفس الجملة: {locked!r}"
    assert "اتقطع" in dropped, dropped
