"""PDF → Excel: الجداول اللي القارئ لقاها، بتتكتب في مصنف.

مسار واحد لكل اللي بيصدّر جداول PDF: الشاشة وسطر الأوامر والتستات كلهم بينادوا
`pdf_to_excel`. مسارين متوازيين معناهم عيبين متوازيين بعد شهر.

**الربط بالاسم المعرّف، مش بالإحداثيات.** كل بلوك بيتكتب بياخد اسمًا في المصنف
(`PDF_جدول_1`)، وأي صيغة في أي شيت تكتب `=SUM(PDF_جدول_1)` أو تشاور على عمود
منه. الصيغة اللي بتشاور على `Sheet2!A1:A40` بتتكسر بصمت أول ما البلوك يتحرك،
والقارئ بيفتكر الرقم محدّث وهو مش — وده أخطر من إن الصيغة تفشل.
"""

from __future__ import annotations

import re
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from omni.extract import ExtractOptions, extract_document
from omni.extract.models import TableGrid
from omni.extract.pdf import open_document
from omni.extract.tables import detect_page_tables
from omni.storage.xlsx_stream import ExportError, sheet_name

#: أسماء الأعمدة اللي بتتكتب كأرقام: رقم عربي أو لاتيني، بفاصلة آلاف، بكسور،
#: وبأقواس أو بعلامة سالب في الآخر (شكل كشوف البنك المصري).
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_NUMBER = re.compile(r"^\(?\s*-?\d[\d,]*(?:\.\d+)?\s*\)?-?$")

#: أقل عدد أعمدة ممكن يتعكس ترتيبها في جدول عربي.
MIN_COLUMNS_TO_MIRROR = 2
#: طول اسم الاسم المعرّف المسموح في إكسل.
NAME_PREFIX = "PDF_جدول_"
#: اسم ورقة الفهرس في المصنف الجديد.
INDEX_SHEET = "الفهرس"
#: بادئة أسماء جداول المستند (وورد/بوربوينت) في المصنف.
DOC_NAME_PREFIX = "DOC_جدول_"


@dataclass(frozen=True)
class TableBlock:
    """جدول واحد جاهز للكتابة: خلاياه واسمه في المصنف."""

    name: str
    sheet: str
    header: list[str]
    rows: list[list[str]]
    pages: tuple[int, ...] = ()
    confidence: float = 0.0

    @property
    def columns(self) -> int:
        """عدد الأعمدة (أوسع صف)."""
        return max((len(row) for row in [self.header, *self.rows]), default=0)

    @property
    def last_row(self) -> int:
        """رقم آخر صف في الورقة (١ = أول صف)."""
        return len(self.rows) + (1 if self.header else 0)


@dataclass
class PdfExcelResult:
    """ما نتج عن التصدير: الملف، والبلوكات، وأسماؤها."""

    path: Path
    blocks: list[TableBlock] = field(default_factory=list)
    #: أسماء الأعمدة الرقمية اللي اتولدت (`PDF_جدول_1_Amount`). محمد بيكتب
    #: `=SUM(...)` بالاسم ده، فلازم الشاشة تقوله.
    column_names: list[str] = field(default_factory=list)
    rows: int = 0
    sheets: int = 0
    bytes: int = 0
    seconds: float = 0.0

    @property
    def names(self) -> list[str]:
        """أسماء البلوكات في المصنف، بالترتيب."""
        return [block.name for block in self.blocks]


#: حروف عربية وأشكالها التقديمية: وجود أي واحد منهم بيقول إن الخلية عربية.
_ARABIC = re.compile(r"[\u0590-\u08ff\ufb1d-\ufdff\ufe70-\ufeff]")
#: مقطع لاتيني/رقمي جوه نص عربي: بيفضل مقروء من الشمال لليمين زي ما هو.
_LTR_RUN = re.compile(r"[0-9A-Za-z][0-9A-Za-z.,:/\-]*")


