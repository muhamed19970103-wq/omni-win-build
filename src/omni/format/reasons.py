"""سبب الفشل اللي بيوصل للمستخدم: عربي بس، والنص الخام بيتحفظ للّوج.

DF-15: الرسالة كانت عربي صحيحة وبعدها «التفصيل: File is not a zip file
(kind='xlsx', reason='BadZipFile')». القارئ بياخد نص محلل إنجليزي، وكود داخلي،
والمسار تاني، واسم كلاس بايثون — وحاجة منها ما بتساعدوش يعمل إيه.

القاعدة هنا واحدة: الدالة دي هي الطريق الوحيد من استثناء لرسالة للمستخدم.
بتختار جملة عربية من نوع الخطأ، ولو النص اللي طلع فيه جملة إنجليزي بترجّع جملة
عامة عربية بدلها. النص الخام بيفضل في `context` بتاع الاستثناء، مش على الشاشة.
"""

from __future__ import annotations

import re
from typing import Any, Final

from omni.core.exceptions import OmniError

__all__ = [
    "ARABIC_BY_EXCEPTION",
    "GENERIC_AR",
    "arabic_reason",
    "has_english_sentence",
]

#: تلات كلمات لاتينية ورا بعض = جملة إنجليزي. كلمة واحدة (Excel، PDF، sha256)
#: مش جملة، والاسم العربي اللي جواه كلمة إنجليزي مسموح.
_LATIN_SENTENCE = re.compile(r"[A-Za-z][A-Za-z'’\-]*(?:\s+[A-Za-z][A-Za-z'’\-]*){2,}")

#: حرف عربي واحد = النص عربي، ولو جواه اسم إنجليزي.
_ARABIC_LETTER = re.compile(r"[\u0600-\u06FF]")

#: كلمة لاتينية واحدة، لحساب النص اللي كله إنجليزي.
_LATIN_WORD = re.compile(r"[A-Za-z][A-Za-z'’\-]*")

#: أقل عدد كلمات لاتينية يخلي النص إنجليزي لما مفيش حرف عربي واحد.
_TWO_WORDS = 2

#: خانة في قالب كتالوج (`{rows}`) مش كلمة إنجليزي.
_PLACEHOLDER = re.compile(r"\{[^}]*\}")

#: الجملة العامة لما مفيش حاجة أدق. بتقول اللي يعمله، مش اسم كلاس بايثون.
#: الشكل فيه «{doing}»: العملية اللي كانت بتتنفّذ، لأن «حصل خطأ واحنا بنقرا
#: الملف» كانت بتظهر كمان لما الحفظ أو التصدير يفشل (2026-12-20).
GENERIC_AR = "الخطوة «{doing}» ما تمّتش. جرّبها تاني، ولو اتكرر ابعت ملف السجل عشان نفحصه."
#: العملية الافتراضية لما محدش يقول إيه اللي كان بيحصل.
GENERIC_DOING = "الملف"

