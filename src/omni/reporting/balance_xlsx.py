"""تصدير ميزان المراجعة إلى Excel بنفس ترتيب الشاشة.

الترتيب هنا **مش** محسوب تاني: نفس قائمة الصفوف اللي الجدول بيرسمها هي اللي
بتتكتب في الملف، بنفس العناوين وبنفس التسلسل. مفيش نسختين من الترتيب تختلفوا،
وده اللي بيخلي «التصدير بنفس ترتيب الشاشة» حقيقة مش وعد.

الرقم بيتكتب في إكسل **رقم** مش نص، عشان العميل يقدر يجمّع ويفلتر؛ والخانة
الفاضية بتفضل فاضية بدل ما تتحوّل صفر.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font

from omni.analysis.trial_balance import parse_amount

__all__ = ["write_balance_xlsx"]

#: الصف اللي بيتجمّد عنده الرأس: أول صف تحت العناوين.
FREEZE_AT = "A2"

#: أقصى عرض عمود زي ما إكسل نفسه بيقبل.
WIDTH_LIMIT = 60

#: عرض أدنى عشان العمود ميبقاش شرطة.
WIDTH_MIN = 8


def _value(cell: Any, *, as_text: bool) -> Any:
    """الخانة زي ما تتكتب: رقم لو هي رقم، ونص غير كده.

    ``as_text`` للأعمدة اللي لازم تفضل نص زي كود الحساب: ``101000`` لو اتكتب
    رقم في إكسل بيبقى ``101000`` ومش بيبان الفرق بينه وبين ``0101000``، وكود
    الحساب بيتقرا بأصفاره.
    """
    if cell is None:
        return ""
    text = str(cell)
    if not text.strip():
        return ""
    if as_text:
        return text
    number = parse_amount(text)
    return number if number is not None else text


def write_balance_xlsx(
    headers: Sequence[str],
    rows: Sequence[Sequence[Any]],
    path: str | Path,
    *,
    caption: str = "",
    text_columns: Sequence[int] = (),
) -> Path:
    """اكتب `rows` بترتيبها في `path`، برأس `headers`، وارجّع الملف."""
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = (caption or "Trial balance")[:31]
    sheet.append([str(header) for header in headers])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    keep_text = set(text_columns)
    for row in rows:
        sheet.append([_value(cell, as_text=index in keep_text) for index, cell in enumerate(row)])
    sheet.freeze_panes = FREEZE_AT
    for index, header in enumerate(headers, start=1):
        width = WIDTH_MIN
        for row in rows:
            width = max(
                width, min(WIDTH_LIMIT, len(str(row[index - 1] if index <= len(row) else "")) + 2)
            )
        sheet.column_dimensions[sheet.cell(row=1, column=index).column_letter].width = max(
            width, len(str(header)) + 2
        )
    target = Path(path)
    workbook.save(target)
    return target
