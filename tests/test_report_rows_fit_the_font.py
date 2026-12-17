"""ارتفاع سطر خلية الجدول لازم يشيل الخط اللي بيتكتب بيه (DF-273).

الجدول بيحدد ارتفاع السطر «بالظبط» (`w:lineRule="exact"`)، والرقم اللي بيحدده
أصغر من ارتفاع سطر خط التقرير نفسه: Noto Naskh Arabic عنده `ascent 1069` و
`descent 634` على `unitsPerEm 1000`، يعني ارتفاع سطره **1.703 × الحجم**.
على حجم 7.5 نقطة ده **12.77 نقطة**، والـdocx بيحط `w:line="213"` = **10.65
نقطة** — فالحروف اللي نازلة تحت السطر (زي «ج» في «الإجمالي») بتتقصّ.

شوف الصورة من رن ويندوز `50126516297`: «الإجمالي» مقطوعة من تحت.
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from decimal import Decimal
from pathlib import Path

from omni.reporting import fonts, statements, word
from omni.reporting.provenance import ProvenanceRef

#: ارتفاع سطر خط التقرير = (ascent − descent + lineGap) ÷ unitsPerEm، مقروء من
#: الملف المتحطوط نفسه — مش رقم مكتوب بإيد.
_METRICS = fonts.bundled_report_font()
assert _METRICS is not None, "مفيش خط تقرير متحطوط"
LINE_HEIGHT_RATIO = (_METRICS[0] - _METRICS[1] + _METRICS[2]) / _METRICS[3]


def _reported_line_heights(document_xml: str) -> list[tuple[float, float]]:
    """(ارتفاع السطر بالنقط، حجم الخط بالنقط) لكل فقرة جوّه جدول."""
    found = []
    for paragraph in document_xml.split("<w:p>")[1:]:
        spacing = _first(paragraph, r'<w:spacing[^/]*w:line="(\d+)"')
        size = _first(paragraph, r'<w:sz w:val="(\d+)"')
        if spacing and size:
            found.append((int(spacing) / 20.0, int(size) / 2.0))
    return found


def _first(text: str, pattern: str) -> str | None:
    found = re.search(pattern, text)
    return found.group(1) if found else None


def test_every_table_line_fits_the_font_it_is_written_in(tmp_path: Path) -> None:
    source = tmp_path / "tb.xlsx"
    source.write_bytes(b"trial balance source")
    ref = ProvenanceRef(
        source_id="tb",
        path="tb.xlsx",
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        title="ميزان",
    )
    report = statements.trial_balance(
        accounts=[
            statements.AccountLine(
                "1000", "الصندوق", "Cash", Decimal("15000.00"), Decimal("0.00"), Decimal("15000.00")
            )
        ],
        debit_total=Decimal("15000.00"),
        credit_total=Decimal("0.00"),
        balance_total=Decimal("15000.00"),
        ref=ref,
        root=tmp_path,
        unbalanced_ar="فرق مفتوح",
    )
    written = word.to_docx(report, tmp_path / "r.docx")
    with zipfile.ZipFile(written) as archive:
        document = archive.read("word/document.xml").decode("utf-8")
    measured = _reported_line_heights(document)
    assert measured, "مفيش فقرات بجدول فيها حجم خط وارتفاع سطر"
    font_files = sorted(fonts.REPORT_FONT_DIR.glob("*.ttf"))
    assert font_files, "مفيش خط تقرير متحطوط"
    needed = [(line, size, size * LINE_HEIGHT_RATIO) for line, size in measured]
    short = [(line, size, need) for line, size, need in needed if line + 0.01 < need]
    assert not short, f"سطور أقصر من الخط: {short[:3]} (خط التقرير {font_files[0].name})"