def _logical(text: str) -> str:
    """نص الخلية زي ما كتبه صاحب الملف: تطبيع NFKC وبس.

    الترتيب بيتحسب في مكان واحد — `grid_finder._cell_text` — اللي بيرتّب الكلمات
    على محور x حسب اتجاه النص وبيرجّع كل كلمة لترتيبها مرة واحدة. العكس هنا كان
    بيعكس النص **تاني**، فالخلية العربية كانت بترجع مقلوبة أو متقدّمة كلمة
    («الموردين ض.ق.م المستحقة على»). الهنا تطبيع وبس، مفيش عكس.
    """
    return unicodedata.normalize("NFKC", str(text)).strip()


def _value(text: str) -> Any:
    """الخلية كما هي: رقم لو شكلها رقم، وإلا نص.

    «1,234.50» → 1234.5 · «(500)» → -500 · «500-» → -500 · «٠٫٥»؟ الفاصلة
    العربية العشرية مش رقم في إكسل، فبتفضل نص زي ما هي بدل ما تتقرا غلط.
    """
    raw = str(text).strip()
    if not raw:
        return ""
    candidate = raw.translate(_ARABIC_DIGITS)
    if not _NUMBER.match(candidate):
        return raw
    negative = candidate.startswith("(") or candidate.endswith("-")
    digits = candidate.strip("()").rstrip("-").strip().replace(",", "")
    try:
        number = float(digits)
    except ValueError:
        return raw
    if negative:
        number = -number
    if number.is_integer() and "." not in digits:
        return int(number)
    return number


def _is_number_cell(text: str) -> bool:
    """الخلية رقم؟ (بعد التطبيع، وقبل أي تحويل نصي)."""
    return bool(_NUMBER.match(unicodedata.normalize("NFKC", str(text)).strip()))


def _right_to_left(cells: list[list[str]]) -> bool:
    """الجدول مرسوم من اليمين لليسار؟ (وورد عربي بيعكس ترتيب الأعمدة في الـPDF).

    الإشارة من الأرقام: في الجدول المحاسبي العمود الأول أسماء والخانات اللي بعده
    أرقام. لو الأول رقمي والآخر نصّي، الجدول معكوس — فالأعمدة بتترجع لترتيبها.
    """
    if not cells or len(cells[0]) < MIN_COLUMNS_TO_MIRROR:
        return False
    first = sum(1 for row in cells if row and _is_number_cell(row[0]))
    last = sum(1 for row in cells if row and _is_number_cell(row[-1]))
    return first > last


def _orient(cells: list[list[str]]) -> list[list[str]]:
    """أعمدة الجدول بترتيب قراءته: العربي المرسوم من اليمين بيتعكس مرة واحدة."""
    if not _right_to_left(cells):
        return cells
    return [list(reversed(row)) for row in cells]


def _block_extent(blocks: list[TableBlock], start_row: int, start_column: int) -> tuple[int, int]:
    """آخر صف وآخر عمود البلوكات هتاخدهم لو اتلزقت من (start_row, start_column)."""
    row = start_row
    width = 1
    for block in blocks:
        if block.header:
            row += 1
        row += len(block.rows)
        width = max(width, block.columns)
        row += 1  # سطر فاضي بين بلوك وبلوك
    return max(row - 1, start_row), start_column + width - 1


def formula_conflicts(
    target: str | Path, sheet: str, cell: str, blocks: list[TableBlock]
) -> list[str]:
    """الخلايا اللي فيها صيغة (أو أسماء معرّفة) هتتغطى لو البلوكات اتلزقت هنا.

    الكتابة فوق صيغة بتغيّر قيمة محسوبة **بصمت**: الصيغة تفضل زي ما هي ورقم
    الميزان يتغيّر. الدالة دي بتجمع اللي هيتغطى عشان الشاشة تسأل قبل الكتابة.
    """
    from openpyxl import load_workbook  # noqa: PLC0415 - قراءة مصنف موجود
    from openpyxl.utils import get_column_letter  # noqa: PLC0415

    path = Path(target)
    if not path.exists():
        return []
    workbook = load_workbook(path)
    if sheet not in workbook.sheetnames:
        return []
    worksheet = workbook[sheet]
    start_column, start_row = _split_cell(cell)
    last_row, last_column = _block_extent(blocks, start_row, start_column)
    found: list[str] = []
    for row in worksheet.iter_rows(
        min_row=start_row, max_row=last_row, min_col=start_column, max_col=last_column
    ):
        for entry in row:
            value = entry.value
            if isinstance(value, str) and value.strip().startswith("="):
                found.append(f"{get_column_letter(entry.column)}{entry.row}")
    for name, defined in workbook.defined_names.items():
        reference = str(getattr(defined, "attr_text", "") or "")
        if f"'{sheet}'" not in reference and f"{sheet}!" not in reference:
            continue
        for part in reference.split(","):
            cells = part.split("!")[-1].replace("$", "")
            try:
                first, _, last = cells.partition(":")
                left, top = _split_cell(first)
                right, bottom = _split_cell(last or first)
            except ExportError:
                continue
            overlaps = not (
                right < start_column or left > last_column or bottom < start_row or top > last_row
            )
            if overlaps:
                found.append(f"الاسم {name}")
    return found


