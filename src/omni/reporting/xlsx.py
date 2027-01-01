"""Excel export that keeps its arithmetic live.

A derived figure is written as a formula over the cells its inputs landed in,
not as a pasted number, so a reader who changes an input sees the total move.
Excel stores numbers as binary floats, so each figure also carries its exact
decimal text in a column beside its table: the workbook computes, the string
proves.

The two extra columns belong to the table they sit beside. They used to sit at
fixed columns D and E for every table, so any table of four columns or more was
written over them and lost both the exact text and the source link.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.drawing.image import Image as WorkbookImage
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from omni.branding.money import is_money
from omni.format.numbers import money_places
from omni.reporting.model import (
    Figure,
    FormulaCell,
    NumberCell,
    Report,
    ReportError,
    Table,
    formatted_cell,
)
from omni.reporting.numbers import report_number

__all__ = ["to_xlsx"]

#: One empty column between a table's last column and its exact-value column.
EXACT_GAP = 2

EXACT_HEADER = {"ar": "القيمة النصية الدقيقة", "en": "Exact value"}
SOURCE_HEADER = {"ar": "المصدر", "en": "Source"}

#: A money figure reads with a thousands separator and two decimals, the way the
#: Word and HTML exports print it. An integer count carries no decimals.
#: السالب بين قوسين في الإكسل كمان، زي الورق: الصيغة بتغطي الموجب والسالب.
MONEY_FORMAT = "#,##0.00;(#,##0.00)"
COUNT_FORMAT = "#,##0"

#: Excel's own limits: a sheet name is 31 characters and cannot hold these.
SHEET_NAME_LIMIT = 31
_FORBIDDEN_IN_NAME = "[]:*?/\\"

#: The block a report's tables start at, and how far a reader can scroll before
#: the header row leaves the window: the header is frozen and filtered so the
#: client who opens the workbook can sort and filter the figures themselves.
FREEZE_FROM = 3
HEADER_ROW = 2


def _sheet_name(workbook: Workbook, caption: str, lang: str) -> str:
    """A sheet name from a table's caption: legal, unique, and readable."""
    cleaned = "".join(
        " " if character in _FORBIDDEN_IN_NAME else character for character in caption
    )
    name = (cleaned.strip() or ("جدول" if lang == "ar" else "Table"))[:SHEET_NAME_LIMIT]
    taken = {sheet.title for sheet in workbook.worksheets}
    if name not in taken:
        return name
    for index in range(2, 100):
        suffix = f" {index}"
        candidate = name[: SHEET_NAME_LIMIT - len(suffix)] + suffix
        if candidate not in taken:
            return candidate
    raise ReportError(f"too many tables named {caption!r}")


def _number_format(unit: str, note_ar: str, value: Decimal) -> str:
    """How Excel should show this figure: the same digits the printed page shows.

    الورق هو المرجع. الرقم اللي بيتطبع بخانتين عشريتين لازم يظهر في إكسل بخانتين
    برضه: `General` كان بيسيب الرقم على شكل float، فإكسل يشيل فواصل الآلاف ويقص
    الخانات — 333,374.17 على الورق و333374.2 في الملف، و22.50 مقابل 22.5. رقمين
    لنفس القيمة في نسختين من نفس التقرير مش رقمين، ده غلط.
    """
    if is_money(unit, note_ar):
        # خانات العملة نفسها: الين صفر، الدينار الكويتي تلاتة، الجنيه خانتين.
        # ``MONEY_FORMAT`` المحبوس على خانتين كان بيضيّع الخانة التالتة في
        # تقرير الإكسل ويوري الين «1,234.00».
        places = money_places(unit)
        body = "#,##0" + ("." + "0" * places if places else "")
        # الوحدة في صيغة الخانة، فالرقم يفضل رقم والإكسل يعرضه بعملته: خانة
        # بلا EGP في تقرير بيتسلّم لعميل رقم ناقص، وخانة النسبة بلا % نفس الشي.
        shown = f'"{unit}"'
        return f"{body} {shown};({body}) {shown}"
    printed = report_number(value, unit, note_ar).strip("()")
    decimals = len(printed.partition(".")[2])
    body = f"#,##0.{'0' * decimals}" if decimals else COUNT_FORMAT
    return f'{body} "{unit}"' if unit else body


