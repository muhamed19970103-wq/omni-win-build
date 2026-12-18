"""DF-100 المرحلة (٢): طبقة `omni.pdf` بتدّي نفس اللي PyMuPDF كانت بتديه.

الطبقة دي هي الحد الوحيد اللي بيعرف مكتبة PDF، وكل عملية فيها متقاسة على ملف
حقيقي بيتولد في الاختبار: عدد الصفحات، المقاس، الدوران، الميتاداتا، الصور،
الكلمات بصناديقها، ورسم الصفحة لصورة رمادية.

أهم قياس هو الكلمات: مسار الاستخراج كله (الجداول والأرقام والتخطيط) مبني على
كلمة + صندوقها، فلو الصناديق اتزحزحت كل حاجة بعدها تتزحزح.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.pdf import (
    drawings,
    image_boxes,
    image_count,
    is_form_pdf,
    metadata,
    page_count,
    page_rotation,
    page_size,
    read_form_fields,
    render_gray,
    text_dict,
    words,
)

A4_POINTS = (595.2756, 841.8898)


def _pdf(path: Path, *, pages: int = 2, with_image: bool = False) -> Path:
    from PIL import Image  # noqa: PLC0415 - عند الحاجة بس
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    sheet = canvas.Canvas(str(path), pagesize=A4)
    for index in range(pages):
        sheet.drawString(72, 720, f"صفحة {index + 1} invoice total 1250.00")
        if with_image and index == 0:
            picture = Image.new("RGB", (40, 40), (200, 30, 30))
            sheet.drawImage(_pil_to_path(picture, path), 72, 600, width=60, height=60)
        sheet.showPage()
    sheet.save()
    return path


def _pil_to_path(image: object, near: Path) -> str:
    target = near.with_suffix(".png")
    image.save(target)  # type: ignore[attr-defined]
    return str(target)


def test_the_page_geometry_matches_the_page_that_was_drawn(tmp_path: Path) -> None:
    document = _pdf(tmp_path / "two.pdf")
    assert page_count(document) == 2
    width, height = page_size(document, 0)
    assert width == pytest.approx(A4_POINTS[0], abs=0.5)
    assert height == pytest.approx(A4_POINTS[1], abs=0.5)
    assert page_rotation(document, 0) == 0


def test_the_words_come_back_with_their_boxes(tmp_path: Path) -> None:
    document = _pdf(tmp_path / "words.pdf", pages=1)
    found = words(document, 0)
    texts = [word.text for word in found]
    assert "invoice" in texts
    assert "1250.00" in texts
    box = next(word for word in found if word.text == "invoice")
    # الصندوق في الربع الأعلى من الصفحة، ومقاسه معقول لكلمة واحدة.
    assert 0 < box.x0 < box.x1 < A4_POINTS[0]
    assert 0 < box.y0 < box.y1 < A4_POINTS[1] / 2
    assert 5 < box.x1 - box.x0 < 200


def test_the_render_is_a_gray_png_at_the_requested_dpi(tmp_path: Path) -> None:
    from PIL import Image  # noqa: PLC0415

    document = _pdf(tmp_path / "render.pdf", pages=1)
    payload = render_gray(document, 0, dpi=144)
    assert payload.startswith(b"\x89PNG")
    image = Image.open(__import__("io").BytesIO(payload))
    # 144 dpi = ضعف 72 نقطة/بوصة.
    assert image.width == pytest.approx(A4_POINTS[0] * 2, abs=3)
    assert image.mode == "L", f"الصورة مش رمادية: {image.mode}"


def test_metadata_and_images_are_read(tmp_path: Path) -> None:
    document = _pdf(tmp_path / "meta.pdf", pages=1, with_image=True)
    assert image_count(document, 0) == 1
    assert isinstance(metadata(document), dict)


def test_the_drawn_rules_and_the_image_are_found(tmp_path: Path) -> None:
    """جداول الفواتير بترسم بخطوط: لازم الخطوط ومواضع الصور تطلع من الطبقة."""
    from PIL import Image  # noqa: PLC0415
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    target = tmp_path / "rules.pdf"
    sheet = canvas.Canvas(str(target), pagesize=A4)
    sheet.line(72, 700, 500, 700)
    sheet.line(72, 650, 500, 650)
    sheet.line(72, 650, 72, 700)
    picture = Image.new("RGB", (20, 20), (10, 200, 10))
    picture.save(tmp_path / "tiny.png")
    sheet.drawImage(str(tmp_path / "tiny.png"), 300, 500, width=40, height=40)
    sheet.showPage()
    sheet.save()

    rules = drawings(target, 0)
    assert len(rules) == 3, f"عدد الخطوط المرسومة {len(rules)}"
    # كل خط بيرجّع صندوقه ونقطته، وارتفاعه صفر (خط أفقي).
    horizontal = [rule for rule in rules if rule.rect[3] - rule.rect[1] < 1]
    assert len(horizontal) == 2
    assert horizontal[0].items[0][0] == "l"

    boxes = image_boxes(target, 0)
    assert len(boxes) == 1
    x0, y0, x1, y1 = boxes[0]
    assert 295 <= x0 <= 305
    assert 335 <= x1 <= 345
    assert 295 <= y0 <= 310
    assert 335 <= y1 <= 350


def test_a_plain_pdf_is_not_a_form(tmp_path: Path) -> None:
    document = _pdf(tmp_path / "plain.pdf", pages=1)
    assert is_form_pdf(document) is False
    assert read_form_fields(document) == []


def test_a_file_that_is_not_a_pdf_says_so(tmp_path: Path) -> None:
    broken = tmp_path / "not.pdf"
    broken.write_text("مش PDF", encoding="utf-8")
    with pytest.raises(ValueError, match="مش PDF"):
        page_count(broken)


#: الملفات اللي اتحوّلت للطبقة. كل ملف بيتحول بيتضاف هنا، والحارس بيتأكد إن
#: PyMuPDF مارجعش له تاني بالغلط.
CONVERTED = (
    "src/omni/extract/forms.py",
    "src/omni/extract/signatures.py",
)


def test_the_converted_modules_do_not_touch_pymupdf() -> None:
    root = Path(__file__).resolve().parents[1]
    for relative in CONVERTED:
        source = (root / relative).read_text(encoding="utf-8")
        assert "pymupdf" not in source, f"{relative} رجع لـPyMuPDF"
        assert "import fitz" not in source, f"{relative} رجع لـfitz"


def test_the_text_dict_carries_blocks_lines_and_spans(tmp_path: Path) -> None:
    """`get_text("dict")` بقت من الطبقة: بلوكات فيها سطور وقطع بخطها وحجمها."""
    from reportlab.lib.pagesizes import A4  # noqa: PLC0415
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    target = tmp_path / "dict.pdf"
    sheet = canvas.Canvas(str(target), pagesize=A4)
    sheet.setFont("Helvetica", 12)
    sheet.drawString(72, 700, "Invoice total 1250.00")
    sheet.showPage()
    sheet.save()

    blocks = text_dict(target, 0)
    assert blocks, "مفيش بلوكات نص"
    text_blocks = [block for block in blocks if block.kind == "text"]
    assert text_blocks
    spans = [span for line in text_blocks[0].lines for span in line.spans]
    assert any("Invoice" in span.text for span in spans)
    assert spans[0].size == pytest.approx(12.0, abs=0.5)
    assert "Helvetica" in spans[0].font
    # الصندوق في الربع الأعلى من الصفحة، من فوق لتحت.
    assert 0 < text_blocks[0].bbox[1] < A4_POINTS[1] / 2
