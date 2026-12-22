"""كود القارئ لازم يوصل للشاشة بجملته — مش يتلبّس بكود الغلاف.

الملف المفقود كان بيطلع «الخطوة «الملف» ما تمّتش. جرّبها تاني» بدل «الملف مش
موجود»: `OMNI-EXT-011` مكانش في `ARABIC_BY_CODE`، والغلاف (`OMNI-IO-010`) كان
بيلبس كوده على كل خطأ، فالسبب الحقيقي كان بيتوه في `detail`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.format.reasons import ARABIC_BY_CODE, GENERIC_AR
from omni.imports.service import explain_failure

READER_CODES = ("OMNI-EXT-011", "OMNI-EXT-034", "OMNI-EXT-037", "OMNI-EXT-038")


@pytest.mark.parametrize("code", READER_CODES)
def test_a_reader_code_arrives_with_its_own_sentence(code: str) -> None:
    """الكود بيفضل زي ما هو، والجملة هي جملته العربية."""
    from omni.extract.pdf import PdfError  # noqa: PLC0415

    error = PdfError("reader said no", code=code)
    wrapped = explain_failure("pdf", error)
    assert wrapped.code == code
    assert wrapped.message == ARABIC_BY_CODE[code]
    assert wrapped.message != GENERIC_AR


def test_a_missing_file_says_it_is_missing(tmp_path: Path) -> None:
    """المسار الحقيقي: ملف مش موجود → 011 وجملته، مش جملة عامة."""
    from omni.extract.pdf import PdfError, open_document  # noqa: PLC0415

    with pytest.raises(PdfError) as caught:
        open_document(tmp_path / "ghost.pdf")
    wrapped = explain_failure("pdf", caught.value)
    assert wrapped.code == "OMNI-EXT-011"
    assert "مش موجود" in wrapped.message


def test_an_unknown_failure_keeps_the_wrapper_code() -> None:
    """خطأ مالهوش كود: الغلاف بيفضل `OMNI-IO-010` وجملته العامة."""
    wrapped = explain_failure("pdf", ValueError("boom"))
    assert wrapped.code == "OMNI-IO-010"
    assert wrapped.message