def _blocks(tables: list[TableGrid], *, minimum_confidence: float) -> list[TableBlock]:
    """الجداول اللي ثقتها فوق الحد، بأسماء معرّفة متسلسلة."""
    blocks: list[TableBlock] = []
    taken: set[str] = set()
    for table in tables:
        if table.confidence < minimum_confidence:
            continue
        cells = _orient([list(row) for row in table.cells])
        if not cells or not any(any(cell.strip() for cell in row) for row in cells):
            continue
        # العنوان بيتاخد من **نفس** الصف اللي اتوجّه (الجدول العربي معكوس الأعمدة).
        raw_header = list(cells[0]) if cells else []
        header = [_logical(cell) for cell in raw_header]
        body = cells[1:] if cells and [_logical(c) for c in cells[0]] == header else cells
        index = len(blocks) + 1
        # اسم الورقة «جدول N»: اسم من عنوان الجدول بيطلع نصًّا زي «Description Qty»،
        # والاسم الثابت بيخلي أي حد يلاقي الجدول اللي عايزه.
        title = sheet_name(f"جدول {index}", index - 1, taken)
        blocks.append(
            TableBlock(
                name=f"{NAME_PREFIX}{index}",
                sheet=title,
                header=header,
                rows=[[_logical(cell) for cell in row] for row in body],
                pages=tuple(table.pages) or (table.page,),
                confidence=table.confidence,
            )
        )
    return blocks


def read_tables(source: str | Path, *, minimum_confidence: float = 0.5) -> list[TableBlock]:
    """جداول الـPDF كبلوكات جاهزة للكتابة (مفيش كتابة هنا)."""
    # بلوك لكل جدول في صفحته: كشف ١١ صفحة كان بيتلحّم في ورقة واحدة
    # بـ275 صف، والمستخدم مش عارف فين صفحة ٢ تبدأ.
    result = extract_document(Path(source), ExtractOptions(ocr=False, stitch=False))
    return _blocks(list(result.report.tables), minimum_confidence=minimum_confidence)


def preview_first_page_tables(
    source: str | Path, *, minimum_confidence: float = 0.5
) -> list[TableBlock]:
    """Read only first-page tables; full-document metadata and signatures can wait."""
    document = open_document(Path(source))
    try:
        if not document.page_count:
            return []
        return _blocks(detect_page_tables(document[0], 0), minimum_confidence=minimum_confidence)
    finally:
        document.close()


def pdf_to_excel(
    source: str | Path,
    target: str | Path,
    *,
    sheet: str | None = None,
    cell: str = "A1",
    minimum_confidence: float = 0.5,
    index: bool = True,
    overwrite_formulas: bool = False,
) -> PdfExcelResult:
    """الجداول من `source` للمصنف `target`.

    `sheet=None` معناه مصنف جديد، ورقة لكل جدول. واسم شيت معناه إن البلوك
    بيتلزق في مصنف موجود عند الخلية `cell`، وباقي الشيتات ما بتتلمسش.
    `index=False` بيمنع شيت «الفهرس» في المصنف الجديد؛ الفهرس اختياري.
    """
    blocks = read_tables(source, minimum_confidence=minimum_confidence)
    if not blocks:
        raise ExportError(
            "مفيش جداول في الملف ده — مفيش حاجة تتكتب في إكسل",
            code="OMNI-EXP-030",
            context={"source": str(source)},
        )
    if sheet is None:
        return _new_workbook(blocks, Path(target), index=index)
    conflicts = formula_conflicts(target, sheet, cell, blocks)
    if conflicts and not overwrite_formulas:
        # مفيش كتابة فوق صيغة من غير قرار صريح من المستخدم.
        raise ExportError(
            "المساحة دي فيها صيغ: " + "، ".join(conflicts[:8]) + ". الكتابة هتغيّر قيمتها.",
            code="OMNI-EXP-034",
            context={"target": str(target), "sheet": sheet, "cell": cell},
        )
    return _place_into(blocks, Path(target), sheet=sheet, cell=cell)


