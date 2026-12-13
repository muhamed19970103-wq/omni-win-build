"""لماذا فشل فتح ملف، بالعربي، وبالخطوة اللي المستخدم يعملها.

رسالة الاستثناء (`BadZipFile: File is not a zip file`) مش رسالة للمستخدم: مش
بتقول إيه المشكلة بالعربي ولا إيه اللي يعمله. الدالة دي بتاخد نص الخطأ اللي وصل
من القراءة وبترجّعه جملة واحدة مفهومة، وبتحط النص الأصلي في التفاصيل للدعم.
"""

from __future__ import annotations

import re
from typing import Final

from omni.branding.catalog import t

#: (علامة في نص الخطأ, مفتاح الجملة) — بالترتيب: الأخص الأول.
KNOWN: Final[tuple[tuple[str, str], ...]] = (
    ("BadZipFile", "shell.failure.zip"),
    ("not a zip file", "shell.failure.zip"),
    ("OMNI-IO-002", "shell.failure.missing"),
    ("No such file", "shell.failure.missing"),
    ("FileNotFoundError", "shell.failure.missing"),
    ("PermissionError", "shell.failure.permission"),
    # الرمز بيقول السبب، والقارئ بيرجّعه مع الخطأ: كل كود ليه جملته، والجملة
    # العامة بقت آخر احتمال مش أول واحد. قبل كده كل ملف مرفوض كان بيسمع
    # «تالف أو محمي بكلمة سر» مهما كان السبب.
    ("OMNI-IO-011", "shell.failure.empty"),
    ("OMNI-IO-003", "shell.failure.unsupported"),
    ("OMNI-IO-012", "shell.failure.ocr_missing"),
    ("OMNI-IO-010", "shell.failure.too_big"),
    ("OMNI-IO-001", "shell.failure.unreadable"),
    ("OMNI-IO-", "shell.failure.unreadable"),
)


#: حروف عربية: علامة إن النص جملة مكتوبة للمستخدم، مش نص استثناء.
_ARABIC = re.compile(r"[\u0600-\u06FF]")

#: «OmniValueError: [OMNI-IO-008] تعذّر… (path='…')» — اسم الاستثناء وسياقه
#: للدعم، مش للمستخدم. الجملة العربية بتوصل، والاسم والسياق بيتشالوا.
_EXC_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*(?:Error|Exception|Warning):\s*")
_EXC_CONTEXT = re.compile(r"\s*\([a-z_]+=.*\)\s*$", re.DOTALL)


def user_reason(message: str) -> str:
    """الجملة اللي المستخدم بيقراها: نص الخدمة لو هو عربي، وإلا الترجمة.

    الخدمة بتبني جملة عربية فيها السبب والخطوة («صيغة غير مدعومة: .heic — …»)،
    والواجهة كانت بتبعت النص ده لـ`explain` فتبدّله بجملة عامة، فالسبب اللي
    اتكتب بيضيع قبل الشاشة.

    والرسالة بتوصل من `_on_load_failed` على شكل `f"{type(error).__name__}: {error}"`،
    و`str` للاستثناء بيحط السياق في الآخر: الجملة العربية كانت بتوصل ومعاها
    `OmniValueError:` و`(path='…')`، والمستخدم بيقرا اسم كلاس مش سبب. الاتنين
    بيتشالوا هنا، والتفاصيل الكاملة بتفضل في `load_state["error"]` للدعم.
    """
    text = _EXC_NAME.sub("", message.strip())
    text = _EXC_CONTEXT.sub("", text).strip()
    if _ARABIC.search(text):
        return text
    return explain(text)


def explain(text: str) -> str:
    """جملة عربية واحدة تقول المشكلة والخطوة، لأي خطأ في قراءة ملف."""
    for marker, key in KNOWN:
        if marker in text:
            return t(key)
    return t("shell.failure.generic")
