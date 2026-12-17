"""خانة المعادلة في الإكسل بتتنسّق زي الورق، مش `General` (DF-137).

`to_xlsx` بيكتب الرقم كصيغة حيّة (`=A2 + A3`)، والخانة كانت بتطلع `General`،
فالإكسل يعرض الناتج `1500.5` بدل `1,500.50` — رقمين لنفس القيمة في نسختين من
نفس التقرير.
"""

from __future__ import annotations

import hashlib
from decimal import Decimal
from pathlib import Path

import openpyxl

from omni.reporting import engine, xlsx
from omni.reporting.provenance import ProvenanceRef


def _report(tmp_path: Path) -> object:
    source = tmp_path / "source.txt"
    source.write_text("1 gallon (US liquid) = 3.785 412 E-03 m3", encoding="utf-8")
    ref = ProvenanceRef(
        source_id="nist-sp811",
        path=str(source),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    )
    first = engine.number("أ", "a", lambda: Decimal("1500"), unit="جنيه", ref=ref)
    second = engine.number("ب", "b", lambda: Decimal("250.50"), unit="جنيه", ref=ref)
    total = engine.formula(
        "الإجمالي", "total", "{أ} + {ب}", dependencies=("أ", "ب"), unit="جنيه", ref=ref
    )
    rows = [[first, "بند"], [second, "بند"], [total, ""]]
    table = engine.table("جدول", "table", ["المبلغ", "الوصف"], ["amount", "item"], rows)
    return engine.build(
        "تقرير: 2026/12",
        "report: 2026/12",
        profession="accountant",
        sections=[engine.section("قسم", "section", [table])],
        sources={"nist-sp811": {"path": str(source), "sha256": ref.sha256}},
        root=str(tmp_path),
    )


def _formula_cells(workbook_path: Path) -> list[tuple[str, str]]:
    workbook = openpyxl.load_workbook(workbook_path)
    found: list[tuple[str, str]] = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    found.append((cell.coordinate, cell.number_format))
    return found


def test_a_title_with_a_colon_still_writes_a_workbook(tmp_path: Path) -> None:
    """عنوان فيه «:» و«/» مايوقفش التصدير (اسم الورقة بقى «الملخص»)."""
    written = xlsx.to_xlsx(_report(tmp_path), tmp_path / "report.xlsx")
    assert written.is_file()


def test_a_formula_cell_carries_the_money_format_of_the_page(tmp_path: Path) -> None:
    written = xlsx.to_xlsx(_report(tmp_path), tmp_path / "report.xlsx")
    formulas = _formula_cells(written)
    assert formulas, "مفيش خانة معادلة في الملف"
    for coordinate, number_format in formulas:
        assert number_format != "General", f"{coordinate} بلا فورمات"
        assert "#,##0.00" in number_format, (coordinate, number_format)
        assert "جنيه" in number_format, (coordinate, number_format)
