"""هارنس الفيكسترا: كل حالة جدول في سطر واحد — متوقع/فعلي، خلية خلية.

الفكرة إن كل الأرقام تبان مرة واحدة بدل حالة حالة: الملف، عدد الجداول، عدد
الأعمدة، الصفوف، وأول خلية مش متطابقة (أو «تمام»). بيتبني كل ملف هنا، فمفيش
اعتماد على ملفات مش في الشجرة.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402
from reportlab.platypus import Table, TableStyle  # noqa: E402

from corpus_pdf import ARABIC_FONT_NAME, _register_fonts, shaped  # noqa: E402
from omni.export.pdf_workbook import _logical, read_tables  # noqa: E402


@dataclass
class Fixture:
    """حالة واحدة: الملف، وشكل الجدول اللي المفروض يطلع."""

    name: str
    path: Path
    expected: list[list[str]] = field(default_factory=list)
    columns: int = 0
    rows: int = 0
    note: str = ""


def _ruled(path: Path, rows: list[list[str]], *, arabic: bool = False) -> Path:
    """جدول بخطوط — نفس شكل اللي بيطلع من وورد/LibreOffice."""
    sheet = canvas.Canvas(str(path), pagesize=A4)
    if arabic:
        _register_fonts()
    table = Table(rows, colWidths=[220, 100, 100])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.6, colors.black)]))
    if arabic:
        table.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), ARABIC_FONT_NAME)]))
    _width, height = table.wrapOn(sheet, 500, 700)
    table.drawOn(sheet, 40, A4[1] - 90 - height)
    sheet.showPage()
    sheet.save()
    return path


def _drawn(path: Path, rows: list[list[str]], *, arabic: bool = False) -> Path:
    """جدول مرسوم برمجيًا: كل خلية بتترسم لوحدها، ومفيش خطوط."""
    sheet = canvas.Canvas(str(path), pagesize=A4)
    if arabic:
        _register_fonts()
        sheet.setFont(ARABIC_FONT_NAME, 10)
    y = A4[1] - 90
    for label, debit, credit in rows:
        if arabic:
            sheet.drawRightString(280, y, shaped(label))
        else:
            sheet.drawString(40, y, label)
        sheet.drawRightString(380, y, debit)
        sheet.drawRightString(480, y, credit)
        y -= 22
    sheet.showPage()
    sheet.save()
    return path


EN_DOC = [
    ["Account Name", "Debit Amount", "Credit Amount"],
    ["Rent Expense", "5,000.00", "0.00"],
    ["Cash Account", "0.00", "6,200.00"],
    ["Utilities Expense", "1,200.00", "0.00"],
]

AR_DOC = [
    ["البيان", "مدين", "دائن"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["ض.ق.م المستحقة", "0.00", "10,032.40"],
    ["رأس المال", "0.00", "90,000.00"],
]

AR_THREE = [
    ["البيان", "مدين", "دائن"],
    ["ض.ق.م المستحقة على الموردين", "0.00", "10,032.40"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["رأس المال", "0.00", "90,000.00"],
]

AR_FIVE = [
    ["البيان", "مدين", "دائن"],
    ["ض.ق.م المستحقة على الموردين والمقاولين", "0.00", "10,032.40"],
    ["النقدية بالصندوق", "125,000.00", "0.00"],
    ["رأس المال", "0.00", "90,000.00"],
]

EN_THREE = [
    ["Account Name", "Debit Amount", "Credit Amount"],
    ["Other Receivables From Related Parties", "12,000.00", "0.00"],
    ["Cash Account", "0.00", "6,200.00"],
    ["Rent", "5,000.00", "0.00"],
]


def _locked(path: Path) -> Path:
    """PDF محمي بكلمة سر."""
    from pypdf import PdfReader, PdfWriter

    plain = path.with_name("plain.pdf")
    _ruled(plain, EN_DOC)
    writer = PdfWriter()
    for page in PdfReader(str(plain)).pages:
        writer.add_page(page)
    writer.encrypt("secret")
    with path.open("wb") as handle:
        writer.write(handle)
    plain.unlink()
    return path


def _fixtures(root: Path) -> list[Fixture]:
    """كل الحالات المطلوبة، ومعاها الشكل الصح المتوقع."""
    items = [
        Fixture("en_doc (وورد)", _ruled(root / "en_doc.pdf", EN_DOC), EN_DOC),
        Fixture("ar_doc (وورد عربي)", _ruled(root / "ar_doc.pdf", AR_DOC, arabic=True), AR_DOC),
        Fixture("spaces (مرسوم إنجليزي)", _drawn(root / "spaces.pdf", EN_DOC), EN_DOC),
        Fixture("مرسوم عربي ٥ صفوف", _drawn(root / "ar_drawn.pdf", AR_DOC, arabic=True), AR_DOC),
        Fixture(
            "خلية عربي ٣ كلمات",
            _drawn(root / "ar_three.pdf", AR_THREE, arabic=True),
            AR_THREE,
        ),
        Fixture(
            "خلية عربي ٥ كلمات",
            _drawn(root / "ar_five.pdf", AR_FIVE, arabic=True),
            AR_FIVE,
        ),
        Fixture(
            "خلية إنجليزي ٣ كلمات",
            _drawn(root / "en_three.pdf", EN_THREE),
            EN_THREE,
        ),
    ]
    nested = root / "nested.pdf"
    _ruled(nested, [["Category", "Detail"], ["North", "see below"], ["South", "see below"]])
    items.append(Fixture("جدول جوه جدول", nested, [], note="شكلين في صفحة واحدة"))
    items.append(Fixture("محمي بكلمة سر", _locked(root / "locked.pdf"), [], note="OMNI-EXT-013"))
    broken = root / "not-a-pdf.pdf"
    broken.write_bytes(b"not a pdf at all")
    items.append(Fixture("مش PDF", broken, [], note="OMNI-EXT-012"))
    return items


def _compare(fixture: Fixture) -> dict[str, object]:
    """اقرا الحالة وقارنها بالمتوقع خلية خلية."""
    row: dict[str, object] = {"name": fixture.name, "file": fixture.path.name}
    try:
        blocks = read_tables(fixture.path)
    except Exception as error:
        code = str(getattr(error, "code", type(error).__name__))
        # الحالة اللي متوقع لها خطأ بتعدّي لو الكود هو اللي في ملاحظتها.
        expected_code = fixture.note.strip()
        status = f"خطأ {code}"
        row.update(
            {
                "tables": 0,
                "columns": 0,
                "rows": 0,
                "status": "تمام" if expected_code and expected_code == code else status,
                "first": "" if expected_code and expected_code == code else f"متوقع {expected_code}",
            }
        )
        return row
    row["tables"] = len(blocks)
    if not blocks:
        row.update(
            {"columns": 0, "rows": 0, "status": "مفيش جداول" if fixture.expected else "تمام"}
        )
        row["first"] = ""
        return row
    block = blocks[0]
    actual = [_logical(cell) for cell in block.header] if block.header else []
    rows = [[_logical(cell) for cell in values] for values in block.rows]
    row["columns"] = block.columns
    row["rows"] = len(block.rows)
    if not fixture.expected:
        row["status"] = "تمام" if block.columns else "؟"
        row["first"] = ""
        return row
    # المتوقع مكتوب منطقيًا في الملف ده؛ التحويل بيتطبّق على اللي جاي من الـPDF بس.
    expected_rows = [[str(cell) for cell in values] for values in fixture.expected]
    got = [actual, *rows]
    for index, wanted in enumerate(expected_rows):
        if index >= len(got):
            row["status"] = f"صف ناقص {index + 1}"
            row["first"] = ""
            return row
        if got[index] != wanted:
            row["status"] = f"خلية مختلفة (صف {index + 1})"
            row["first"] = f"متوقع {wanted} · فعلي {got[index]}"
            return row
    extra = len(got) - len(expected_rows)
    row["status"] = "تمام" if not extra else f"صفوف زيادة {extra}"
    row["first"] = ""
    return row


def main(argv: list[str] | None = None) -> int:
    """اطبع جدول الهارنس، وارجع 1 لو فيه حالة مش تمام."""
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
                f"صفوف {row['rows']} · {row['status']}"
            )
            if row["first"]:
                print(f"    {row['first']}")
    return 0 if all(str(row["status"]) in {"تمام"} for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