#: نوع الخطأ ← الجملة العربية اللي بتقول السبب والخطوة اللي بعدها.
ARABIC_BY_EXCEPTION: dict[str, str] = {
    "BadZipFile": (
        "الملف تالف أو المصنف مش إكسل حقيقي: البايتات اللي جواه مش أرشيف. "
        "افتحه في إكسل وصدّره من جديد، أو ابعت النسخة الأصلية."
    ),
    "FileNotFoundError": (
        "الملف مش موجود في المسار ده. اتأكد إنه لسه في مكانه وإن المسار مكتوب صح."
    ),
    "PermissionError": (
        "الملف مقفول أو مفتوح في برنامج تاني. اقفل البرنامج اللي فاتحه (إكسل مثلًا) وجرّب تاني."
    ),
    "IsADirectoryError": "المسار ده مجلد مش ملف. اختار ملف من جوّه المجلد.",
    "UnicodeDecodeError": ("ترميز الملف مش معروف. افتحه وصدّره بترميز UTF-8 وجرّب تاني."),
    "UnicodeError": "فيه حروف في الملف مش متقرية بالترميز اللي فيه. صدّره UTF-8 وجرّب تاني.",
    "EmptyDataError": "الملف فاضي أو مفيهوش صفوف بيانات.",
    "ParserError": "الملف مش متقرّي كجدول. اتأكد إنه ملف بيانات سليم ومفيهوش صفوف مكسورة.",
    "JSONDecodeError": "الملف مش JSON سليم. اتأكد إن الأقواس والفواصل مظبوطة.",
    "PDFEncryptedError": "الـPDF مقفول بكلمة سر. شيل كلمة السر وجرّب تاني.",
    "PdfError": "الـPDF تالف أو مقفول. اتأكد إنه بيفتح في قارئ PDF عادي.",
    "FileDataError": "الـPDF تالف أو مقفول. اتأكد إنه بيفتح في قارئ PDF عادي.",
    "TesseractNotFoundError": "محرك قراءة الصور مش متسطّب على الجهاز، فالصور مش هتتقرا.",
    "TesseractError": "محرك قراءة الصور رفض الصورة. جرّب صورة أوضح أو نسخة PDF نصية.",
    "TimeoutError": "العملية خدت وقت أطول من المسموح. جرّب الملف تاني، ولو كبير قسّمه.",
    "MemoryError": "الملف أكبر من الذاكرة المتاحة. جرّب ملف أصغر أو قسّمه.",
    "ConnectionError": "الاتصال بالسيرفر اتقطع. اتأكد من الشبكة وجرّب تاني.",
}


def has_english_sentence(text: str) -> bool:
    """النص فيه إنجليزي: تلات كلمات لاتينية ورا بعض، أو نص بلا حرف عربي خالص.

    الشرط التاني اتضاف بعد ما رسالة `Bad CRC-32 for file 'xl/…'` عدّت: «Bad CRC»
    كلمتين وبعدهم `-32` بيكسر التتابع، والنص كله إنجليزي برضه. النص اللي فيه
    حرف عربي واحد بيفضل عربي، لأن أسماء زي Excel وPDF مسموحة جوّاه.
    """
    body = _PLACEHOLDER.sub(" ", text or "")
    if _LATIN_SENTENCE.search(body):
        return True
    return not _ARABIC_LETTER.search(body) and len(_LATIN_WORD.findall(body)) >= _TWO_WORDS


def _looks_arabic(text: str) -> bool:
    """النص عربي فعلًا: حروفه العربية أكتر من اللاتينية، ومفيهوش `[Errno`."""
    if "[Errno" in text:
        return False
    arabic = len(_ARABIC_LETTER.findall(text))
    latin = len(_LATIN_WORD.findall(text))
    return arabic > 0 and arabic >= latin


def _clean(candidate: str, *, doing: str = GENERIC_DOING) -> str:
    """جملة عربية آمنة: لو فيها جملة إنجليزي بترجع الجملة العامة."""
    if candidate and not has_english_sentence(candidate):
        return candidate
    return GENERIC_AR.format(doing=doing)


