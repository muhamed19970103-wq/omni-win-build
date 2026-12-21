"""الرسالة اللي بتوصل للمستخدم عربي بس — مفيش جملة إنجليزي جوّاها (DF-15).

الرسالة كانت عربي صحيحة وبعدها «التفصيل: File is not a zip file
(kind='xlsx', reason='BadZipFile')». التست ده بيمسك النمط ده من تلات ناحية:
الكatalog نفسه، والقوالب اللي فيها `{reason}` لما يتعبّى فيها خطأ حقيقي،
والرسالة اللي المحرك الضريبي بيرجّعها لما يرفض.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from omni.fiscal.taxcase import compute_case
from omni.format.reasons import GENERIC_AR, GENERIC_DOING, arabic_reason, has_english_sentence
from omni.imports.service import explain_failure

REPO = Path(__file__).resolve().parents[1]
CATALOGUE = REPO / "src" / "omni" / "branding" / "strings" / "ar.json"
UI = REPO / "src" / "omni" / "ui"

#: أخطاء حقيقية بتحصل في القراءة، بنمرّرها على القالب ونشوف الناتج.
REAL_ERRORS: tuple[Exception, ...] = (
    FileNotFoundError(2, "No such file or directory", "df14-missing.pdf"),
    PermissionError(13, "Permission denied", "locked.xlsx"),
    IsADirectoryError(21, "Is a directory", "folder"),
    UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte"),
    ValueError("the period is outside the window the article covers"),
    OSError("[WinError 32] The process cannot access the file because it is in use"),
    TimeoutError("the reader did not answer within 60 seconds"),
)


def test_the_detector_catches_what_df_15_recorded() -> None:
    """الحارس لازم يمسك الرسالتين اللي الإدخال سجّلهم حرفيًا."""
    recorded = (
        "الملف مش مقروء — التفصيل: File is not a zip file (kind='xlsx', reason='BadZipFile')",
        "الملف مش موجود — التفصيل: [OMNI-EXT-011] the file does not exist "
        "(path='/tmp/probe/df14-missing.pdf') (kind='pdf', reason='PdfError')",
    )
    for message in recorded:
        assert has_english_sentence(message), message


def test_the_detector_leaves_a_clean_arabic_message_alone() -> None:
    assert not has_english_sentence("الملف تالف أو مش مصنّف إكسل حقيقي، جرّب تفتحه في Excel.")
    assert not has_english_sentence("اتكتب: report.docx")


#: نصوص قيمتها **اسم** إنجليزي كمثال على خانة، مش جملة إنجليزي: الخانة اسمها
#: «الاسم بالإنجليزي» والمثال اسم شخص. الاسم مش رسالة.
NAME_SAMPLES = {"shell.reviewers.new_name_en_hint"}

#: صيغة فلتر ملفات: `PDF (*.pdf)`. مش جملة إنجليزي — دي القيمة اللي مربّع الحفظ
#: بيعرضها، والامتداد نفسه لازم يبقى لاتيني عشان النظام يفتح الملف. اللي بيتقاس
#: هنا إن **الرسائل** عربية، والفلتر مش رسالة.
FILTER_PATTERNS = re.compile(r"^[A-Za-z0-9 .+-]+ \(\*\.[A-Za-z0-9]+\)$")


def _is_a_file_filter(value: str) -> bool:
    return bool(FILTER_PATTERNS.match(value))


def test_every_catalogue_string_is_arabic_only() -> None:
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    dirty = {
        key: value
        for key, value in catalogue.items()
        if isinstance(value, str)
        and key not in NAME_SAMPLES
        and not _is_a_file_filter(value)
        and has_english_sentence(value)
    }
    assert not dirty, f"جمل إنجليزي جوّه نصوص عربية: {sorted(dirty)}"


def test_a_reason_template_stays_arabic_with_a_real_error_in_it() -> None:
    catalogue = json.loads(CATALOGUE.read_text(encoding="utf-8"))
    templates = {key: value for key, value in catalogue.items() if "{reason}" in str(value)}
    assert templates, "مفيش قالب فيه {reason}، فالتست مش بيمنع حاجة"
    for key, template in templates.items():
        for error in REAL_ERRORS:
            filled = str(template).replace("{reason}", arabic_reason(error))
            assert not has_english_sentence(filled), f"{key} with {type(error).__name__}: {filled}"


def test_a_reader_failure_reaches_the_user_in_arabic_only() -> None:
    refusal = explain_failure("xlsx", ValueError("File is not a zip file"))
    assert not has_english_sentence(refusal.message), refusal.message
    assert "detail" in refusal.context, "النص الخام لازم يتحفظ للّوج"


def test_the_raw_text_is_kept_for_the_log_and_not_shown() -> None:
    raw = "File is not a zip file (kind='xlsx', reason='BadZipFile')"
    refusal = explain_failure("xlsx", ValueError(raw))
    assert "File is not a zip file" in str(refusal.context.get("detail", ""))


def test_an_unmapped_failure_still_gets_an_arabic_sentence() -> None:
    """التست اتغيّر 2026-12-20 بعد ما الجملة العامة بقت بتقول العملية.

    المنتج بقى يستبدل `{doing}` باسم العملية («حفظ التقرير»)، فالمقارنة بقت
    بالجملة بعد الاستبدال بالعملية الافتراضية، والمعنى اللي بيتقاس هو هو:
    رسالة عربية بلا إنجليزي.
    """
    reason = arabic_reason(RuntimeError("something nobody mapped went wrong here"))
    assert reason == GENERIC_AR.format(doing=GENERIC_DOING)
    assert not has_english_sentence(reason)


def test_a_tax_refusal_names_its_reason_in_arabic() -> None:
    outcome = compute_case(
        "presumptive",
        {"turnover": "1000000", "period_start": "2026-01-01", "period_end": "2026-12-31"},
    )
    assert outcome.status == "not_computed"
    assert outcome.notes_ar, "الرفض لازم يقول سببه"
    for note in outcome.notes_ar:
        assert not has_english_sentence(note), note
    assert "outside the window" in str(outcome.detail.get("reason_en", ""))


def test_the_screens_never_paste_a_raw_exception_into_an_arabic_sentence() -> None:
    """`reason=str(error)` هي الشكل اللي طلّع النص الإنجليزي على الشاشة."""
    offenders = []
    for path in sorted(UI.rglob("*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"reason=str\((error|value|message|exc|exception)\b", line):
                offenders.append(f"{path.relative_to(REPO)}:{number}")
    assert not offenders, f"رسالة عربية بتاخد نص الاستثناء الخام: {offenders}"


def test_a_short_english_message_with_a_number_in_it_is_not_arabic() -> None:
    """`Bad CRC-32 for file 'xl/…'` عدّت لأن `-32` كسر تتابع تلات كلمات.

    الرسالة دي وصلت الشاشة من قراءة xlsx تالف، وثلاث حالات فازنج كانت بتفشل
    بيها. النص اللي مافيهوش حرف عربي واحد نص إنجليزي، مهما كانت كلماته قليلة.
    """
    from omni.format.reasons import GENERIC_AR, arabic_reason, has_english_sentence  # noqa: PLC0415

    raw = "Bad CRC-32 for file 'xl/worksheets/sheet1.xml'"
    assert has_english_sentence(raw) is True
    assert has_english_sentence("Entity 'lol0' not defined") is True
    # أسماء مفردة جوّه جملة عربية مسموحة
    assert has_english_sentence("صدّره UTF-8 وجرّب تاني") is False
    assert has_english_sentence("اقفل إكسل (Excel) وجرّب تاني") is False
    assert arabic_reason(ValueError(raw)) != raw
    sentence = arabic_reason(ValueError(raw))
    assert sentence == GENERIC_AR or any(
        "\u0600" <= character <= "\u06ff" for character in sentence
    )


def test_a_file_filter_is_not_a_sentence_but_prose_still_is() -> None:
    """الضابط السالب: الفلتر مابيتلقطش، والجملة الحقيقية بتتلقط."""
    assert _is_a_file_filter("PDF (*.pdf)") is True
    assert _is_a_file_filter("Word (*.docx)") is True
    assert _is_a_file_filter("الملف مش مقروء: File is not a zip file") is False


def test_a_locked_pdf_says_so_and_does_not_ask_for_a_retry() -> None:
    """كود الخطأ بيقول السبب: «محمي بكلمة سر» — مش «جرّبها تاني»."""
    from omni.extract.pdf import PdfError  # noqa: PLC0415 - الكود اللي بيطلع الرسالة
    from omni.format.reasons import arabic_reason  # noqa: PLC0415

    locked = arabic_reason(
        PdfError("the PDF is password protected", code="OMNI-EXT-013"),
        doing="قراءة جداول PDF",
    )
    # الرسالة اتغيّرت مع إصلاح ٢١ ديسمبر: «محمي بكلمة سر، شيل الحماية» بقت
    # «مقفول بكلمة سر — اكتب كلمة السر»، لأن المشفّر بصلاحيات بقى يتفتح
    # واللي بيسأل كلمة سر فعلًا هو اللي بياخد الرسالة دي. اللي بيتقاس هنا
    # زي ما هو: الرسالة تقول السبب ومتطلبش «جرّبها تاني».
    assert "كلمة سر" in locked, locked
    assert "جرّبها تاني" not in locked, locked

    broken = arabic_reason(
        PdfError("the PDF cannot be opened", code="OMNI-EXT-012"), doing="قراءة جداول PDF"
    )
    assert "تالف" in broken, broken
    assert "جرّبها تاني" not in broken, broken


def test_the_missing_arabic_ocr_data_is_explained_without_library_details() -> None:
    """OMNI-EXT-034: جملة عربية مفهومة — من غير أسماء لغات ولا قوايم في الشاشة."""
    from omni.extract.ocr import OcrError  # noqa: PLC0415 - الكود اللي بيطلع الرسالة
    from omni.format.reasons import arabic_reason  # noqa: PLC0415

    error = OcrError(
        "the OCR engine is missing language data",
        code="OMNI-EXT-034",
        context={"missing": ["ara"], "available": ["eng", "osd"]},
    )
    sentence = arabic_reason(error, fallback_ar="تعذّر قراءة الملف")
    assert "اللغة العربية" in sentence, sentence
    for leak in ("ara", "eng", "osd", "[", "]"):
        assert leak not in sentence, (leak, sentence)
