"""قياس محرّكات OCR البديلة على نفس الصفحة ونفس الـ13 رقم (P5-06).

# ruff: noqa: T201 — القياس بيطبع أرقامه في لوج الرن، وده المخرَج المطلوب.

ليه التست ده موجود: قياس tesseract على صفحة 4 من قانون الضريبة (13 رقم) طلع
0.077–0.231 حسب الإعداد، وكل الإعدادات تحت 0.5. السؤال بقى: محرّك جاهز
(EasyOCR أو PaddleOCR) بيقراها أحسن من كده ولا لأ — قبل ما نستثمر في قارئ
مخصص.

مفيش assert على النسبة عن قصد: ده قياس مش حارس. اللي بيتأكد إن المحرّك اشتغل
وفتح الصفحة وقرا نص؛ النسبة بتتطبع وتتسجّل في اللوج عشان تتحط في الجدول.
بيتخطى تلقائيًا في السويت العادية، وبيتشغّل في `diagnose-windows` بمدخل
`extra_packages` ومتغيّر `OMNI_OCR_ENGINE_MEASURE=1`.
"""

from __future__ import annotations

# ruff: noqa: T201 - القياس بيطبع أرقامه في لوج الرن، وده المخرَج المطلوب.
import os
import re
from pathlib import Path

import pytest

pytest.importorskip("pymupdf")

#: الصفحة اللي اتقاس عليها tesseract في P5-06، وبنفس الـdpi.
PAGE_NUMBER = 4
DPI = 300
SOURCE = (
    Path(__file__).resolve().parents[1] / "docs" / "sources" / "eg-income-tax-law-151-2026-ar.pdf"
)

RUN = re.compile(r"[٠-٩0-9][٠-٩0-9٬٫.,٪%]*[٠-٩0-9]|[٠-٩0-9]")

pytestmark = [
    pytest.mark.skipif(
        os.environ.get("OMNI_OCR_ENGINE_MEASURE") != "1",
        reason="قياس محرّكات OCR بيشتغل في رن التشخيص بس (OMNI_OCR_ENGINE_MEASURE=1)",
    ),
    # المشروع بيحوّل التحذيرات لأخطاء. المكتبتين بتحذّر من حاجات مالهاش علاقة
    # بالقياس (pin_memory على مكنة بلا GPU، واسم بارامتر قديم في PaddleOCR)،
    # وسقوط القياس بسببها كان هيخلي الجدول فاضي بدل ما يقول رقم.
    pytest.mark.filterwarnings("ignore::UserWarning"),
    pytest.mark.filterwarnings("ignore::DeprecationWarning"),
]


def _runs(text: str) -> list[str]:
    """كل ظهور لرقم في النص، بأرقام لاتينية، بنفس تعريف P5-06."""
    from omni.extract.normalize import fold_digits  # noqa: PLC0415 - وقت الحاجة

    out: list[str] = []
    for token in RUN.findall(text):
        folded = fold_digits(token).strip(".,٬٫%")
        if folded:
            out.append(folded)
    return out


def _truth() -> list[str]:
    """الأرقام اللي على الصفحة في طبقة نص الـPDF نفسها."""
    import pymupdf  # noqa: PLC0415 - وقت الحاجة

    with pymupdf.open(SOURCE) as document:
        return _runs(document[PAGE_NUMBER - 1].get_text())


def _page_png() -> bytes:
    """الصفحة صورة PNG بنفس الـdpi اللي اتقاس عليه tesseract."""
    import pymupdf  # noqa: PLC0415 - وقت الحاجة

    with pymupdf.open(SOURCE) as document:
        return document[PAGE_NUMBER - 1].get_pixmap(dpi=DPI).tobytes("png")


def _score(read_text: str, truth: list[str]) -> tuple[int, float]:
    read = _runs(read_text)
    hit = sum(1 for number in truth if number in read)
    return hit, hit / max(1, len(truth))


def test_the_source_page_is_there() -> None:
    """الصفحة اللي بنقيس عليها موجودة، وطبقة نصها فيها أرقام — وإلا القياس بلا معنى."""
    assert SOURCE.exists(), f"مصدر القياس مش موجود: {SOURCE}"
    truth = _truth()
    assert len(truth) >= 10, f"الصفحة فيها {len(truth)} رقم بس — القياس مش زي P5-06"


def test_easyocr_reads_the_page() -> None:
    """EasyOCR على نفس الصفحة: النسبة بتتطبع، والشرط الوحيد إنه قرا نص."""
    easyocr = pytest.importorskip("easyocr", reason="easyocr مش منصّب في الرن ده")
    truth = _truth()
    reader = easyocr.Reader(["ar", "en"], gpu=False, verbose=False)
    result = reader.readtext(_page_png(), detail=0)
    text = " ".join(str(part) for part in result)
    hit, ratio = _score(text, truth)
    print(f"\nEasyOCR: hits {hit}/{len(truth)} = {ratio:.3f}")
    print("EasyOCR first line:", text[:160])
    assert text.strip(), "EasyOCR رجّع نص فاضي — ده عطل تنصيب مش قياس"


def test_paddleocr_reads_the_page() -> None:
    """PaddleOCR على نفس الصفحة، بنفس المقياس."""
    paddleocr = pytest.importorskip("paddleocr", reason="paddleocr مش منصّب في الرن ده")
    truth = _truth()
    try:
        # الاسم الجديد في 3.x؛ القديم اتشال.
        engine = paddleocr.PaddleOCR(lang="ar", use_textline_orientation=True)
    except TypeError:
        engine = paddleocr.PaddleOCR(lang="ar", use_angle_cls=True, show_log=False)
    # واجهة PaddleOCR اتغيّرت بين 2.x و3.x: `cls` اتشال من `ocr/predict`.
    try:
        result = engine.ocr(_page_png(), cls=True)
    except TypeError:
        result = engine.ocr(_page_png())
    # شكل النتيجة اتغيّر في 3.x: بقت dicts فيها `rec_texts`، مش [box, (text, conf)].
    pieces: list[str] = []
    for block in result or []:
        if isinstance(block, dict):
            pieces.extend(str(text) for text in block.get("rec_texts") or [])
            continue
        for line in block or []:
            if isinstance(line, dict):
                pieces.extend(str(text) for text in line.get("rec_texts") or [])
            elif len(line) > 1 and isinstance(line[1], (list, tuple)):
                pieces.append(str(line[1][0]))
    text = " ".join(pieces)
    hit, ratio = _score(text, truth)
    print(f"\nPaddleOCR: hits {hit}/{len(truth)} = {ratio:.3f}")
    print("PaddleOCR first line:", text[:160])
    assert text.strip(), "PaddleOCR رجّع نص فاضي — ده عطل تنصيب مش قياس"
