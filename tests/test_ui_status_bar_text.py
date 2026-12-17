"""The status bar counts what the reader is looking at."""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni import desktop
from omni.branding.counts import count_of


@pytest.fixture(scope="module")
def window():
    """One real window on a sample project."""
    app, built, facts = desktop.build_window(["--check"])
    built.shell._after_load(facts)
    built.show()
    for _ in range(3):
        app.processEvents()
    yield built, facts
    built.close()


def test_the_status_bar_counts_rows_and_columns_and_nothing_else(window) -> None:
    built, _facts = window
    rows, columns = built.dataset_counts()
    text = built.status_text()
    # الصيغة من وحدة الجمع نفسها، مش كلمة مثبّتة: العربي بياخد جمع (أعمدة) للعدد
    # ٣–١٠ ومفرد منصوب (عمودًا) لـ١١+. التست كان بيثبّت «عمودًا» لأي عدد، فسقط
    # على «5 أعمدة» وهي الصيغة الصح — العيب كان في التست مش في الشريط.
    assert count_of(rows, "shell.project.rows", latin=True) in text, text
    assert count_of(columns, "shell.project.columns", latin=True) in text, text
    # وقت الجلب مللي ثانية كان بيظهر جنب عدد الصفوف: تشخيص مش رقم القارئ.
    assert "مللي" not in text
