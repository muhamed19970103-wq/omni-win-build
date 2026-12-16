"""P1-31: الإحداثيات موجودة على كل مسار — نص رقمي، جدول، وحقل نموذج.

البند عنوانه «PDF: نص بإحداثيات». السجل كان بيقول إن الناقص هو «إحداثيات النص
على كل المسارات». التست ده بيبني PDF صناعي بإحداثيات معروفة وبيقيسها من النتيجة
نفسها، بدل ما يدوّر على `bbox` في الكود ويقول خلاص:

1. الكلمة اللي اتكتبت عند نقطة معروفة بترجع بإحداثيات في نفس المكان.
2. الجدول المرسوم بخطوط بيتكشف، والإحداثيات بتاعته جوّه الصفحة.
3. جدول مكمّل على صفحة تانية بيتوصل بجدول الصفحة الأولى (multi-page stitching).
4. حقل نموذج (AcroForm) بيرجع بصفحته وإحداثياته وقيمته.

الملف كله صناعي: نص وأرقام من عندي، مفيش أي بيانات عميل.
"""

from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from omni.extract.engine import ExtractOptions, extract_document

PAGE_WIDTH = 595.0
PAGE_HEIGHT = 842.0

#: الكلمة اللي بنكتبها في نقطة معروفة، والنقطة نفسها.
MARKER_TEXT = "Total: 410.40"
MARKER_POINT = (72.0, 100.0)

#: أول عمود في الجدول: (س، ص) للجدول المرسوم.
TABLE_LEFT = 72.0
TABLE_TOP = 150.0
COLUMN_WIDTH = 100.0
ROW_HEIGHT = 20.0

HEADER = ("Item", "Qty", "Price", "Total")
PAGE_ONE_ROWS = (("A", "1", "10.00", "10.00"), ("B", "2", "20.00", "40.00"))
PAGE_TWO_ROWS = (("C", "3", "30.00", "90.00"), ("D", "4", "40.00", "160.00"))


def _draw_table(page: pymupdf.Page, rows: tuple[tuple[str, ...], ...]) -> None:
    columns = len(HEADER)
    height = ROW_HEIGHT * (len(rows) + 1)
    for index in range(len(rows) + 2):
        y = TABLE_TOP + index * ROW_HEIGHT
        page.draw_line((TABLE_LEFT, y), (TABLE_LEFT + columns * COLUMN_WIDTH, y))
    for index in range(columns + 1):
        x = TABLE_LEFT + index * COLUMN_WIDTH
        page.draw_line((x, TABLE_TOP), (x, TABLE_TOP + height))
    for row_index, row in enumerate((HEADER, *rows)):
        for column_index, cell in enumerate(row):
            x = TABLE_LEFT + column_index * COLUMN_WIDTH + 4
            y = TABLE_TOP + row_index * ROW_HEIGHT + 14
            page.insert_text((x, y), cell, fontsize=9)


def _synthetic_pdf(path: Path) -> Path:
    document = pymupdf.open()
    try:
        first = document.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
        first.insert_text(MARKER_POINT, MARKER_TEXT, fontsize=11)
        widget = pymupdf.Widget()
        widget.field_name = "invoice_no"
        widget.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT
        widget.field_value = "INV-1001"
        widget.rect = pymupdf.Rect(72, 40, 250, 58)
        first.add_widget(widget)
        _draw_table(first, PAGE_ONE_ROWS)

        second = document.new_page(width=PAGE_WIDTH, height=PAGE_HEIGHT)
        _draw_table(second, PAGE_TWO_ROWS)

        document.save(path)
    finally:
        document.close()
    return path


@pytest.fixture(scope="module")
def extracted(tmp_path_factory: pytest.TempPathFactory):
    path = _synthetic_pdf(tmp_path_factory.mktemp("p1-31") / "coords.pdf")
    # بلا OCR وبلا عزل: الملف رقمي بالكامل، فمفيش داعي لعمليات خارجية.
    return extract_document(path, ExtractOptions(ocr=False, isolate=False))


def test_the_word_carries_the_coordinates_it_was_written_at(extracted) -> None:
    layout = extracted.pages[0]
    assert layout.width == pytest.approx(PAGE_WIDTH, abs=0.5)
    assert layout.height == pytest.approx(PAGE_HEIGHT, abs=0.5)

    words = [word for block in layout.blocks for line in block.lines for word in line.words]
    assert words, "الصفحة الرقمية رجعت بلا كلمات"
    # المسار الرقمي بيحتفظ بتجميع الملف للأسطر (عشان العربي المشكّل مايتقطّعش)،
    # فالكلمة هنا سطر كامل: «Total: 410.40».
    match = next((word for word in words if "410.40" in word.text), None)
    assert match is not None, [word.text for word in words][:20]
    assert match.page == 0
    assert match.bbox.x0 == pytest.approx(MARKER_POINT[0], abs=2.0)
    # نقطة الكتابة هي خط الأساس، فلازم تقع جوه الصندوق.
    assert match.bbox.y0 <= MARKER_POINT[1] <= match.bbox.y1
    for word in words:
        assert 0.0 <= word.bbox.x0 <= word.bbox.x1 <= PAGE_WIDTH + 0.5
        assert 0.0 <= word.bbox.y0 <= word.bbox.y1 <= PAGE_HEIGHT + 0.5


def test_the_drawn_table_is_found_with_its_box_inside_the_page(extracted) -> None:
    page_tables = extracted.pages[0].tables
    assert page_tables, "الجدول المرسوم بخطوط ما اتكشفش"
    box = page_tables[0].bbox
    assert box.x0 >= 0.0
    assert box.y0 >= 0.0
    assert box.x1 <= PAGE_WIDTH + 0.5
    assert box.y1 <= PAGE_HEIGHT + 0.5


def test_the_two_pages_are_stitched_into_one_table(extracted) -> None:
    stitched = [table for table in extracted.report.tables if len(table.pages) > 1]
    assert stitched, [(table.pages, len(table.cells)) for table in extracted.report.tables]
    merged = stitched[0]
    assert merged.pages == (0, 1)
    # الهيدر مرة واحدة + صفين من كل صفحة.
    assert len(merged.cells) >= len(PAGE_ONE_ROWS) + len(PAGE_TWO_ROWS)


def test_the_form_field_carries_its_page_and_its_box(extracted) -> None:
    fields = [field for field in extracted.report.form_fields if field.name == "invoice_no"]
    assert len(fields) == 1
    field = fields[0]
    assert field.value == "INV-1001"
    assert field.page == 0
    assert field.bbox is not None
    assert field.bbox.x0 == pytest.approx(72.0, abs=2.0)
    assert field.bbox.y0 == pytest.approx(40.0, abs=2.0)