def _write_number(target: Any, cell: NumberCell) -> None:
    """رقم في خلية: النسبة نسبة حقيقية، والباقي رقم بعمله.

    النسبة كانت بتتخزن 2.5 بعلامة % نصية، فأي معادلة بتعيد الحساب
    (`=B9*B10`) كانت بتطلع 2,500,000 بدل 250,000. بقت 0.025 بخانة `0.00%`.
    """
    if cell.unit == "%":
        target.value = float(cell.value) / 100
        target.number_format = _percent_format(cell)
        return
    target.value = float(cell.value)
    target.number_format = _number_format(cell.unit, cell.note_ar, cell.value)


def _percent_format(cell: NumberCell) -> str:
    """خانة النسبة في الإكسل: نسبة حقيقية بعشرين خانة، والوحدة جوه الصيغة."""
    printed = report_number(cell.value, cell.unit, cell.note_ar).strip()
    decimals = len(printed.partition(".")[2].rstrip("% ").rstrip())
    body = "0" + ("." + "0" * decimals if decimals else "")
    return f"{body}%"


def _count_headers(
    widths: dict[int, int], lang: str, exact_column: int, source_column: int
) -> None:
    """عرض العمود بيتحسب من أوسع حاجة فيه — والعنوان نفسه منها.

    العنوانين دول («القيمة النصية الدقيقة» و«المصدر») كانوا مش داخلين الحساب،
    فعمود عنوانه 21 حرف كان عرضه 11 والقراءة بتبقى متداخلة.
    """
    widths[exact_column] = max(widths.get(exact_column, 0), len(EXACT_HEADER[lang]))
    widths[source_column] = max(widths.get(source_column, 0), len(SOURCE_HEADER[lang]))


def _fit_columns(worksheet: Worksheet, widths: dict[int, int]) -> None:
    """Column widths from the widest text the reader will see.

    إكسل بيطبع `###` بدل الرقم لو العمود أضيق من نصه. رقم صح مش مقروء مش
    «شكل وحش»: القارئ مش شايف الرقم خالص، وده أسوأ من رقم غلط باين.
    """
    for column, length in widths.items():
        worksheet.column_dimensions[get_column_letter(column)].width = min(max(length + 2, 10), 60)


