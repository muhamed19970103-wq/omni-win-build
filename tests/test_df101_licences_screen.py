"""DF-101: شاشة «التراخيص» جوه البرنامج، بتقرا الملف اللي بيشحن.

الـLGPL بتطلب إن نص الترخيص يوصل للمستخدم وإنه يقدر يستبدل Qt. الشاشة دي هي
الطريق اللي محمد بيشوف بيه النص من غير ما يفتح مجلد التثبيت.
"""

from __future__ import annotations

import os

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QPushButton

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel
from omni.ui.licenses_ui import REPLACE_HINT, LicencesDialog, notices_path, notices_text


@pytest.fixture(scope="module", autouse=True)
def app():
    return create_app([])


def test_the_notices_file_is_found_in_the_tree() -> None:
    path = notices_path()
    assert path is not None, "ملف الإشعارات مش موجود في الشجرة"
    assert path.name == "THIRD-PARTY-NOTICES.txt"
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in notices_text()


def test_the_dialog_shows_the_text_and_the_replacement_line() -> None:
    dialog = LicencesDialog(text="نص تجريبي")
    try:
        assert dialog.body.toPlainText() == "نص تجريبي"
        assert dialog.body.isReadOnly(), "النص لازم يكون للقراءة بس"
        assert "PySide6" in dialog.hint.text()
        assert dialog.hint.text() == REPLACE_HINT
        buttons = [b.text() for b in dialog.findChildren(QPushButton)]
        assert "إغلاق" in buttons
    finally:
        dialog.close()


def test_the_real_text_reaches_the_screen() -> None:
    dialog = LicencesDialog()
    try:
        assert "GNU LESSER GENERAL PUBLIC LICENSE" in dialog.body.toPlainText()
    finally:
        dialog.close()


def test_the_window_has_the_menu_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    frame = pd.DataFrame({"قيمة": [1.0, 2.0]})
    connection = duckdb.connect()
    connection.register("src", frame)
    win = main_window(DuckTableModel(connection, "src"), dataset_label="اختبار", with_shell=True)
    try:
        menus = [action.text() for action in win.menuBar().actions()]
        assert "مساعدة" in menus, f"مفيش قايمة مساعدة: {menus}"
        licences = getattr(win, "licences_action", None)
        assert licences is not None, "زرار «التراخيص» مش موجود"
        assert licences.text() == "التراخيص"
        shown: list[bool] = []
        monkeypatch.setattr(LicencesDialog, "exec", lambda _self: shown.append(True) or 0)
        licences.trigger()
        assert shown == [True], "الزرار مش بيفتح الشاشة"
    finally:
        win.close()
