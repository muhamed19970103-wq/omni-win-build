"""رسائل المستخدم عربية بالكامل: مفيش إنجليزي خام ولا أقواس مربعة.

المراجع مسك الجملة اللي محمد بيقراها على صورة فيها OCR: «تعذّر تشغيل OCR على
الصورة: the OCR engine is missing language data» — نص الاستثناء الخام ملزوق
في جملة عربية. الجملة العربية كانت موجودة في `format/reasons.py` بالكود،
والكود اللي رمى كان بيلفّها في كود تاني فضيّعها.
"""

from __future__ import annotations

import re
from typing import Any

import pytest

from omni.format.reasons import ARABIC_BY_CODE, arabic_reason

# أسماء مسموحة في جملة عربية: صيغة الملف (PDF)، واسم الميزة (OCR)، ومرجع
# خلية زي C5 — دي أسماء بيستخدمها المستخدم بنفسه، مش نص إنجليزي.
ALLOWED = re.compile(r"PDF|OCR|OneDrive|[A-Z]{1,2}\d+")
LATIN = re.compile(r"[A-Za-z]")
BRACKETS = ("[", "]")


@pytest.mark.parametrize("code", sorted(ARABIC_BY_CODE))
def test_no_code_answers_with_english_or_brackets(code: str) -> None:
    """كل جملة في القاموس عربية، ومن غير قوائم أو أقواس مربعة."""
    sentence = ARABIC_BY_CODE[code]
    assert not LATIN.search(ALLOWED.sub("", sentence)), (code, sentence)
    for bracket in BRACKETS:
        assert bracket not in sentence, (code, sentence)


@pytest.mark.parametrize("code", ["OMNI-EXT-034", "OMNI-EXT-037"])
def test_the_ocr_failure_reaches_the_user_in_arabic(code: str) -> None:
    """كود OCR بيتحوّل لجملته العربية، والنص الخام مابيوصلش للشاشة."""
    from omni.extract.ocr import OcrError  # noqa: PLC0415

    error = OcrError("the OCR engine is missing language data", code=code)
    sentence = arabic_reason(error)
    assert sentence == ARABIC_BY_CODE[code]
    assert not LATIN.search(ALLOWED.sub("", sentence)), sentence


def test_the_ocr_wrapper_keeps_the_code_and_hides_the_raw_text(tmp_path: Any) -> None:
    """المسار اللي بيرمي في الاستيراد بيسيب الكود وبيمنع النص الخام."""
    from omni.extract import ocr  # noqa: PLC0415
    from omni.imports import service  # noqa: PLC0415

    def refuse(*_args: Any, **_kwargs: Any) -> Any:
        raise ocr.OcrError("the OCR engine is missing language data", code="OMNI-EXT-034")

    image = tmp_path / "page.png"
    image.write_bytes(b"\x89PNG\r\n\x1a\n")
    original_langs = ocr.available_languages
    original_read = ocr.ocr_image
    ocr.available_languages = lambda: ("ara", "eng")  # type: ignore[assignment]
    ocr.ocr_image = refuse  # type: ignore[assignment]
    try:
        from omni.core.exceptions import OmniValueError  # noqa: PLC0415

        with pytest.raises(OmniValueError) as caught:
            service._image_lines(image, None)
    finally:
        ocr.available_languages = original_langs
        ocr.ocr_image = original_read
    error = caught.value
    assert getattr(error, "code", "") == "OMNI-EXT-034", (type(error).__name__, str(error))
    # اللي المستخدم بيشوفه هو `arabic_reason`، مش `str(error)` (ده بيحمل
    # الـcontext للسجل).
    message = arabic_reason(error)
    assert message == ARABIC_BY_CODE["OMNI-EXT-034"], message
    assert not LATIN.search(ALLOWED.sub("", message)), message
    assert "[" not in message, message
    assert "]" not in message, message
