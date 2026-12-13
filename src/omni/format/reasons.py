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
from typing import Any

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
GENERIC_AR = "حصل خطأ واحنا بنقرا الملف. جرّب تاني، ولو اتكرر ابعت الملف نفسه عشان نفحصه."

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


def _clean(candidate: str) -> str:
    """جملة عربية آمنة: لو فيها جملة إنجليزي بترجع الجملة العامة."""
    return candidate if candidate and not has_english_sentence(candidate) else GENERIC_AR


def arabic_reason(error: Any, *, fallback_ar: str = GENERIC_AR) -> str:
    """رسالة عربية بس عن سبب الفشل — من استثناء، أو من نص جاي من عملية تانية.

    ``OmniError`` بيرجّع رسالته هو (مكتوبة عربي)، والباقي بيتختار بنوع الخطأ.
    النص الخام مش بيرجع هنا أبدًا: مكانه `context` بتاع الاستثناء أو اللوج.
    """
    if isinstance(error, OmniError):
        return _clean(error.message)
    if isinstance(error, str):
        # نص جاي من عملية تانية: لو عربي مقروء بيفضل زي ما هو (هو الأدق)،
        # ولو فيه جملة إنجليزي بيتشال.
        return _clean(error.strip())
    # رسالة الاستثناء نفسه: لو مكتوبة عربي بيفضل، لأنها الأقرب للحالة.
    own = str(error).strip()
    if own and not has_english_sentence(own):
        return own
    name = type(error).__name__
    mapped = ARABIC_BY_EXCEPTION.get(name)
    if mapped is None:
        # بعض الاستثناءات بتغيّر اسمها بحسب المكتبة، فالاسم الأب بيفيد.
        for base in type(error).__mro__[1:]:
            mapped = ARABIC_BY_EXCEPTION.get(base.__name__)
            if mapped is not None:
                break
    return _clean(mapped or fallback_ar)
