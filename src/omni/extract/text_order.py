"""ترتيب نص الخلية مرة واحدة: من الشكل البصري اللي في الـPDF للترتيب المنطقي.

العربي في الـPDF بيتكتب **بصري**: حروف الكلمة معكوسة، وترتيب الكلمات معكوس
(اللي بيترسم على الشمال بيبقى آخر الجملة). فأي مكان بيجمّع كلمات في خلية لازم
يمشي على القاعدة دي مرة واحدة: الكلمات تترتب على محور x حسب الاتجاه، وكل كلمة
ترجع لترتيبها. **مفيش عكس على النص بعد التجميع** — العكس مرتين بيرجّع النص
مقلوب تاني، وده اللي كان بيطلع «الموردين ض.ق.م المستحقة على».
"""

from __future__ import annotations

import re
import unicodedata

#: حروف عربية: وجودهم بيقول إن الخلية عربية.
ARABIC_LETTER = re.compile(r"[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]")
#: حروف لاتينية: بتقيس إذا كانت الخلية إنجليزية أكتر من عربية.
LATIN_LETTER = re.compile(r"[A-Za-z]")


def is_right_to_left(text: str) -> bool:
    """النص عربي أكتر من إنجليزي — الحكم على عدد الحروف."""
    return len(ARABIC_LETTER.findall(text)) > len(LATIN_LETTER.findall(text))


#: كلمة أرقام/ترقيم بس: «125,000.00» أو «(1,200.50)».
NUMERIC_WORD = re.compile(r"^[0-9٠-٩][0-9٠-٩.,:/%()\-]*$")


def word_in_logical_order(text: str, *, right_to_left: bool) -> str:
    """كلمة واحدة: NFKC، وعكس الحروف مرة واحدة — والأرقام ما بتتعكسش.

    الرقم في الـPDF بيتكتب من الشمال لليمين، فلو اتقلب مع العربي بيطلع
    «00.000,521» بدل «125,000.00». الرقم وحدة واحدة بتفضل زي ما هي.
    """
    base = unicodedata.normalize("NFKC", str(text))
    if not right_to_left or NUMERIC_WORD.match(base.strip()):
        return base
    return base[::-1]


def cell_text(words: list[tuple[float, float, float, str]]) -> str:
    """كلمات خلية واحدة (x0، x1، y، نص) → نصها بالترتيب المنطقي.

    عربي: الأيمن الأول. غيره: الأيسر الأول. وكل كلمة ترجع لترتيبها مرة واحدة.
    """
    if not words:
        return ""
    joined = " ".join(word[3] for word in words)
    right_to_left = is_right_to_left(joined)
    sign = -1.0 if right_to_left else 1.0
    ordered = sorted(words, key=lambda word: (round(word[2], 1), sign * word[0]))
    parts = [word_in_logical_order(word[3], right_to_left=right_to_left) for word in ordered]
    return " ".join(" ".join(parts).split())