def docx_to_excel(
    source: str | Path,
    target: str | Path,
    *,
    sheet: str | None = None,
    cell: str = "A1",
    index: bool = True,
    overwrite_formulas: bool = False,
) -> PdfExcelResult:
    """جداول المستند (وورد/بوربوينت) للمصنف — بنفس كاتب PDF بالحرف.

    مسار واحد للتصدير: نفس `_new_workbook` ونفس `_place_into` ونفس فحص
    التعارض. الفرق الوحيد إن البلوكات بتيجي من قارئ المستند بدل قارئ الـPDF،
    والأسماء المعرّفة بتبدأ بـ`DOC_جدول_` بدل `PDF_جدول_`.
    """
    from omni.readers.ooxml import read_docx, read_pptx  # noqa: PLC0415 - قارئ المستند

    path = Path(source)
    outline = read_docx(path) if path.suffix.lower() == ".docx" else read_pptx(path)
    blocks = blocks_from_document(outline)
    if not blocks:
        raise ExportError(
            "مفيش جداول في المستند ده — مفيش حاجة تتكتب في إكسل",
            code="OMNI-EXP-030",
            context={"source": str(source)},
        )
    destination = Path(target)
    if sheet is None and destination.exists():
        # مصنف موجود: الأوراق الجديدة بتتضاف جواه، والملف القديم ما بيتكتبش من
        # الأول. المسار القديم كان بيعمل مصنف جديد ويحل محل الملف — يعني شيتات
        # وصيغ محمد بتختفي من غير سؤال.
        return _place_into(blocks, destination, sheet=None, cell=cell)
    if sheet is None:
        return _new_workbook(blocks, destination, index=index)
    conflicts = formula_conflicts(target, sheet, cell, blocks)
    if conflicts and not overwrite_formulas:
        raise ExportError(
            "المساحة دي فيها صيغ: " + "، ".join(conflicts[:8]) + ". الكتابة هتغيّر قيمتها.",
            code="OMNI-EXP-034",
            context={"target": str(target), "sheet": sheet, "cell": cell},
        )
    return _place_into(blocks, destination, sheet=sheet, cell=cell)


def _is_a_title_row(row: list[str]) -> bool:
    """صف فيه عنوان واحد بس على أعمدة كتير = عنوان جدول، مش صف عناوين أعمدة."""
    filled = [str(cell).strip() for cell in row if str(cell).strip()]
    return len(row) > 1 and len(filled) == 1


def _looks_like_a_header_row(row: list[str]) -> bool:
    """صف عناوين حقيقي: فيه خلية واحدة على الأقل مش رقم.

    صف كله أرقام مش عناوين — ده أول صف بيانات، ولو خدناه عنوان يبقى ضيّعنا صف
    وكتبنا رقم مبلغ في اسم معرّف (`DOC_جدول_2_125_000_00` بدل `عمود_2`).
    """
    for cell in row:
        text = str(cell).strip()
        if text and not _is_a_number(text):
            return True
    return False


def _is_a_number(text: str) -> bool:
    """«125,000.00» و«(10,032.40)» أرقام، و«البند» لأ."""
    cleaned = str(text).strip().replace(",", "").replace("٬", "")
    negative = cleaned.startswith("(") and cleaned.endswith(")")
    if negative:
        cleaned = cleaned[1:-1]
    cleaned = cleaned.lstrip("+-").strip()
    try:
        float(cleaned)
    except ValueError:
        return False
    return True