def _write_table(  # noqa: PLR0915 - بيكتب جدول كامل: عناوين، أرقام، صيغ، عمودين إضافيين
    worksheet: Worksheet, table: Table, row: int, lang: str, *, caption_row: bool = True
) -> int:
    """Write one table and return the next free row.

    `caption_row=False` بيكتب عناوين الأعمدة في `row` نفسه: الورقة اللي عنوانها
    مكتوب في ورقة الملخص مش محتاجة سطر عنوان فوق الجدول.
    """
    if caption_row:
        caption = table.caption_ar if lang == "ar" else table.caption_en
        worksheet.cell(row=row, column=1, value=caption).font = Font(bold=True)
        row += 1
    headers = table.headers_ar if lang == "ar" else table.headers_en
    widths: dict[int, int] = {}
    for column, name in enumerate(headers, start=1):
        worksheet.cell(row=row, column=column, value=name).font = Font(bold=True)
        widths[column] = len(name)
    # The exact-value and source columns come after this table's own width, so a
    # five-column table no longer overwrites them and they no longer overwrite it.
    exact_column = len(headers) + EXACT_GAP
    source_column = exact_column + 1
    worksheet.cell(row=row, column=exact_column, value=EXACT_HEADER[lang]).font = Font(bold=True)
    worksheet.cell(row=row, column=source_column, value=SOURCE_HEADER[lang]).font = Font(bold=True)
    _count_headers(widths, lang, exact_column, source_column)
    header_row = row
    row += 1
    addresses: dict[str, str] = {}
    written: dict[str, object] = {}
    for cells in table.rows:
        for column, cell in enumerate(cells, start=1):
            if isinstance(cell, NumberCell):
                target = worksheet.cell(row=row, column=column)
                _write_number(target, cell)
                addresses[cell.label_ar] = target.coordinate
                written[cell.label_ar] = cell.value
                printed = report_number(cell.value, cell.unit, cell.note_ar)
                widths[column] = max(widths.get(column, 0), len(printed))
                # القيمة الدقيقة هي اللي في الخانة: النسبة بتتخزن 0.025، فالعمود
                # الدقيق لازم يقول 0.025 مش 2.5 (كان بيقول الرقم المعروض).
                exact = float(cell.value) / 100 if cell.unit == "%" else cell.value
                widths[exact_column] = max(widths.get(exact_column, 0), len(str(exact)))
                worksheet.cell(row=row, column=exact_column, value=str(exact))
                source = worksheet.cell(row=row, column=source_column, value=cell.ref.source_id)
                source.hyperlink = cell.ref.href()
            elif isinstance(cell, FormulaCell):
                expression = cell.expression
                for name in cell.dependencies:
                    if name not in addresses:
                        raise ReportError(
                            f"{cell.label_ar}: dependency {name!r} is not in the rows above it"
                        )
                    expression = expression.replace("{" + name + "}", addresses[name])
                target = worksheet.cell(row=row, column=column, value="=" + expression)
                target.font = Font(italic=True)
                # خانة المعادلة كان فورماتها `General`، فالإكسل بيعرض ناتجها
                # بأرقام عشرية كاملة (1500.5) بدل نفس شكل الورق (1,500.50) —
                # والقاعدة اللي بتقرر الشكل بتقرا الوحدة والملاحظة، مش النوع.
                target.number_format = _number_format(
                    cell.unit,
                    cell.note_ar,
                    cell.value_from(written),  # type: ignore[arg-type]
                )
                printed = report_number(cell.value_from(written), cell.unit, cell.note_ar)  # type: ignore[arg-type]
                widths[column] = max(widths.get(column, 0), len(printed))
                worksheet.cell(row=row, column=exact_column, value=cell.expression)
                source = worksheet.cell(row=row, column=source_column, value=cell.ref.source_id)
                source.hyperlink = cell.ref.href()
                widths[source_column] = max(widths.get(source_column, 0), len(cell.ref.source_id))
            else:
                # نص من الملف بيتكتب نص **صراحة**: openpyxl بيعلّم أي قيمة بتبدأ
                # بـ`=` كصيغة حيّة (`data_type='f'`)، فعمود اسمه «=cmd|…» كان
                # بيتفتح في إكسل كصيغة. الخلية دي نص، مش معادلة.
                text_cell = worksheet.cell(row=row, column=column, value=formatted_cell(cell, lang))
                text_cell.data_type = "s"
                widths[column] = max(widths.get(column, 0), len(formatted_cell(cell, lang)))
        row += 1
    # The reader who wants to work on the numbers gets the header row frozen and
    # a filter over the table: without them every scroll loses the column names.
    worksheet.freeze_panes = f"A{header_row + 1}"
    worksheet.auto_filter.ref = f"A{header_row}:{get_column_letter(source_column)}{row - 1}"
    _fit_columns(worksheet, widths)
    return row + 1


def _plain(worksheet: Any, row: int, column: int, value: str) -> Any:
    """اكتب نص **صراحة**: openpyxl بيعلّم أي قيمة بتبدأ بـ`=` صيغة حيّة.

    اسم عميل اتكتب `=cmd|' /C calc'!A0` كان بيتحول معادلة في A2، وده تنفيذ
    كود على جهاز اللي بيفتح الملف. كل خانة نصية في الشيت بتمر من هنا.
    """
    cell = worksheet.cell(row=row, column=column, value=str(value))
    cell.data_type = "s"
    return cell


