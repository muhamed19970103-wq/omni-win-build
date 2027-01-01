"""اسم الجدول تابع للملف المفتوح، ومش بيفضل من الملف اللي قبله.

DF-316 (١ يناير ٢٠٢٧): الشاشة كانت بتعمر خانة الاسم بس لما تكون فاضية، ففتح ملف
تاني بيسيب اسم الأول — والجدول اللي بيتعمل في البرنامج يتسمى باسم ملف تاني.
الإصلاح: الاسم بيتغيّر مع كل ملف جديد، والاسم اللي المستخدم كتبه بإيده لنفس
الملف هو اللي بيفضل.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.desktop import _previewer
from omni.ui.app import create_app
from omni.ui.shell.import_screen import ImportScreen


def _csv(path: Path, rows: str = "name,amount\nأحمد,900\n") -> Path:
    path.write_text(rows, encoding="utf-8")
    return path


def _screen() -> ImportScreen:
    create_app()
    return ImportScreen(_previewer, "light")


def test_two_files_in_a_row_give_two_names(tmp_path: Path) -> None:
    first = _csv(tmp_path / "ledger.csv")
    second = _csv(tmp_path / "invoices.csv")
    screen = _screen()

    screen.path_field.setText(str(first))
    screen.request_preview()
    assert screen.name_field.text() == "ledger", screen.name_field.text()

    screen.path_field.setText(str(second))
    screen.request_preview()
    assert screen.name_field.text() == "invoices", (
        "الاسم فضل من الملف الأول: " + screen.name_field.text()
    )


def test_a_name_the_user_typed_survives_a_re_preview_of_the_same_file(
    tmp_path: Path,
) -> None:
    path = _csv(tmp_path / "ledger.csv")
    screen = _screen()
    screen.path_field.setText(str(path))
    screen.request_preview()

    screen.name_field.setText("مصنف_اليد")
    screen._name_edited("مصنف_اليد")  # نفس اللي بيحصل لما المستخدم بيكتب
    screen.request_preview()

    assert screen.name_field.text() == "مصنف_اليد", screen.name_field.text()
