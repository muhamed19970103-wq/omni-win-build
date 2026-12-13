"""لماذا فشل فتح ملف، بالعربي، وبالخطوة اللي المستخدم يعملها.

رسالة الاستثناء (`BadZipFile: File is not a zip file`) مش رسالة للمستخدم: مش
بتقول إيه المشكلة بالعربي ولا إيه اللي يعمله. الدالة دي بتاخد نص الخطأ اللي وصل
من القراءة وبترجّعه جملة واحدة مفهومة، وبتحط النص الأصلي في التفاصيل للدعم.
"""

from __future__ import annotations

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


def explain(text: str) -> str:
    """جملة عربية واحدة تقول المشكلة والخطوة، لأي خطأ في قراءة ملف."""
    for marker, key in KNOWN:
        if marker in text:
            return t(key)
    return t("shell.failure.generic")