def to_xlsx(report: Report, path: str | Path, *, lang: str = "ar") -> Path:
    """Write the report to a workbook, with formulas left as formulas."""
    from omni.commercial.guards import require_export  # noqa: PLC0415 - the gate loads when a file is written

    require_export()
    if lang not in ("ar", "en"):
        raise ReportError(f"lang must be 'ar' or 'en', not {lang!r}")
    workbook = Workbook()
    cover = workbook.active
    # الورقة الأولى «الملخص»: العنوان والعميل واللافتة وروابط الجداول. اسم
    # الورقة كان عنوان التقرير، والجداول كانت بتتحط تحته على نفس الورقة.
    cover.title = ("الملخص" if lang == "ar" else "Summary")[:31]
    # An Arabic report opens on the right, like the Word and HTML exports: without
    # this the sheet reads left to right and the first column lands on the left.
    cover.sheet_view.rightToLeft = lang == "ar"
    _plain(cover, 1, 1, report.title_ar if lang == "ar" else report.title_en)
    cover.cell(row=1, column=1).font = Font(bold=True, size=14)
    # من التقرير ده لمين وبيتكلم عن أنهي يوم: الورد بيطبعهم في الهيدر والفوتر،
    # والإكسل كان بيطلع بلا هوية — ملف بيتسلّم لعميل ومفيهوش اسمه ولا تاريخه.
    identity = " · ".join(
        part
        for part in (
            (report.client_ar if lang == "ar" else report.client_en),
            report.stamp,
        )
        if part
    )
    if identity:
        _plain(cover, 2, 1, identity).font = Font(size=10)
    if report.approval_flag:
        # العلامة على الغلاف: اللي بيفتح الشيت لازم يشوفها قبل ما يلمس رقم.
        _plain(cover, 3, 1, report.approval_flag).font = Font(bold=True, size=10)
    # كل جدول في ورقة لوحده وعناوين أعمدته في **الصف 1**، فالتثبيت `A2` — صف
    # واحد. قبل كده كان الجدول بيتحط تحت 8 صفوف مقدمة على نفس الورقة، فالتثبيت
    # كان بيثبّت الـ8 كلهم وياخد مساحة القراءة على أي تقرير طويل (N5).
    row = 4
    for section in report.sections:
        heading = section.heading_ar if lang == "ar" else section.heading_en
        _plain(cover, row, 1, heading).font = Font(bold=True, size=12)
        row += 1
        for block in section.blocks:
            if isinstance(block, Table):
                caption = block.caption_ar if lang == "ar" else block.caption_en
                name = _sheet_name(workbook, caption, lang)
                sheet = workbook.create_sheet(name)
                sheet.sheet_view.rightToLeft = lang == "ar"
                # العنوان سطر في ورقة الملخص، والجدول بيبدأ بعناوين أعمدته في
                # الصف 1: القارئ بيفتح الورقة فيلاقي الأعمدة مثبتة على طول.
                _write_table(sheet, block, 1, lang, caption_row=False)
                _plain(cover, row, 1, f"{caption} → {name}")
                row += 1
            elif isinstance(block, Figure):
                drawn = Path(block.image_path) if block.image_path else None
                if drawn is not None and drawn.exists():
                    cover.add_image(WorkbookImage(str(drawn)), f"A{row}")
                    _plain(cover, row + 22, 1, f"[chart {block.chart_id}] {block.spec_path}")
                    row += 24
                else:
                    _plain(cover, row, 1, f"[chart {block.chart_id}] {block.spec_path}")
                    row += 2
            else:
                written = cover.cell(
                    row=row, column=1, value=block.text_ar if lang == "ar" else block.text_en
                )
                # نفس حراسة الخلايا: فقرة بتبدأ بـ`=` بيتعلّمها openpyxl صيغة
                # حيّة. النص ده جاي من التقرير نفسه (وممكن من ملف عميل)، فبيتكتب
                # نص صريح زي خلايا الجداول.
                written.data_type = "s"
                row += 1
    # ملحق المصادر: الورد بيحطه في آخر التقرير، والإكسل كان بيطلع بلا أي إشارة
    # للملف اللي جواه الرقم ولا بصمته — ملف بيتسلّم لمراجع ومفيهوش مصدره.
    _write_sources_sheet(workbook, report, lang)
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(target)
    return target


def _write_sources_sheet(workbook: Workbook, report: Report, lang: str) -> None:
    """A sheet listing every source the report cites, with its hash."""
    title = "المصادر" if lang == "ar" else "Sources"
    sheet = workbook.create_sheet(title[:31])
    sheet.sheet_view.rightToLeft = lang == "ar"
    # صف العناوين مثبّت. الورقة دي مالهاش صف عنوان فوق الجدول، فعنوانها في
    # الصف 1 والتثبيت `A2` — `A3` كان بيثبّت أول صف مصدر مع العناوين.
    sheet.freeze_panes = "A2"
    headers = (
        ("العنوان", "المعرّف", "الملف", "sha256")
        if lang == "ar"
        else ("Title", "Id", "File", "sha256")
    )
    widths: dict[int, int] = {}
    for column, name in enumerate(headers, start=1):
        sheet.cell(row=1, column=column, value=name).font = Font(bold=True)
        widths[column] = len(name)
    row = 2
    for ref in report.sources():
        values = (ref.title_for(lang), ref.source_id, ref.path, ref.sha256)
        for column, value in enumerate(values, start=1):
            _plain(sheet, row, column, value)
            widths[column] = max(widths.get(column, 0), len(value))
        row += 1
    # كل ورقة في الملف ليها فلتر على صف العناوين — ورقة المصادر كانت الوحيدة
    # اللي من غير فلتر، فالقارئ مش قادر يرتّبها زي باقي الجداول.
    first_data_row = 2
    if row > first_data_row:
        sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{row - 1}"
    _fit_columns(sheet, widths)
