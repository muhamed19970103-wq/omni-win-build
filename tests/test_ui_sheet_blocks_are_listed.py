"""ورقة فيها أكتر من جدول: القايمة بتفتح كل بلوك، والشاشة بتقول كام واحد.

ملف مكتب حقيقي بيكتب الشهور تحت بعض في نفس الورقة. القارئ بيفصلهم جداول
صح، بس الشاشة كانت بتعرض أول جدول بس وتقول إن دي الورقة: ٣٦ صف من ٥٩١.
التست ده بيبني مصنف مُصنّع (٣ بلوكات + ورقة مخفية فيها بيانات) وبيتأكد من
تلاتة: القايمة فيها بلوكات الورقة، والاختيار بيفتح البلوك الصح، والسطر
بيقول للمستخدم إن فيه شيتات مخفية برّه الحسبة.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import duckdb
import openpyxl
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.core.exceptions import OmniValueError
from omni.imports.service import ImportRequest, workbook_sheet_and_tables, workbook_table
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole module."""
    return create_app([])


def blocked_workbook(path: Path) -> Path:
    """ورقة فيها ٣ بلوكات (هيدر مختلف لكل واحد) وورقة مخفية فيها صفوف."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "التفاصيل"
    for month, rows in (("يناير", 4), ("فبراير", 6), ("مارس", 3)):
        if month != "يناير":
            sheet.append([])
        sheet.append([f"بند {month}", f"قيمة {month}"])
        for row in range(rows):
            sheet.append([f"صف {row}", row * 10])
    hidden = workbook.create_sheet("مخفي")
    hidden.append(["عمود", "قيمة"])
    hidden.append(["سطر", 1])
    hidden.sheet_state = "hidden"
    workbook.save(path)
    return path


def window_with_table() -> Any:
    """نافذة فيها جدول، عشان الشِل يلاقي حاجة يستبدلها."""
    frame = pd.DataFrame({"finding": ["نقص مستندات"], "amount": [1200.5]})
    connection = duckdb.connect()
    connection.register("src", frame)
    return main_window(DuckTableModel(connection, "src"), dataset_label="تجربة", with_shell=True)


def test_the_list_offers_every_block_of_the_sheet(tmp_path: Path) -> None:
    """القايمة بتعرض بلوكات الورقة الحالية، ومفيش بلوك مخفي ورا أول واحد."""
    window = window_with_table()
    window.shell.load_path(blocked_workbook(tmp_path / "بلوكات.xlsx"))
    window.shell.wait_for_load()
    box = window.shell.sheet_box
    items = [box.itemText(index) for index in range(box.count())]
    assert sum("جدول" in item for item in items) == 3, items
    assert "جدول 1 من 3" in " ".join(items)
    assert "جدول 3 من 3" in " ".join(items)
    window.close()


def test_choosing_a_block_opens_that_block(tmp_path: Path) -> None:
    """اختيار «جدول 3 من 3» بيعرض صفوف البلوك التالت، مش الأول."""
    window = window_with_table()
    window.shell.load_path(blocked_workbook(tmp_path / "بلوكات.xlsx"))
    window.shell.wait_for_load()
    box = window.shell.sheet_box
    first = window.grid.model().rowCount()
    third = next(
        index for index in range(box.count()) if "جدول 3 من 3" in box.itemText(index)
    )
    box.setCurrentIndex(third)
    window.shell._on_sheet_chosen(third)
    window.shell.wait_for_load()
    assert window.grid.model().rowCount() == 3
    assert first == 4
    window.close()


def test_the_strip_says_how_many_blocks_and_hidden_sheets(tmp_path: Path) -> None:
    """السطر بيقول «٣ جداول» و«شيت مخفي» — الحسبة الناقصة مش بتعدّي بصمت."""
    window = window_with_table()
    window.shell.load_path(blocked_workbook(tmp_path / "بلوكات.xlsx"))
    window.shell.wait_for_load()
    panel = window.post_import
    notes = panel.notes
    text = notes.text()
    assert notes.isVisibleTo(panel)
    assert "3 جداول" in text, text
    assert "شيت مخفي" in text, text
    assert "1 فيهم بيانات" in text, text
    window.close()


def title_only_first_sheet_workbook(path: Path) -> Path:
    """مصنف أول ورقة فيه عنوان بس — زي ملف مكتب بيبدأ بصفحة غلاف."""
    workbook = openpyxl.Workbook()
    cover = workbook.active
    cover.title = "قيد الفتح"
    cover.append(["دفتر الأستاذ 2025"])
    data = workbook.create_sheet("الحركة")
    data.append(["البند", "القيمة"])
    data.append(["سطر", 1])
    workbook.save(path)
    return path


def test_a_title_only_first_sheet_does_not_make_the_file_unreadable(tmp_path: Path) -> None:
    """الملف بيتفتح على أول ورقة فيها جدول، مش على «تعذّر قراءة المصنف»."""
    path = title_only_first_sheet_workbook(tmp_path / "غلاف.xlsx")
    table = workbook_table(ImportRequest(path, "t"))
    assert table.num_rows == 1


def one_cell_cover_workbook(path: Path) -> Path:
    """غلافه خلية واحدة بس، وورقة تانية فيها ١٠ صفوف — السيناريو اللي وقع."""
    workbook = openpyxl.Workbook()
    cover = workbook.active
    cover.title = "غلاف"
    cover.append(["تقرير"])
    data = workbook.create_sheet("بيانات")
    data.append(["البند", "القيمة"])
    for row in range(10):
        data.append([f"صف {row}", row])
    workbook.save(path)
    return path


def test_a_one_cell_cover_falls_through_to_the_data_sheet(tmp_path: Path) -> None:
    """الملف بيفتح على ورقة البيانات، والشاشة بتقول إنها بدّلت الغلاف."""
    window = window_with_table()
    window.shell.load_path(one_cell_cover_workbook(tmp_path / "غلاف.xlsx"))
    window.shell.wait_for_load()
    assert window.shell.load_state.get("error") is None
    assert window.grid.model().rowCount() == 10
    text = window.post_import.notes.text()
    assert "غلاف" in text, text
    assert "بيانات" in text, text
    window.close()


def test_a_workbook_of_covers_only_says_so_and_lists_the_sheets(tmp_path: Path) -> None:
    """كل الورقات أغلفة: رسالة مفهومة فيها أسماء الورقات، مش استثناء خام."""
    workbook = openpyxl.Workbook()
    workbook.active.title = "غلاف 1"
    workbook.active.append(["أ"])
    second = workbook.create_sheet("غلاف 2")
    second.append(["ب"])
    path = tmp_path / "أغلفة.xlsx"
    workbook.save(path)
    with pytest.raises(OmniValueError) as raised:
        workbook_sheet_and_tables(ImportRequest(path, "t"))
    assert raised.value.code == "OMNI-IO-019"
    assert "غلاف 1" in str(raised.value)
    assert "غلاف 2" in str(raised.value)
