"""قياس دقة PDF → جداول: كل خلية بتتقارن بالحقيقة اللي الملف اتولد بيها.

السكربت بيولّد ملفات PDF حقيقية بجداول معروفة (بخط عربي وإنجليزي)، بيقراها
بالخدمة نفسها اللي الشاشة وسطر الأوامر بينادوها، وبيعدّ الخلايا اللي طلعت زي
ما هي. مفيش رقم مكتوب بإيد: كل حاجة بتتحسب هنا.

    python scripts/measure_pdf_to_excel.py [--out report.json]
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

from corpus_pdf import (  # noqa: E402
    ARABIC_FONT_NAME,
    STATEMENT_ROWS,
    _draw,
    _register_fonts,
    _table,
    build_nested_table,
    build_statement_english,
    build_unruled_table,
    shaped,
)
from omni.export.pdf_workbook import read_tables  # noqa: E402


@dataclass
class Case:
    """ملف واحد وحقيقته: الجداول اللي المفروض تطلع منه."""

    name: str
    path: Path
    expected: list[list[list[str]]] = field(default_factory=list)


def _clean(cell: str) -> str:
    """الخلية بلا مسافات زيادة."""
    return " ".join(str(cell).split())


def _same(left: str, right: str) -> bool:
    """نفس النص، أو نفس الرقم لو الاتنين أرقام."""
    if _clean(left) == _clean(right):
        return True
    try:
        return (
            abs(float(_clean(left).replace(",", "")) - float(_clean(right).replace(",", ""))) < 1e-9
        )
    except ValueError:
        return False


def _compare(case: Case) -> dict[str, object]:
    """قارن كل جدول متوقّع بالجدول اللي اتقرا، خلية خلية."""
    blocks = read_tables(case.path)
    matched = 0
    total = 0
    missing_tables = 0
    for index, expected in enumerate(case.expected):
        if index >= len(blocks):
            missing_tables += 1
            total += sum(len(row) for row in expected)
            continue
        block = blocks[index]
        got = [block.header, *block.rows]
        for row_index, expected_row in enumerate(expected):
            got_row = got[row_index] if row_index < len(got) else []
            for column_index, cell in enumerate(expected_row):
                total += 1
                value = got_row[column_index] if column_index < len(got_row) else ""
                matched += int(_same(cell, value))
    return {
        "file": case.name,
        "tables_expected": len(case.expected),
        "tables_found": len(blocks),
        "missing_tables": missing_tables,
        "cells_total": total,
        "cells_matched": matched,
        "cell_accuracy": round(matched / total, 4) if total else None,
    }


def _statement_case(path: Path) -> Case:
    """كشف حساب صفحتين، والعنوان بيتكرر: لازم يطلع جدول واحد مكمّل."""
    build_statement_english(path, pages=2)
    header = ["Date", "Description", "Debit", "Credit", "Balance"]
    expected = [header] + [[str(item) for item in row] for row in STATEMENT_ROWS]
    return Case("كشف حساب (صفحتين، عنوان متكرر)", path, [expected])


def _unruled_case(path: Path) -> Case:
    """جدول بلا أي خطوط: المحاذاة هي الإشارة الوحيدة."""
    build_unruled_table(path)
    header = ["Region", "Units", "Revenue"]
    rows = [["Cairo", "120", "14400.00"], ["Giza", "80", "9600.00"], ["Alex", "45", "5400.00"]]
    return Case("جدول بلا خطوط", path, [[header, *rows]])


def _nested_case(path: Path) -> Case:
    """جدول جوه جدول."""
    build_nested_table(path)
    outer = [["Category", "Detail"], ["North", "see below"], ["South", "see below"]]
    inner = [["Month", "Value"], ["Jan", "120.00"], ["Feb", "130.00"]]
    return Case("جدول جوه جدول", path, [outer, inner])


def _arabic_case(path: Path) -> Case:
    """جدول عربي بخط عربي حقيقي، بأرقام فيها فاصلة آلاف وسالب."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    _register_fonts()
    header = [shaped("البيان"), shaped("مدين"), shaped("دائن"), shaped("الرصيد")]
    rows = [
        [shaped("إيجار"), "12,500.00", "0.00", "12,500.00"],
        [shaped("مرتجع"), "0.00", "1,200.50", "(1,200.50)"],
        [shaped("أجور"), "8,300.00", "0.00", "8,300.00"],
    ]
    sheet = canvas.Canvas(str(path), pagesize=A4)
    _draw(sheet, _table([header, *rows], widths=[160, 90, 90, 100]), 50, A4[1] - 100)
    sheet.showPage()
    sheet.save()
    plain = [
        ["البيان", "مدين", "دائن", "الرصيد"],
        ["إيجار", "12,500.00", "0.00", "12,500.00"],
        ["مرتجع", "0.00", "1,200.50", "(1,200.50)"],
        ["أجور", "8,300.00", "0.00", "8,300.00"],
    ]
    return Case("جدول عربي (خط عربي)", path, [plain])


