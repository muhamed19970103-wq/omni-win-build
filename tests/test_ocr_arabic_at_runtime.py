"""بيانات OCR العربية لازم تبان في البحث وقت التشغيل، مش وقت البناء بس.

البناء بيتأكد إن `tessdata/ara.traineddata` متحزمة (`vendor-ocr` بيسقط لو
ناقصة) — لكن ده مش دليل إن البرنامج وهو شغال بيلاقيها. على ويندوز المسار
مختلف: `prepare_bundled_ocr` بيظبط `PATH` و`OMNI_TESSDATA` على المجلد اللي
جوه الحزمة، وأي غلط في المسار بيرجّع `missing=['ara']` والكشف العربي بيتحوّل
لصورة من غير قراية.

الاختبار ده بيسقط في الحالة دي (محرّك موجود + عربي ناقص)، وبيعمل skip بس لو
المكنة مفيهاش محرّك قراءة أصلًا — لأن الحالة اللي بنحميها هي التانية.
"""

from __future__ import annotations

import pytest

from omni.extract import ocr


def test_the_runtime_lookup_finds_the_arabic_ocr_data() -> None:
    """`available_languages()` لازم تلاقي `ara` — وإلا الفشل هو `missing=['ara']`."""
    ocr.available_languages.cache_clear()
    languages = ocr.available_languages()
    if not languages:
        pytest.skip("مفيش محرّك قراءة على المكنة دي، فمفيش قايمة لغات تتقاس")
    assert "ara" in languages, (
        "محرّك القراءة شغال لكن بيانات العربية مش موجودة في بحثه وقت التشغيل: "
        f"missing=['ara'] · الموجود={list(languages)} · tessdata={ocr.tessdata_dir()}"
    )
