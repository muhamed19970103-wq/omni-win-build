"""هارنس الفيكسترا: النص المتوقع مكتوب بالإيد، والفعلي جاي من القارئ.

القاعدة اللي بيمشي عليها الملف: **المتوقع ما بيتولّدش من القارئ**. كل نص متوقع
مكتوب هنا بالحرف زي ما اتكتب في المصدر (نفس اللي المستخدم هيقارنه)، والفعلي هو
اللي `read_tables` رجّعه. الفيكسترا الحقيقية بتتبني كـ`.docx` وبتتحول PDF بـ
LibreOffice — نفس المسار اللي بيطلع منه ملف محمد.

بيطبع جدول: الحالة · الجداول · الأعمدة · الصفوف · الحكم · أول فرق
(متوقع مقابل فعلي). وبيرجع كود ١ لو فيه حالة مش تمام.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from docx import Document  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402
from reportlab.platypus import Table, TableStyle  # noqa: E402

from corpus_pdf import ARABIC_FONT_NAME, _register_fonts, shaped  # noqa: E402
from omni.export.pdf_workbook import read_tables  # noqa: E402

#: نصوص المصدر بالحرف — دي اللي بيتقارن بيها، مش أي حاجة راجعة من القارئ.
AR_DOC = [
    ["البيان", "مدين", "دائن"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["ض.ق.م المستحقة على الموردين", "0.00", "10,032.40"],
    ["رأس المال المدفوع", "0.00", "90,000.00"],
]
EN_DOC = [
    ["Account Name", "Debit Amount", "Credit Amount"],
    ["Cash On Hand", "125,000.00", "0.00"],
    ["Rent Expense", "5,000.00", "0.00"],
    ["Paid In Capital", "0.00", "90,000.00"],
]
AR_FIVE = [
    ["البيان", "مدين", "دائن"],
    ["ض.ق.م المستحقة على الموردين والمقاولين", "0.00", "10,032.40"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["رأس المال المدفوع", "0.00", "90,000.00"],
]
AR_THREE = [
    ["البيان", "مدين", "دائن"],
    ["ض.ق.م المستحقة على الموردين", "0.00", "10,032.40"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["رأس المال المدفوع", "0.00", "90,000.00"],
]
EN_THREE = [
    ["Account Name", "Debit Amount", "Credit Amount"],
    ["Other Receivables From Related Parties", "12,000.00", "0.00"],
    ["Cash On Hand", "0.00", "6,200.00"],
    ["Rent Expense", "5,000.00", "0.00"],
]


@dataclass
class Fixture:
    """حالة واحدة: الملف، والنص المتوقع بالحرف، وكود الخطأ المتوقع لو فيه."""

    name: str
    path: Path
    expected: list[list[str]] = field(default_factory=list)
    error_code: str = ""
    note: str = ""


def _docx_to_pdf(folder: Path, name: str, rows: list[list[str]], *, rtl: bool = False) -> Path:
    """`.docx` فيه جدول → PDF بـLibreOffice (نفس مسار ملف محمد)."""
    from docx.oxml import OxmlElement

    document = Document()
    table = document.add_table(rows=0, cols=len(rows[0]))
    table.style = "Table Grid"
    if rtl:
        table._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
    for values in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, values, strict=True):
            cell.text = value
    source = folder / f"{name}.docx"
    document.save(source)
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", str(source), "--outdir", str(folder)],
        check=True,
        capture_output=True,
        timeout=120,
    )
    return source.with_suffix(".pdf")


def _ruled(path: Path, rows: list[list[str]], *, arabic: bool = False) -> Path:
    """جدول بخطوط مرسوم بـreportlab (حالة الحدود)."""
    sheet = canvas.Canvas(str(path), pagesize=A4)
    if arabic:
        _register_fonts()
    table = Table(rows, colWidths=[240, 100, 100])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black)]))
    if arabic:
        table.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), ARABIC_FONT_NAME)]))
    _width, height = table.wrapOn(sheet, 500, 700)
    table.drawOn(sheet, 40, A4[1] - 90 - height)
    sheet.showPage()
    sheet.save()
    return path


def _drawn(path: Path, rows: list[list[str]], *, arabic: bool = False) -> Path:
    """جدول مرسوم برمجيًا: كل خلية لوحدها، ومفيش خطوط."""
    sheet = canvas.Canvas(str(path), pagesize=A4)
    if arabic:
        _register_fonts()
        sheet.setFont(ARABIC_FONT_NAME, 10)
    y = A4[1] - 90
    for label, debit, credit in rows:
        if arabic:
            # كل النصوص العربية بتترسم مشكّلة — زي أي أداة عربية حقيقية.
            sheet.drawRightString(280, y, shaped(label))
            sheet.drawRightString(380, y, shaped(debit))
            sheet.drawRightString(480, y, shaped(credit))
        else:
            sheet.drawString(40, y, label)
            sheet.drawRightString(380, y, debit)
            sheet.drawRightString(480, y, credit)
        y -= 22
    sheet.showPage()
    sheet.save()
    return path


def _nested(path: Path) -> Path:
    """جدول جوه جدول، مبني بأداة الفيكسترا المشتركة."""
    from corpus_pdf import build_nested_table

    build_nested_table(path)
    return path


AR_MIXED = [
    ["البيان", "مدين", "دائن"],
    ["إجمالي 125,000.00", "0.00", "10,032.40"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["رأس المال المدفوع", "0.00", "90,000.00"],
]


def _ruled_at(path: Path, rows: list[list[str]], xs: list[float]) -> Path:
    """جدول بخطوط على الإحداثيات اللي في ملف الفريق (٦٠ · ١٨٠ · ٢٧٠ · ٣٦٠)."""
    sheet = canvas.Canvas(str(path), pagesize=A4)
    top = A4[1] - 90
    row_height = 20.0
    bottom = top - row_height * len(rows)
    sheet.setLineWidth(0.6)
    for x in xs:
        sheet.line(x, top, x, bottom)
    for index in range(len(rows) + 1):
        y = top - row_height * index
        sheet.line(xs[0], y, xs[-1], y)
    for index, values in enumerate(rows):
        y = top - row_height * (index + 1) + 6
        for column, value in enumerate(values):
            sheet.drawString(xs[column] + 8, y, value)
    sheet.showPage()
    sheet.save()
    return path


def _locked(path: Path, folder: Path) -> Path:
    """PDF محمي بكلمة سر."""
    from pypdf import PdfReader, PdfWriter

    plain = _ruled(folder / "plain.pdf", EN_DOC)
    writer = PdfWriter()
    for page in PdfReader(str(plain)).pages:
        writer.add_page(page)
    writer.encrypt("secret")
    with path.open("wb") as handle:
        writer.write(handle)
    plain.unlink()
    return path


def _fixtures(folder: Path) -> list[Fixture]:
    """الاثنا عشر حالة."""
    broken = folder / "not-a-pdf.pdf"
    broken.write_bytes(b"not a pdf at all")
    return [
        Fixture(
            "ar_doc (وورد عربي حقيقي)", _docx_to_pdf(folder, "ar_doc", AR_DOC, rtl=True), AR_DOC
        ),
        Fixture("en_doc (وورد إنجليزي حقيقي)", _docx_to_pdf(folder, "en_doc", EN_DOC), EN_DOC),
        Fixture(
            "ar3_doc (وورد: خلية ٣ كلمات)",
            _docx_to_pdf(folder, "ar3_doc", AR_THREE, rtl=True),
            AR_THREE,
        ),
        Fixture(
            "ar5_doc (وورد: خلية ٥ كلمات)",
            _docx_to_pdf(folder, "ar5_doc", AR_FIVE, rtl=True),
            AR_FIVE,
        ),
        Fixture("spaces (مرسوم إنجليزي)", _drawn(folder / "spaces.pdf", EN_DOC), EN_DOC),
        Fixture(
            "spaces بخطوط على إحداثيات الفريق",
            _ruled_at(folder / "spaces_ruled.pdf", EN_DOC, [60.0, 180.0, 270.0, 360.0]),
            EN_DOC,
        ),
        Fixture(
            "خلية مختلطة (عربي + رقم)",
            _docx_to_pdf(folder, "ar_mixed", AR_MIXED, rtl=True),
            AR_MIXED,
        ),
        Fixture("مرسوم عربي ٥ صفوف", _drawn(folder / "ar_drawn.pdf", AR_DOC, arabic=True), AR_DOC),
        Fixture(
            "خلية عربي ٣ كلمات (مرسوم)",
            _drawn(folder / "ar_three.pdf", AR_THREE, arabic=True),
            AR_THREE,
        ),
        Fixture(
            "خلية عربي ٥ كلمات (مرسوم)",
            _drawn(folder / "ar_five.pdf", AR_FIVE, arabic=True),
            AR_FIVE,
        ),
        Fixture(
            "خلية إنجليزي ٣ كلمات (مرسوم)",
            _drawn(folder / "en_three.pdf", EN_THREE),
            EN_THREE,
        ),
        Fixture("جدول جوه جدول", _nested(folder / "nested.pdf"), [], note="شكلين في صفحة"),
        Fixture("محمي بكلمة سر", _locked(folder / "locked.pdf", folder), error_code="OMNI-EXT-013"),
        Fixture("مش PDF", broken, error_code="OMNI-EXT-012"),
    ]


def _compare(fixture: Fixture) -> dict[str, object]:  # noqa: PLR0911 - كل فرع حكم مختلف
    """قارن الفعلي بالمتوقع خلية خلية، وارجع سطر الهارنس."""
    row: dict[str, object] = {
        "name": fixture.name,
        "file": fixture.path.name,
        "tables": 0,
        "columns": 0,
        "rows": 0,
        "verdict": "",
        "expected": "",
        "actual": "",
    }
    try:
        blocks = read_tables(fixture.path)
    except Exception as error:
        code = str(getattr(error, "code", type(error).__name__))
        row["verdict"] = "تمام" if fixture.error_code and code == fixture.error_code else "فشل"
        row["actual"] = code
        row["expected"] = fixture.error_code
        return row
    if fixture.error_code:
        row["verdict"] = "فشل"
        row["expected"] = fixture.error_code
        row["actual"] = "مفيش خطأ"
        return row
    if not blocks:
        row["verdict"] = "فشل"
        row["expected"] = "جدول"
        row["actual"] = "مفيش جداول"
        return row
    block = blocks[0]
    got = [list(block.header), *[list(values) for values in block.rows]]
    if not fixture.expected:
        # حالة بنيوية (جدول جوه جدول): المطلوب إنها تتلقى، مش نص معيّن.
        row["tables"] = len(blocks)
        row["columns"] = block.columns
        row["rows"] = len(block.rows)
        row["verdict"] = "تمام" if len(blocks) >= 2 else "فشل"
        row["expected"] = "جدولين"
        row["actual"] = f"{len(blocks)} جدول"
        return row
    row["tables"] = len(blocks)
    row["columns"] = block.columns
    row["rows"] = len(block.rows)
    if len(got) != len(fixture.expected):
        row["verdict"] = "فشل"
        row["expected"] = f"{len(fixture.expected)} صفوف"
        row["actual"] = f"{len(got)} صفوف"
        return row
    for index, (wanted, actual) in enumerate(zip(fixture.expected, got, strict=True)):
        if [str(cell) for cell in wanted] != [str(cell) for cell in actual]:
            row["verdict"] = "فشل"
            row["expected"] = f"صف {index + 1}: {wanted}"
            row["actual"] = f"صف {index + 1}: {actual}"
            return row
    # صف العنوان المكرر جوه الصفوف = فشل، حتى لو باقي الخلايا صح.
    if got and got[0] and got[0] in got[1:]:
        row["verdict"] = "فشل"
        row["expected"] = "صف عنوان واحد"
        row["actual"] = "صف العنوان مكرر"
        return row
    row["verdict"] = "تمام"
    return row


def main(argv: list[str] | None = None) -> int:
    """اطبع جدول الهارنس كامل، وارجع 1 لو فيه حالة مش تمام."""
    parser = argparse.ArgumentParser(description="measure every PDF table fixture")
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    args = parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as folder:
        rows = [_compare(fixture) for fixture in _fixtures(Path(folder))]
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print(
                f"{row['name']}: جداول {row['tables']} · أعمدة {row['columns']} · "
                f"صفوف {row['rows']} · {row['verdict']}"
            )
            if row["verdict"] != "تمام":
                print(f"    متوقع: {row['expected']}")
                print(f"    فعلي:  {row['actual']}")
    return 0 if all(row["verdict"] == "تمام" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
