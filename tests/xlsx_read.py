"""قراءة مصنّف Omni: الورقة بالتسمية، مش بموقعها في الملف.

`xlsx.to_xlsx` بيكتب ورقة «الملخص» الأول — العنوان والعميل واللافتة وعناوين
الأقسام وسطر `عنوان الجدول → اسم الورقة` لكل جدول — وبعدين ورقة لكل جدول
عناوين أعمدتها في الصف 1، وآخر ورقة «المصادر». التستات اللي بتقرا محتوى جدول
بتوصل له من سطر الملخص أو من اسم الورقة، مش من `workbook.active`؛ الشكل ده
اتغيّر في N5 وكان بيكسر 18 تست مثبّتة على الموقع.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

SUMMARY_TITLES = ("الملخص", "Summary")
SOURCES_TITLES = ("المصادر", "Sources")
LINK = " → "


def open_book(path: str | Path):
    """افتح المصنّف للقراءة."""
    return load_workbook(path)


def summary_sheet(workbook) -> Worksheet:
    """ورقة «الملخص»: العنوان والعميل واللافتة وروابط الجداول."""
    for sheet in workbook.worksheets:
        if sheet.title in SUMMARY_TITLES:
            return sheet
    raise AssertionError(f"no summary sheet in {[sheet.title for sheet in workbook.worksheets]}")


def table_sheets(workbook) -> list[tuple[str, Worksheet]]:
    """الجداول بترتيبها: (عنوان الجدول، ورقته) من سطور الملخص اللي بتوصّل القارئ.

    قايمة مش قاموس: جدولين ممكن يكون ليهم نفس العنوان، والورقة التانية بتاخد
    اسم مميّز — القاموس كان بيبلع واحد منهم.
    """
    found: list[tuple[str, Worksheet]] = []
    for row in summary_sheet(workbook).iter_rows():
        for cell in row:
            if isinstance(cell.value, str) and LINK in cell.value:
                caption, _, name = cell.value.partition(LINK)
                found.append((caption, workbook[name]))
    return found


def table_sheet(workbook, caption: str | None = None) -> Worksheet:
    """ورقة جدول واحد: بالعنوان لو اتقال، وإلا الجدول الوحيد في المصنّف."""
    sheets = table_sheets(workbook)
    if caption is None:
        assert len(sheets) == 1, f"expected one table, got {[c for c, _ in sheets]}"
        return sheets[0][1]
    for found_caption, sheet in sheets:
        if found_caption == caption:
            return sheet
    raise AssertionError(f"{caption!r} is not one of {[c for c, _ in sheets]}")


def table_sheet_of(path: str | Path, caption: str | None = None) -> Worksheet:
    """افتح المصنّف وهات ورقة الجدول على طول."""
    return table_sheet(open_book(path), caption)


def every_table_sheet(workbook):
    """كل أوراق الجداول، للتقارير اللي فيها أكتر من جدول."""
    skip = set(SUMMARY_TITLES) | set(SOURCES_TITLES)
    return [sheet for sheet in workbook.worksheets if sheet.title not in skip]


def sources_sheet(workbook) -> Worksheet:
    """ورقة «المصادر» (ملحق المصادر)."""
    for sheet in workbook.worksheets:
        if sheet.title in SOURCES_TITLES:
            return sheet
    raise AssertionError(f"no sources sheet in {[sheet.title for sheet in workbook.worksheets]}")