def blocks_from_document(outline: Any) -> list[TableBlock]:
    """جداول المستند بلوكات جاهزة للكتابة: أول صف عناوين والباقي صفوف."""
    blocks: list[TableBlock] = []
    for table in getattr(outline, "tables", ()) or ():
        cells = [list(row) for row in table.cells]
        if not cells:
            continue
        header = cells[0]
        rows = cells[1:]
        if _is_a_title_row(header):
            # صف عنوان مدموج (خلية واحدة على كل الأعمدة) مش صف عناوين: ده اسم
            # الجدول، وصف الأعمدة هو اللي بعده — بشرط إنه فعلًا صف عناوين.
            header = rows[0] if rows else []
            rows = rows[1:] if rows else []
        if not _looks_like_a_header_row(header):
            # مفيش صف عناوين حقيقي (كله أرقام): الصف اللي اتاخد عنوان هو نفسه
            # بيانات، فبيرجع مكانه في الجدول — وإلا أول صف بيتاكل.
            rows = [header, *rows] if header else rows
            header = []
        width = max((len(row) for row in cells), default=0)
        header = [str(cell).strip() for cell in header] + [""] * (width - len(header))
        # كل عمود بياخد اسمًا: العمود اللي مالهوش عنوان بيتسمّى برقمه، وإلا
        # `=SUM()` على العمود ده متبقاش موجودة أصلًا.
        header = [title or f"عمود {index + 1}" for index, title in enumerate(header)]
        number = len(blocks) + 1
        blocks.append(
            TableBlock(
                name=f"{DOC_NAME_PREFIX}{number}",
                sheet=f"جدول {number}",
                header=[str(cell) for cell in header],
                rows=[[str(cell) for cell in row] for row in rows],
            )
        )
    return blocks


def _unique(workbook: Any, base: str) -> str:
    """اسم مش مستعمل في المصنف: `base`، وبعده `base_2` و`base_3` وهكذا."""
    name = base
    suffix = 1
    while name in workbook.defined_names:
        suffix += 1
        name = f"{base}_{suffix}"
    return name


def _name_part(text: str) -> str:
    """جزء من اسم معرّف: حروف وأرقام وشرطة سفلية بس، زي ما إكسل بيقبل."""
    cleaned = re.sub(r"[^\w\u0600-\u06FF]+", "_", str(text).strip())
    return cleaned.strip("_") or "عمود"


def _numeric_columns(block: TableBlock) -> list[tuple[int, str]]:
    """أعمدة البلوك اللي كل خلاياها أرقام (أو فاضية): (رقم العمود، عنوانه)."""
    out: list[tuple[int, str]] = []
    for column, title in enumerate(block.header):
        values = [row[column] for row in block.rows if column < len(row)]
        filled = [value for value in values if str(value).strip()]
        if not filled:
            continue
        if all(isinstance(_value(value), (int, float)) for value in filled):
            out.append((column, title))
    return out


def _write_block_sheet(workbook: Any, block: TableBlock, bold: Any) -> int:
    """ورقة واحدة للبلوك: العنوان، الصفوف، والاسم المعرّف على البلوك."""
    worksheet = workbook.add_worksheet(block.sheet)
    worksheet.right_to_left()
    width = max(block.columns, 1)
    worksheet.set_column(0, width - 1, 18)
    row = 0
    if block.header:
        worksheet.write_row(0, 0, block.header, bold)
        worksheet.freeze_panes(1, 0)
        worksheet.repeat_rows(0)
        row = 1
    for values in block.rows:
        worksheet.write_row(row, 0, [_value(item) for item in values])
        row += 1
    workbook.define_name(
        block.name,
        f"='{block.sheet}'!$A$1:${_letter(width)}${max(block.last_row, 1)}",
    )
    return len(block.rows)


def _define_column_names(workbook: Any, block: TableBlock) -> list[tuple[str, str, str]]:
    """اسم معرّف لكل عمود رقمي: العميل عايز «مجموع المبلغ»، مش مجموع كل حاجة.

    بيرجّع (اسم الورقة، عنوان العمود، الاسم المعرّف) للفهرس.
    """
    rows: list[tuple[str, str, str]] = []
    first_data_row = 2 if block.header else 1
    last_data_row = max(first_data_row + len(block.rows) - 1, first_data_row)
    for column, title in _numeric_columns(block):
        letter = _letter(column + 1)
        column_name = f"{block.name}_{_column_part(title, column)}"
        workbook.define_name(
            column_name,
            f"='{block.sheet}'!${letter}${first_data_row}:${letter}${last_data_row}",
        )
        rows.append((block.sheet, title, column_name))
    return rows


