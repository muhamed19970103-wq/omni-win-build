"""سقف الجداول لكل ورقة، مش للملف كله.

ملف مكتب حقيقي (٢٦ ورقة، شهر لكل بلوك) محتاج ٧٤ جدول. السقف كان ٥٠ **للملف**،
فالورقات اللي في آخر الملف كانت بتطلع صفر جداول من غير أي كلمة — المستخدم
بيفتح ورقة ويلاقيها فاضية وهي فيها ٤٢٠ صف. التست ده بيبني مصنف مُصنّع (مفيش
بيانات عميل هنا) ويتأكد إن كل ورقة بتاخد جداولها، وإن أي قطع بيبان في تقرير
الاستيراد.
"""

from __future__ import annotations

from pathlib import Path

import openpyxl

from omni.ingest.engine import MAX_TABLES_PER_FILE, IngestOptions, ingest

#: كل ورقة فيها ٣ بلوكات (٣ أشهر)، ومجموع الملف فوق السقف القديم بفرق واضح.
SHEETS = 20
BLOCKS_PER_SHEET = 3
ROWS_PER_BLOCK = 4


def three_block_workbook(path: Path) -> Path:
    """مصنف مُصنّع: كل ورقة ٣ بلوكات، كل بلوك هيدر بتاعه وسطر فاضي قبله."""
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for sheet_index in range(SHEETS):
        sheet = workbook.create_sheet(f"ورقة {sheet_index + 1}")
        for block in range(BLOCKS_PER_SHEET):
            if block:
                sheet.append([])
            sheet.append(["الحساب", "مدين", "دائن"])
            for row in range(ROWS_PER_BLOCK):
                sheet.append([f"حساب {row}", row + 1, row + 2])
    workbook.save(path)
    return path


def test_every_sheet_keeps_its_tables_past_the_old_file_wide_ceiling(tmp_path: Path) -> None:
    """٢٠ ورقة × ٣ بلوكات = ٦٠ جدول: كلهم موجودين، ومفيش ورقة فاضية."""
    path = three_block_workbook(tmp_path / "بلوكات.xlsx")
    result = ingest(path, options=IngestOptions(include_hidden=True))
    assert SHEETS * BLOCKS_PER_SHEET > MAX_TABLES_PER_FILE, (
        "the fixture must exceed the ceiling, otherwise it proves nothing"
    )
    assert len(result.tables) == SHEETS * BLOCKS_PER_SHEET
    empty = [
        sheet.name
        for sheet in result.report.sheets
        if not any(str(table.sheet) == sheet.name for table in result.tables)
    ]
    assert empty == [], f"sheets that came back with no table at all: {empty}"


def test_a_sheet_over_the_ceiling_says_how_much_it_dropped(tmp_path: Path) -> None:
    """الورقة اللي فوق السقف بتقول الرقم، مش بتسكت على نصها."""
    path = three_block_workbook(tmp_path / "بلوكات.xlsx")
    result = ingest(path, options=IngestOptions(include_hidden=True, max_tables=1))
    kept = [table for table in result.tables if str(table.sheet) == "ورقة 1"]
    assert len(kept) == 1
    dropped = [
        issue for issue in result.report.issues if issue.get("code") == "OMNI-ING-050"
    ]
    assert dropped, "a cut sheet must be reported, not silently shortened"
    assert dropped[0]["context"] == {
        "sheet": "ورقة 1",
        "tables": BLOCKS_PER_SHEET,
        "kept": 1,
    }
