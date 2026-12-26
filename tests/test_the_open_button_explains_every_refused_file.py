"""«افتح ملف»: كل ملف بيترفض بيقول السبب الصح — ولا ملف بيسكت.

تلات ملفات قاستهم البوابة على البناء المنشور:
- `empty.xlsx` (٠ بايت) كان بيقول «تعذّر قراءة المصنف: قد يكون تالفًا أو محميًا
  بكلمة مرور» — تخمين على ملف فاضي (DF-287).
- `wrong_ext.csv` (مصنف إكسل حقيقي باسم csv) كان بيقول «الترميز غير قابل للفك أو
  الفاصل غير واضح» — بيودّي القارئ يدوّر في المشكلة الغلط (DF-288).
- `locked.pdf` (PDF مقفول بكلمة سر) كان **بيسكت تمامًا** من مسار «افتح ملف»:
  لا رسالة ولا حقل كلمة سر ولا صفوف (DF-289).
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QFileDialog, QInputDialog, QMessageBox

from omni.desktop import build_window

USER_PASSWORD = "s3cret"


@pytest.fixture()
def probes(tmp_path: Path) -> dict[str, Path]:
    openpyxl = pytest.importorskip("openpyxl")
    pymupdf = pytest.importorskip("pymupdf")
    empty = tmp_path / "empty.xlsx"
    empty.write_bytes(b"")
    wrong = tmp_path / "wrong_ext.csv"
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.append(["التاريخ", "المبلغ"])
    sheet.append(["2026-01-05", 100])
    book.save(wrong)
    locked = tmp_path / "locked.pdf"
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 100), "locked report")
    doc.save(locked, encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="owner", user_pw=USER_PASSWORD)
    doc.close()
    return {"empty": empty, "wrong": wrong, "locked": locked}


class _Shell:
    """نافذة حقيقية + الزرار الحقيقي، ومسجّل للرسايل والحوارات."""

    def __init__(self, path: Path, monkeypatch: pytest.MonkeyPatch, answer: tuple[str, bool] = ("", False)) -> None:
        self.dialogs: list[tuple[str, str]] = []
        self.prompts: list[str] = []
        monkeypatch.setattr(
            QMessageBox, "critical", staticmethod(lambda _p, title, text, *a, **k: self.dialogs.append((title, text)))
        )
        monkeypatch.setattr(QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(path), "")))

        def prompt(*args, **_kwargs):
            self.prompts.append(str(args[2]) if len(args) > 2 else "")
            return answer

        monkeypatch.setattr(QInputDialog, "getText", staticmethod(prompt))
        self.app, self.window, _facts = build_window([])
        self.window.resize(1600, 900)
        self.window.show()
        self.shell = self.window.shell
        self.notes: list[tuple[str, str]] = []
        original = self.shell.notify

        def record(text: str, tone: str = "info") -> None:
            self.notes.append((tone, str(text)))
            original(text, tone)

        monkeypatch.setattr(self.shell, "notify", record)
        # الزرار الحقيقي في الشاشة الرئيسية.
        self.shell.home.action_chosen.emit("open")
        self.shell.wait_for_load(60)
        for _ in range(10):
            self.app.processEvents()

    def danger(self) -> list[str]:
        return [text for tone, text in self.notes if tone == "danger"]

    def close(self) -> None:
        self.window.close()


def test_a_zero_byte_workbook_says_it_is_empty(probes: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    run = _Shell(probes["empty"], monkeypatch)
    try:
        line = run.danger()[-1]
        assert "٠ بايت" in line, line
        assert "قد يكون تالفاً" not in line, line
        assert line.rstrip().endswith("OMNI-IO-011"), line
    finally:
        run.close()


def test_a_workbook_named_csv_says_what_it_actually_is(
    probes: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _Shell(probes["wrong"], monkeypatch)
    try:
        line = run.danger()[-1]
        assert "ملف إكسل بامتداد csv" in line, line
        assert "الترميز" not in line, line
    finally:
        run.close()


def test_a_locked_pdf_asks_instead_of_going_silent(
    probes: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _Shell(probes["locked"], monkeypatch)
    try:
        assert run.prompts, "مفيش حوار كلمة سر خالص — ده السكوت اللي كان"
        assert run.prompts[-1].startswith("كلمة سر الملف"), run.prompts
        warnings = [text for tone, text in run.notes if tone == "warning"]
        # DF-290: الإلغاء بيقول إن الملف ما اتفتحش، مش بس إنه مقفول.
        assert any(text.startswith("ما فتحناش locked.pdf") for text in warnings), run.notes
        assert any("محتاج كلمة السر" in text for text in warnings), run.notes
    finally:
        run.close()


def test_the_right_password_opens_the_locked_file(
    probes: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    run = _Shell(probes["locked"], monkeypatch, answer=(USER_PASSWORD, True))
    try:
        facts = run.shell.load_state.get("facts")
        assert facts is not None, run.shell.load_state.get("error")
        assert int(facts["rows"]) >= 1
    finally:
        run.close()