def _write_index(
    index: Any,
    blocks: list[TableBlock],
    column_rows: list[tuple[str, str, str]],
    bold: Any,
    link: Any,
) -> None:
    """الفهرس: قايمة الجداول بلينكات، وتحتـها مجاميع الأعمدة من الأسماء."""
    for column, title in enumerate(("الجدول", "الصفحة", "الصفوف", "الأعمدة")):
        index.write(0, column, title, bold)
    index.set_column(0, 0, 26)
    index.set_column(1, 4, 14)
    row = 1
    for block in blocks:
        index.write_url(row, 0, f"internal:'{block.sheet}'!A1", link, block.sheet)
        index.write(row, 1, ", ".join(str(page + 1) for page in block.pages))
        index.write_number(row, 2, len(block.rows))
        index.write_number(row, 3, block.columns)
        row += 1
    if not column_rows:
        return
    row += 1
    index.write(row, 0, "مجاميع الأعمدة", bold)
    row += 1
    for column, title in enumerate(("الجدول", "العمود", "المجموع")):
        index.write(row, column, title, bold)
    row += 1
    for sheet_title, column_title, column_name in column_rows:
        index.write(row, 0, sheet_title)
        index.write(row, 1, column_title)
        index.write_formula(row, 2, f"=SUM({column_name})")
        row += 1


def _new_workbook(blocks: list[TableBlock], target: Path, *, index: bool = True) -> PdfExcelResult:
    """مصنف جديد: ورقة لكل جدول، اسم معرّف على كل بلوك وكل عمود رقمي، وفهرس."""
    import xlsxwriter  # noqa: PLC0415 - الكاتب بيتحمّل عند التصدير بس

    from omni.commercial.guards import require_export  # noqa: PLC0415 - بوّابة التصدير

    require_export()
    target.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    workbook = xlsxwriter.Workbook(str(target), {"strings_to_numbers": False})
    bold = workbook.add_format({"bold": True})
    link = workbook.add_format({"bold": True, "font_color": "#0B5FA5", "underline": 1})
    written = 0
    column_rows: list[tuple[str, str, str]] = []
    try:
        sheet_index = workbook.add_worksheet(INDEX_SHEET) if index else None
        if sheet_index is not None:
            sheet_index.right_to_left()
        for block in blocks:
            written += _write_block_sheet(workbook, block, bold)
            column_rows.extend(_define_column_names(workbook, block))
        if sheet_index is not None:
            _write_index(sheet_index, blocks, column_rows, bold, link)
    finally:
        workbook.close()
    return PdfExcelResult(
        path=target,
        blocks=blocks,
        column_names=[name for _sheet, _title, name in column_rows],
        rows=written,
        sheets=len(blocks) + (1 if index else 0),
        bytes=target.stat().st_size,
        seconds=time.perf_counter() - started,
    )


def _new_sheet_in(workbook: Any, block: TableBlock) -> tuple[Any, str, int, int]:
    """ورقة جديدة جوه مصنف موجود، باسم البلوك ومش متكرر: (الورقة، اسمها، عمود، صف)."""
    name = block.sheet
    suffix = 1
    while name in workbook.sheetnames:
        suffix += 1
        name = f"{block.sheet} ({suffix})"
    return workbook.create_sheet(name), name, 1, 1