#: رسالة عربية لكل كود خطأ معروف. الكود أدق من نص الاستثناء: نص `OMNI-EXT-013`
#: إنجليزي («the PDF is password protected»)، وكان بيوصل للمستخدم كجملة عامة
#: فيها «جرّبها تاني» — وده غلط على خطأ مش هيتصلح بالتكرار (كلمة سر، ملف تالف).
ARABIC_BY_CODE: Final[dict[str, str]] = {
    "OMNI-EXT-011": "الملف مش موجود في المكان ده — اتأكد إنه اتنقل أو اتمسح، واختاره تاني.",
    "OMNI-EXT-012": "الملف مش مقروء، ممكن يكون تالف.",
    "OMNI-EXT-013": "الملف مقفول بكلمة سر فعلًا — اكتب كلمة السر اللي جاية مع الملف عشان يفتح.",
    "OMNI-EXT-014": "الملف مفيهوش صفحات.",
    "OMNI-EXT-015": "الملف اتفتح وبعدين ما اتقراش — ممكن يكون تالف.",
    "OMNI-EXT-016": "الملف أكبر من اللي القارئ بيقبله.",
    "OMNI-EXT-017": (
        "الملف مش مقروء من محرّكَي القراءة — جرّبه في قارئ PDF تاني، أو اطبعه من جديد PDF وجرّب تاني."
    ),
    "OMNI-EXT-030": "مفيش جداول في الملف ده — مفيش حاجة تتكتب في إكسل.",
    "OMNI-EXT-038": (
        "الملف مش منزّل بالكامل على الجهاز (سحابي) — افتحه من OneDrive أو نزّله "
        "على الجهاز، وجرّب تاني."
    ),
    "OMNI-EXT-037": (
        "محرّك قراءة الصور ناقصه ملف إعدادات القراءة — "
        "استخدم نسخة التسطيب الكاملة، أو ثبّت حزمة القراءة كاملة، وجرّب تاني."
    ),
    "OMNI-EXT-034": (
        "محرّك قراءة الصور مش لاقي بيانات اللغة العربية على الجهاز — "
        "ثبّت حزمة اللغة العربية لمحرّك القراءة، أو استخدم نسخة التسطيب الكاملة، "
        "وجرّب تاني."
    ),
    "OMNI-EXP-031": "المصنف اللي هيتلزق فيه مش موجود.",
    "OMNI-EXP-032": "الشيت المطلوب مش في المصنف.",
    "OMNI-EXP-033": "الخلية لازم تكون زي C5.",
}


def arabic_reason(error: Any, *, fallback_ar: str = "", doing: str = GENERIC_DOING) -> str:
    """رسالة عربية بس عن سبب الفشل — من استثناء، أو من نص جاي من عملية تانية.

    ``OmniError`` بيرجّع رسالته هو (مكتوبة عربي)، والباقي بيتختار بنوع الخطأ.
    النص الخام مش بيرجع هنا أبدًا: مكانه `context` بتاع الاستثناء أو اللوج.
    ``doing`` هي العملية اللي كانت بتتنفّذ («حفظ التقرير»، «دمج الجدولين»)،
    فالرسالة العامة بتقول إيه اللي ما تمّش بدل «حصل خطأ».
    """
    fallback = fallback_ar or GENERIC_AR.format(doing=doing)
    if isinstance(error, OmniError):
        by_code = ARABIC_BY_CODE.get(str(getattr(error, "code", "")))
        if by_code:
            return by_code
        return _clean(error.message, doing=doing)
    if isinstance(error, str):
        # نص جاي من عملية تانية: لو عربي مقروء بيفضل زي ما هو (هو الأدق)،
        # ولو فيه جملة إنجليزي بيتشال.
        return _clean(error.strip(), doing=doing)
    # رسالة الاستثناء نفسه: بتفضل بس لو مكتوبة **عربي**. نص إنجليزي زي
    # «boom» أو «Bad CRC» كان بيوصل للمستخدم كما هو لأنه مش «جملة»، والمستخدم
    # مالوش دعوة بيه (2026-12-20).
    own = str(error).strip()
    # «عربي» يعني حروفه العربية أكتر من اللاتينية: رسالة زي
    # «[Errno 17] File exists: '/tmp/ملف.txt'» فيها حرف عربي (اسم الملف) وهي
    # إنجليزي خام، وكانت بتوصل للمستخدم زي ما هي.
    if own and not has_english_sentence(own) and _looks_arabic(own):
        return own
    name = type(error).__name__
    mapped = ARABIC_BY_EXCEPTION.get(name)
    if mapped is None:
        # بعض الاستثناءات بتغيّر اسمها بحسب المكتبة، فالاسم الأب بيفيد.
        for base in type(error).__mro__[1:]:
            mapped = ARABIC_BY_EXCEPTION.get(base.__name__)
            if mapped is not None:
                break
    return _clean(mapped or fallback, doing=doing)
