"""قايمة الترميز جنب المعاينة: «تلقائي» وUTF-8 وWindows-1256 وUTF-16.

DF-144 (١ يناير ٢٠٢٧): الكشف بقى بيمسك الملف اللي عربي آخر صف، لكن لما الكشف
يغلط مفيش مكان يختار فيه محمد الترميز بنفسه. القايمة دي هي المكان: اختيار
بيقرا نفس الملف تاني فورًا، والملف غير النصي (إكسل/PDF) مالهاش ترميز فالقايمة
بتفضل مخفية عنده.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.branding.catalog import t
from omni.core.exceptions import OmniError
from omni.desktop import _previewer
from omni.imports.service import ImportRequest, preview
from omni.ui.app import create_app
from omni.ui.shell.import_screen import ImportScreen

_LAST_ROW = "أحمد,900.00"


def _cp1256_file(path: Path) -> Path:
    rows = ["name,amount"] + [f"item{index},{index}.00" for index in range(4000)] + [_LAST_ROW]
    path.write_bytes(("\n".join(rows) + "\n").encode("cp1256"))
    return path


def _screen(previewer) -> ImportScreen:
    create_app()
    return ImportScreen(previewer, "light")


def test_the_chooser_offers_automatic_plus_three_encodings() -> None:
    screen = _screen(lambda _path, _sheet=None: {})
    labels = [screen.encoding_box.itemText(index) for index in range(screen.encoding_box.count())]
    values = [screen.encoding_box.itemData(index) for index in range(screen.encoding_box.count())]
    assert labels[0] == t("shell.import.encoding_auto"), labels
    assert values == ["", "utf-8", "cp1256", "utf-16"], values
    assert screen.chosen_encoding() == "", "الافتراضي لازم يكون «تلقائي»"


def test_the_chooser_stays_hidden_for_a_workbook(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    book = tmp_path / "book.xlsx"
    workbook = openpyxl.Workbook()
    workbook.active.append(["name", "amount"])
    workbook.active.append(["أحمد", 900])
    workbook.save(book)
    screen = _screen(_previewer)
    screen.path_field.setText(str(book))
    screen.request_preview()
    assert not screen.encoding_box.isVisibleTo(screen), "إكسل مالوش ترميز يتغيّر"


def test_choosing_windows_1256_rereads_the_same_file(tmp_path: Path) -> None:
    path = _cp1256_file(tmp_path / "windows.csv")
    screen = _screen(_previewer)
    screen.path_field.setText(str(path))
    screen.request_preview()
    assert screen.encoding_box.isVisibleTo(screen), "ملف نصي: القايمة لازم تبان"
    assert "cp1256" in screen.notes.text(), screen.notes.text()

    calls: list[str] = []
    original = screen._previewer

    def recorded(candidate: str, sheet: str | None = None, encoding: str = "") -> dict:
        calls.append(encoding)
        return original(candidate, sheet, encoding=encoding)

    screen._previewer = recorded
    screen.encoding_box.setCurrentIndex(2)  # Windows-1256
    assert calls == ["cp1256"], calls
    assert screen.chosen_encoding() == "cp1256"
    assert "اختيارك" in screen.notes.text(), screen.notes.text()


def test_a_wrong_choice_says_so_and_points_back_to_automatic(tmp_path: Path) -> None:
    path = _cp1256_file(tmp_path / "windows.csv")
    screen = _screen(_previewer)
    screen.path_field.setText(str(path))
    screen.request_preview()
    screen.encoding_box.setCurrentIndex(3)  # UTF-16 على ملف cp1256 = غلط
    message = screen.status.text()
    assert "utf-16" in message, message
    assert t("shell.import.encoding_auto") in message, message


def test_the_choice_reaches_the_preview_request(tmp_path: Path) -> None:
    """القارئ الحقيقي بياخد الترميز فعلًا، مش الجملة على الشاشة بس."""
    path = _cp1256_file(tmp_path / "windows.csv")
    guessed = preview(ImportRequest(path, "t"))
    forced = preview(ImportRequest(path, "t", encoding="cp1256"))
    assert forced.as_dict()["row_count"] == guessed.as_dict()["row_count"] == 4001
    assert _previewer(str(path), None, encoding="cp1256")["row_count"] == 4001
    with pytest.raises(OmniError):
        _previewer(str(path), None, encoding="utf-16")