def _place_into(
    blocks: list[TableBlock], target: Path, *, sheet: str | None, cell: str
) -> PdfExcelResult:
    """اكتب البلوكات في مصنف موجود، وباقي الشيتات زي ما هي.

    `sheet=None` معناه **أوراق جديدة جوه نفس المصنف** — مفيش ورقة قديمة
    بتتلمس ومفيش شيت بيتمسح. واسم شيت معناه لزق عند الخلية `cell` في الورقة دي.
    """
    from openpyxl import load_workbook  # noqa: PLC0415 - قراءة مصنف موجود
    from openpyxl.styles import Font  # noqa: PLC0415
    from openpyxl.utils import get_column_letter  # noqa: PLC0415
    from openpyxl.workbook.defined_name import DefinedName  # noqa: PLC0415

    from omni.commercial.guards import require_export  # noqa: PLC0415 - بوّابة التصدير

    require_export()
    if not target.exists():
        raise ExportError(
            "المصنف اللي هيتلزق فيه مش موجود",
            code="OMNI-EXP-031",
            context={"target": str(target)},
        )
    workbook = load_workbook(target)
    if sheet is not None and sheet not in workbook.sheetnames:
        raise ExportError(
            "الشيت المطلوب مش في المصنف",
            code="OMNI-EXP-032",
            context={"target": str(target), "sheet": sheet, "sheets": workbook.sheetnames},
        )
    started = time.perf_counter()
    written = 0
    placed: list[TableBlock] = []
    placed_columns: list[str] = []
    start_column, row = _split_cell(cell) if sheet is not None else (1, 1)
    for block in blocks:
        if sheet is None:
            worksheet, target_sheet, start_column, row = _new_sheet_in(workbook, block)
        else:
            worksheet, target_sheet = workbook[sheet], sheet
        if block.header:
            for offset, title in enumerate(block.header):
                worksheet.cell(row=row, column=start_column + offset, value=title).font = Font(
                    bold=True
                )
            first_data = row + 1
            row += 1
        else:
            first_data = row
        for values in block.rows:
            for offset, item in enumerate(values):
                worksheet.cell(row=row, column=start_column + offset, value=_value(item))
            row += 1
            written += 1
        last_column = start_column + max(block.columns, 1) - 1
        reference = (
            f"'{target_sheet}'!${get_column_letter(start_column)}${first_data}"
            f":${get_column_letter(last_column)}${max(row - 1, first_data)}"
        )
        name = _unique(workbook, block.name)
        workbook.defined_names[name] = DefinedName(name, attr_text=reference)
        for column, title in _numeric_columns(block):
            letter = get_column_letter(start_column + column)
            column_name = _unique(workbook, f"{name}_{_column_part(title, column)}")
            workbook.defined_names[column_name] = DefinedName(
                column_name,
                attr_text=(
                    f"'{target_sheet}'!${letter}${first_data}:${letter}${max(row - 1, first_data)}"
                ),
            )
            placed_columns.append(column_name)
        placed.append(
            TableBlock(
                name=name,
                sheet=target_sheet,
                header=block.header,
                rows=block.rows,
                pages=block.pages,
                confidence=block.confidence,
            )
        )
        row += 1
    workbook.save(target)
    return PdfExcelResult(
        path=target,
        blocks=placed,
        column_names=placed_columns,
        rows=written,
        sheets=len(workbook.sheetnames),
        bytes=target.stat().st_size,
        seconds=time.perf_counter() - started,
    )


def _column_part(title: str, column: int) -> str:
    """اسم الجزء الأخير من الاسم المعرّف: عنوان العمود، أو رقمه لو مفيش عنوان.

    عمود من غير عنوان مش معناه عمود من غير اسم: `=SUM(DOC_جدول_1_عمود_2)` لازم
    تشتغل زي `=SUM(DOC_جدول_1_المبلغ)`.
    """
    cleaned = re.sub(r"[^\w\u0600-\u06FF]+", "_", str(title).strip()).strip("_")
    return cleaned or f"عمود_{column + 1}"


def _split_cell(cell: str) -> tuple[int, int]:
    """«C5» → (العمود ٣، الصف ٥) — بأرقام تبدأ من ١ زي إكسل."""
    match = re.fullmatch(r"\s*([A-Za-z]+)(\d+)\s*", str(cell))
    if match is None:
        raise ExportError(
            "الخلية لازم تكون زي C5",
            code="OMNI-EXP-033",
            context={"cell": str(cell)},
        )
    column = 0
    for character in match.group(1).upper():
        column = column * 26 + (ord(character) - ord("A") + 1)
    return column, int(match.group(2))


def _letter(column: int) -> str:
    """رقم العمود → حرفه (١ → A)."""
    letters = ""
    while column:
        column, remainder = divmod(column - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return letters or "A"
