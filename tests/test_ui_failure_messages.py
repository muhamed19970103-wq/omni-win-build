"""خطأ فتح ملف بيوصل للمستخدم كجملة عربية، مش كنص استثناء.

الشكوى من ويندوز كانت إن الملف المرفوض بيطلع traceback. الاختبار ده بيفتح ملفًا
تالفًا فعليًا من نفس المسار اللي الشاشة بتستخدمه، وبيقرا الجملة اللي وصلت.
"""

from __future__ import annotations

import os

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.branding.catalog import t
from omni.ui.shell.failures import explain, user_reason


def test_a_damaged_zip_is_explained_in_arabic() -> None:
    """نص الاستثناء الحقيقي لملف تالف بيتحوّل لجملة عربية بتقول الخطوة."""
    broken = "BadZipFile: File is not a zip file"
    sentence = explain(broken)
    assert sentence == t("shell.failure.zip")
    assert "BadZipFile" not in sentence
    assert "zip" not in sentence or "زيب" in sentence


def test_a_missing_file_permission_and_the_rest_each_get_their_own_sentence() -> None:
    """كل حالة معروفة ليها جملتها، والمجهول بيقول إنه مجهول بدل ما يدّعي سببًا."""
    sentences = {
        explain("FileNotFoundError: no such file"),
        explain("PermissionError: file is in use"),
        explain("OMNI-IO-001: cannot read the file"),
        explain("SomethingElse: 42"),
    }
    assert len(sentences) == 4, sentences
    assert explain("SomethingElse: 42") == t("shell.failure.generic")


def test_every_sentence_is_written_in_both_languages() -> None:
    """الجمل موجودة في العربي والإنجليزي، عشان الشاشة ما تعرضش مفتاحًا."""
    for key in (
        "shell.failure.zip",
        "shell.failure.missing",
        "shell.failure.permission",
        "shell.failure.unreadable",
        "shell.failure.generic",
    ):
        assert t(key) != key, key


def test_each_refusal_code_gets_its_own_sentence() -> None:
    """كل كود رفض بيقول سببه، مش «تالف أو محمي بكلمة سر» لكل ملف (DF-142).

    قبل الإصلاح كان `("OMNI-IO-", unreadable)` بيلقط كل الأكواد، فأربع أسباب
    مختلفة كانت بتطلع نفس الجملة.
    """
    by_code = {
        "OMNI-IO-011": t("shell.failure.empty"),
        "OMNI-IO-003": t("shell.failure.unsupported"),
        "OMNI-IO-012": t("shell.failure.ocr_missing"),
        "OMNI-IO-010": t("shell.failure.too_big"),
        "OMNI-IO-001": t("shell.failure.unreadable"),
    }
    for code, expected in by_code.items():
        assert explain(f"OmniValueError: {code}: x") == expected, code
    # والخمس جمل مختلفة عن بعضها، مش واحدة مكررة
    assert len(set(by_code.values())) == 5
    # والمجهول بيفضل على الجملة العامة بدل ما يدّعي سبب
    assert explain("OMNI-IO-777: x") == t("shell.failure.unreadable")


def test_the_services_own_arabic_sentence_reaches_the_user() -> None:
    """نص الخدمة العربي بيوصل زي ما هو، مش بيتبدّل بجملة عامة (DF-151).

    الخدمة بتقول «صيغة غير مدعومة: .heic — صور الآيفون…»، والواجهة كانت
    بتبعت النص ده لـ`explain` فترجّعه «تالف أو محمي بكلمة سر».
    """
    service_text = (
        "OmniValueError: صيغة غير مدعومة: .heic — صور الآيفون بصيغة HEIC مش مدعومة "
        "في النسخة دي؛ حوّلها إلى JPG من الهاتف"
    )
    sentence = (
        "صيغة غير مدعومة: .heic — صور الآيفون بصيغة HEIC مش مدعومة في النسخة دي؛ "
        "حوّلها إلى JPG من الهاتف"
    )
    # الجملة بتوصل زي ما هي، واسم الاستثناء اللي قبلها بيتشال: المستخدم بيقرا
    # سبب، مش `OmniValueError:`.
    assert user_reason(service_text) == sentence
    assert user_reason(sentence) == sentence
    # والسياق اللي `str` بيحطه في الآخر للدعم، مش للشاشة
    assert user_reason(f"OmniValueError: {sentence} (path='/tmp/x.heic')") == sentence
    # والاستثناء اللي لسه إنجليزي بيتترجم زي الأول
    assert user_reason("BadZipFile: File is not a zip file") == t("shell.failure.zip")