def _drawn_multiword_case(path: Path) -> Case:
    """جدول مرسوم برمجيًا (بلا خطوط) وكل خلية فيها أكتر من كلمة.

    الفئة اللي الفريق كشفها: كشوف بوابات البنوك والملفات الحكومية بتترسم كلمة
    كلمة، فالمسافات جوه الخلية بقت حد أعمدة و٣ أعمدة طلعت ٦.
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    rows = [
        ["Account Name", "Debit", "Credit"],
        ["Rent Expense", "5,000.00", "0.00"],
        ["Cash Account", "0.00", "6,200.00"],
        ["Other Receivables From Related Parties", "12,000.00", "0.00"],
        ["Utilities Expense", "1,200.00", "0.00"],
        ["Salaries Payable", "", "3,400.00"],
    ]
    sheet = canvas.Canvas(str(path), pagesize=A4)
    y = A4[1] - 90
    for label, debit, credit in rows:
        sheet.drawString(40, y, label)
        sheet.drawRightString(330, y, debit)
        sheet.drawRightString(430, y, credit)
        y -= 20
    sheet.showPage()
    sheet.save()
    return Case("جدول مرسوم، خلايا متعددة الكلمات", path, [[list(row) for row in rows]])


def _drawn_arabic_case(path: Path) -> Case:
    """نفس الحالة بالعربي، وبخط عربي حقيقي: «النقدية بالصندوق» خلية واحدة."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    _register_fonts()
    rows = [
        ["البيان", "مدين", "دائن"],
        ["النقدية بالصندوق", "125,000.00", "0.00"],
        ["ض.ق.م المستحقة", "0.00", "10,032.40"],
        ["رأس المال", "0.00", "90,000.00"],
        ["إيجار المقر", "12,500.00", "0.00"],
    ]
    sheet = canvas.Canvas(str(path), pagesize=A4)
    sheet.setFont(ARABIC_FONT_NAME, 10)
    y = A4[1] - 90
    for label, debit, credit in rows:
        sheet.drawRightString(280, y, shaped(label))
        sheet.drawRightString(380, y, debit)
        sheet.drawRightString(480, y, credit)
        y -= 20
    sheet.showPage()
    sheet.save()
    return Case("جدول عربي مرسوم، خلايا متعددة الكلمات", path, [[list(row) for row in rows]])


def _sources_scan(folder: Path) -> list[dict[str, object]]:
    """ملفات حقيقية في الشجرة: مفيش حقيقة مكتوبة، فبنقول عدد الجداول بس."""
    rows: list[dict[str, object]] = []
    for path in sorted(folder.glob("*.pdf")):
        try:
            blocks = read_tables(path)
        except Exception as error:  # ملف مش مقروء بيظهر بسبب، مش بصفر
            rows.append({"file": path.name, "error": type(error).__name__})
            continue
        rows.append(
            {
                "file": path.name,
                "tables": len(blocks),
                "rows": sum(len(block.rows) for block in blocks),
                "pages": sorted({page for block in blocks for page in block.pages}),
            }
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    """ولّد الملفات، اقيسها، واطبع الأرقام."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="", help="اكتب التقرير JSON هنا")
    parser.add_argument("--sources", default=str(ROOT / "docs" / "sources"))
    arguments = parser.parse_args(argv)

    with tempfile.TemporaryDirectory(prefix="pdf-measure-") as scratch:
        root = Path(scratch)
        cases = [
            _statement_case(root / "statement.pdf"),
            _unruled_case(root / "unruled.pdf"),
            _nested_case(root / "nested.pdf"),
            _arabic_case(root / "arabic.pdf"),
            _drawn_multiword_case(root / "drawn-multiword.pdf"),
            _drawn_arabic_case(root / "drawn-arabic.pdf"),
        ]
        results = [_compare(case) for case in cases]

    cells = sum(int(row["cells_total"]) for row in results)
    matched = sum(int(row["cells_matched"]) for row in results)
    report = {
        "cases": results,
        "cells_total": cells,
        "cells_matched": matched,
        "cell_accuracy": round(matched / cells, 4) if cells else None,
        "sources": _sources_scan(Path(arguments.sources)),
    }
    for row in results:
        print(
            f"{row['file']}: جداول {row['tables_found']}/{row['tables_expected']} · "
            f"خلايا {row['cells_matched']}/{row['cells_total']} · دقة {row['cell_accuracy']}"
        )
    print(f"الإجمالي: {matched}/{cells} خلية · دقة {report['cell_accuracy']}")
    for row in report["sources"]:
        print("sources:", row)
    if arguments.out:
        Path(arguments.out).write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
