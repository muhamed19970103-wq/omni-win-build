"""أزرار الرسائل بتاعة Qt بالعربي: «حسنًا» مش «OK».

أزرار `QMessageBox` وقوايم النقر بالزر الأيمن جوه خانة نص مش من كتالوجنا:
Qt بيرسمها من ملف ترجمة بيجي مع PySide6 (`qtbase_ar.qm`). من غيره، شاشة عربية
كانت بترد على خطأ بزرار إنجليزي (DF-193)، والنص الإنجليزي وسط جملة عربية
بيتقطّع بالـbidi.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QMessageBox

from omni.ui.app import create_app

ROOT = Path(__file__).resolve().parents[1]


def test_a_message_box_answers_in_arabic() -> None:
    """الزرارين اللي Qt بيرسمهم بيتكتبوا بالعربي على شاشة عربية."""
    create_app([])
    box = QMessageBox(QMessageBox.Icon.Critical, "خطأ", "حصلت مشكلة")
    box.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
    texts = [button.text() for button in box.buttons()]
    assert texts, "a message box with standard buttons carries none"
    assert all(any("\u0600" <= character <= "\u06ff" for character in text) for text in texts), (
        texts
    )
    assert "OK" not in texts


def test_the_installer_ships_the_translation_file() -> None:
    """الملف لازم يبقى في البناء: من غيره الأزرار بترجع إنجليزي في المثبّت بس."""
    spec = (ROOT / "packaging" / "omnianalyzer.spec").read_text(encoding="utf-8")
    assert "qtbase_ar.qm" in spec
    assert "PySide6/Qt/translations" in spec
