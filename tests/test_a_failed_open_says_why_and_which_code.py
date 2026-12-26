"""ملف مش بيتقرا من «افتح ملف»: السطر اللي بيفضل على الشاشة بيقول السبب والكود.

DF-286: الحوار كان فيه السبب، والـnotification كان بيقول «مش قادر أفتح
badtypes.csv» وبس — بعد ما المستخدم يقفل الحوار مفيش سبب ومفيش كود على الشاشة.
التست ده بيضغط الزرار الحقيقي في الشاشة الرئيسية على ملف حقيقي مش بيتقرا.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QFileDialog, QMessageBox

from omni.desktop import build_window

#: نفس الملف اللي قاس عليه البوابة: بايتات مش CSV، وصفر صفوف بيانات.
BROKEN = b"\xff\xfe\x00\x01not,a,table\n\"unclosed\n"


@pytest.fixture()
def broken(tmp_path: Path) -> Path:
    path = tmp_path / "badtypes.csv"
    path.write_bytes(BROKEN)
    return path


def test_the_line_that_stays_says_the_reason_and_the_code(
    broken: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dialogs: list[tuple[str, str]] = []
    monkeypatch.setattr(
        QMessageBox, "critical", staticmethod(lambda _p, title, text, *a, **k: dialogs.append((title, text)))
    )
    monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(broken), "")))

    app, window, _facts = build_window([])
    window.resize(1600, 900)
    window.show()
    try:
        shell = window.shell
        notices: list[tuple[str, str]] = []
        original = shell.notify

        def record(text: str, tone: str = "info") -> None:
            notices.append((tone, str(text)))
            original(text, tone)

        monkeypatch.setattr(shell, "notify", record)
        # الزرار الحقيقي في الشاشة الرئيسية، مش الـhandler مباشرة.
        shell.home.action_chosen.emit("open")
        shell.wait_for_load(60)
        for _ in range(10):
            app.processEvents()

        danger = [text for tone, text in notices if tone == "danger"]
        assert danger, f"مفيش سطر فشل ظاهر: {notices}"
        line = danger[-1]
        assert broken.name in line
        assert "الملف بلا صفوف" in line, f"السطر بلا سبب: {line}"
        assert re.search(r"OMNI-[A-Z]+-\d+$", line), f"الكود مش وسم في آخر السطر: {line}"
        codes = re.findall(r"OMNI-[A-Z]+-\d+", line)
        assert len(codes) == 1, f"الكود مكرر في نفس السطر: {line}"
        # الحوار برضه فيه السبب — الاتنين مش واحد بدل التاني.
        assert dialogs and "الملف بلا صفوف" in dialogs[-1][1]
    finally:
        window.close()
