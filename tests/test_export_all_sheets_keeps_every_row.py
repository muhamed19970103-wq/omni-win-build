"""«صدّر كل الشيتات» بيكتب صفوف الورقة الخام: ٣٠ ورقة، ولا صف ناقص.

التصدير ده كان بيمشي على جداول التحليل: ورقة بتتقسّم لبلوكات كانت بتتصدّر
بأول بلوك بس (٥٩١ صف ← ٣٦)، وورقة ملهاش جدول كانت بتختفي من الملف خالص
(١٦ ورقة من ٢٦ على ملف حقيقي). التست بيبني مصنف مُصنّع من ٣٠ ورقة، واحدة
فيهم مخفية وواحدة فيها ٣ بلوكات، وبيقارن عدد الصفوف ورقة-بورقة بعد التصدير.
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

from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel

SHEETS = 30
DATA_ROWS = 5
BLOCKED_SHEET = "بلوكات"


@pytest.fixture(scope="module", autouse=True)
def app():
    """One application for the whole module."""
    return create_app([])


def many_sheets_workbook(path: Path) -> Path:
    """٣٠ ورقة، كل واحدة عنوان + هيدر + ٥ صفوف، وواحدة فيها ٣ بلوكات."""
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for index in range(SHEETS - 1):
        sheet = workbook.create_sheet(f"ورقة {index + 1}")
        sheet.append([f"تقرير {index + 1}"])
        sheet.append(["البند", "القيمة"])
        for row in range(DATA_ROWS):
            sheet.append([f"بند {row}", row * 3])
    blocked = workbook.create_sheet(BLOCKED_SHEET)
    for month in ("يناير", "فبراير", "مارس"):
        if month != "يناير":
            blocked.append([])
        blocked.append([f"بند {month}", "القيمة"])
        for row in range(DATA_ROWS):
            blocked.append([f"صف {row}", row])
    workbook.create_sheet("مخفية").sheet_state = "hidden"
    workbook["مخفية"].append(["البند", "القيمة"])
    workbook["مخفية"].append(["سطر", 1])
    workbook.save(path)
    return path


def _chooser(target: Path) -> Any:
    """A save dialog that answers with the path the test already picked."""

    def choose(*_args: Any, **_kwargs: Any) -> tuple[str, str]:
        return str(target), "Excel (*.xlsx)"

    return choose


def window_with_table() -> Any:
    """نافذة فيها جدول، عشان الشِل يلاقي حاجة يستبدلها."""
    frame = pd.DataFrame({"finding": ["نقص مستندات"], "amount": [1200.5]})
    connection = duckdb.connect()
    connection.register("src", frame)
    return main_window(DuckTableModel(connection, "src"), dataset_label="تجربة", with_shell=True)


def test_every_sheet_is_exported_with_all_its_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """٣٠ ورقة في الملف ← ٣٠ ورقة في التصدير، وكل ورقة بعدد صفوفها الخام."""
    source = many_sheets_workbook(tmp_path / "كتير.xlsx")
    target = tmp_path / "كل الشيتات.xlsx"
    monkeypatch.setattr(
        "omni.ui.shell.controller.QFileDialog.getSaveFileName",
        staticmethod(_chooser(target)),
    )
    window = window_with_table()
    window.shell.load_path(source)
    window.shell.wait_for_load()
    written = window.shell.export_all_sheets()
    assert written == target
    assert target.is_file()

    original = openpyxl.load_workbook(source, read_only=True)
    exported = openpyxl.load_workbook(target, read_only=True)
    # ٢٩ ورقة مرقّمة + ورقة البلوكات + ورقة مخفية.
    assert len(exported.sheetnames) == len(original.sheetnames) == SHEETS + 1
    for name in original.sheetnames:
        label = f"{name} (مخفي)" if original[name].sheet_state != "visible" else name
        assert label in exported.sheetnames, f"{name} is missing from the export"
        assert exported[label].max_row == original[name].max_row, (
            f"{name}: exported {exported[label].max_row} rows "
            f"of {original[name].max_row}"
        )
    window.close()


def test_a_blocked_sheet_is_not_exported_as_its_first_block(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الورقة اللي فيها ٣ بلوكات بتتصدّر كلها، مش أول بلوك بس."""
    source = many_sheets_workbook(tmp_path / "كتير.xlsx")
    target = tmp_path / "كل الشيتات.xlsx"
    monkeypatch.setattr(
        "omni.ui.shell.controller.QFileDialog.getSaveFileName",
        staticmethod(_chooser(target)),
    )
    window = window_with_table()
    window.shell.load_path(source)
    window.shell.wait_for_load()
    window.shell.export_all_sheets()
    exported = openpyxl.load_workbook(target, read_only=True)
    # ٣ بلوكات × (هيدر + ٥ صفوف) + سطرين فاضيين بينهم.
    assert exported[BLOCKED_SHEET].max_row == 3 * (DATA_ROWS + 1) + 2
    window.close()
