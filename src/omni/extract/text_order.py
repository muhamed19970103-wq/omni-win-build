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


#: أشكال الحروف التقديمية (ﺳﺒﺘﻤﺒﺮ): المولّد رتّبها بنفسه، فالكلمة جاية منطقية.
PRESENTATION_LETTER = re.compile(r"[\ufb50-\ufdff\ufe70-\ufeff]")
#: مقطع عربي: حروف عربية + الترقيم اللي بيلزق فيها.
_ARABIC_RUN = re.compile(r"[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]+")
#: مقطع لاتيني/أرقام: بيتكتب من الشمال لليمين، فمحتواه ميتعكسش أبدًا.
_LTR_CHARS = r"0-9A-Za-z\u0660-\u0669\u06f0-\u06f9"
_LTR_RUN = re.compile(rf"[{_LTR_CHARS}]+")
#: «ال» في أول الكلمة و«لا» في آخرها: بيفرّقوا النص المنطقي من النص البصري.
_ALEF_LAM = re.compile(r"^ال")
_LAM_ALEF = re.compile(r"لا$")


def _segments(text: str) -> list[tuple[str, bool]]:
    """النص مقاطع (محتوى، عربي؟) — العربي لوحده واللاتيني/الأرقام لوحدهم."""
    parts: list[tuple[str, bool]] = []
    index = 0
    while index < len(text):
        arabic = _ARABIC_RUN.match(text, index)
        latin = None if arabic else _LTR_RUN.match(text, index)
        match = arabic or latin
        if match:
            parts.append((match.group(0), bool(arabic)))
            index = match.end()
        else:
            parts.append((text[index], False))
            index += 1
    return parts


def word_in_logical_order(
    text: str, *, right_to_left: bool, drawn_backwards: bool | None = None
) -> str:
    """كلمة واحدة: NFKC، وعكس **المقاطع العربية بس** — والأرقام واللاتيني ما بيتعكسوش.

    مفيش عكس لكلمة كاملة: الكلمة بتتقسّم مقاطع، العربي بس بيتعكس في مكانه،
    والأرقام واللاتيني بيتنقلوا زي ما هم. اللي كان بيحصل قبل كده إن الكلمة
    كلها بتتعكس، فـ`2024-سبتمبر-30` بقت `03-سبتمبر-4202`، و`-ACH` بقت `HCA-`،
    و«تحويل» بقت «ليوحت».
    """
    raw = str(text)
    base = unicodedata.normalize("NFKC", raw)
    if not right_to_left:
        return base
    if NUMERIC_WORD.match(base.strip()) or not ARABIC_LETTER.search(base):
        return base
    if not _LTR_RUN.search(base):
        # كلمة عربية بحتة: العكس على الحروف الخام الأول، وبعدين NFKC.
        # العكس بعد NFKC بيفكّ «لا» لمقطعين، فتطلع «االلهي» بدل «الاهلي».
        return unicodedata.normalize("NFKC", raw[::-1])
    if drawn_backwards is False:
        return base
    segments = _segments(base)
    # جزيرة محصورة بين لاتيني/أرقام في الطرفين (`2024-سبتمبر-30`): الجزيرة
    # نفسها متّرتبة صح، فبنعكس المقاطع العربية بس في مكانها.
    if not segments[0][1] and not segments[-1][1]:
        return "".join(chunk[::-1] if is_arabic else chunk for chunk, is_arabic in segments)
    # كلمة عربية الطرف (وصف حركة بنك: `ACH-شركات`): الترتيب كله بصري، فبنعكس
    # ترتيب المقاطع، ومحتوى اللاتيني/الأرقام بيفضل زي ما هو. الترقيم اللي لازق
    # في مقطع لاتيني بيمشي معاه (`-ACH` وحدة واحدة، مش `ACH` و`-`).
    glued: list[tuple[str, bool]] = []
    for index, (chunk, is_arabic) in enumerate(segments):
        following = segments[index + 1] if index + 1 < len(segments) else None
        neutral = not is_arabic and not _LTR_RUN.fullmatch(chunk)
        if neutral and following is not None and not following[1]:
            glued.append((chunk + following[0], False))
            segments[index + 1] = ("", True)
            continue
        if chunk:
            glued.append((chunk, is_arabic))
    return "".join(
        chunk[::-1] if is_arabic else chunk for chunk, is_arabic in reversed(glued)
    )


def page_char_positions(page: object) -> list[tuple[float, float, str]]:
    """كل حرف في الصفحة بـ(x, y, الحرف) — لمعرفة اتجاه رسم الكلمة."""
    positions: list[tuple[float, float, str]] = []
    try:
        raw = page.get_text("rawdict")
    except Exception:
        return positions
    for block in raw.get("blocks", []):
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                for char in span.get("chars", []):
                    if str(char.get("c", "")).strip():
                        positions.append((char["bbox"][0], char["bbox"][1], char["c"]))
    return positions


def word_drawn_backwards(
    bbox: tuple[float, float, float, float],
    text: str,
    positions: list[tuple[float, float, str]],
) -> bool:
    """هل حروف الكلمة مرسومة بعكس ترتيبها؟ (بصري = أول حرف في النص على اليمين).

    ده الحكم الوحيد اللي بيمشي على أي ملف: بنقرا **مكان الحرف** مش بنفترض ترتيبه.
    """
    x0, y0, x1, y1 = bbox
    inside = sorted(
        (x, ch) for x, y, ch in positions if x0 - 0.6 <= x <= x1 + 0.6 and y0 - 1.5 <= y <= y1 + 1.5
    )
    if len(inside) < 2:
        return False
    drawn = "".join(ch for _x, ch in inside)
    stripped = "".join(ch for ch in str(text) if ch.strip())
    # النص العربي العادي أول حرف فيه على اليمين، فترتيب x بيطلع معكوسه.
    # اللي بيطلع زي النص نفسه من الشمال لليمين هو اللي مخزّن بصري.
    return drawn == stripped and drawn != stripped[::-1]


def _islands_left_to_right(
    words: list[tuple[float, float, float, str]],
) -> list[tuple[float, float, float, str]]:
    """جزر لاتينية متجاورة جوه خلية عربية: تتجمّع جزيرة واحدة وتترتب LTR.

    الخلية العربية بترتب كلماتها من اليمين، وده صح لكل كلمة عربية. لكن كلمتين
    لاتينيتين ورا بعض (`Off us`) لازم يفضلوا شمال-يمين — قاعدة الاتجاه الداخلي
    للجزيرة بتغلب اتجاه الخلية.
    """
    result: list[tuple[float, float, float, str]] = []
    index = 0
    while index < len(words):
        if ARABIC_LETTER.search(words[index][3]):
            result.append(words[index])
            index += 1
            continue
        end = index
        while end < len(words) and not ARABIC_LETTER.search(words[end][3]):
            end += 1
        result.extend(sorted(words[index:end], key=lambda word: word[0]))
        index = end
    return result


def cell_text(
    words: list[tuple[float, float, float, str]],
    *,
    positions: list[tuple[float, float, str]] | None = None,
) -> str:
    """كلمات خلية واحدة (x0، x1، y، نص) → نصها بالترتيب المنطقي.

    عربي: الأيمن الأول. غيره: الأيسر الأول. وكل كلمة ترجع لترتيبها مرة واحدة.
    `reverse_letters` بيقول هل حروف الصفحة جاية بصري (مقلوبة) — بيتحسب مرة
    للصفحة كلها في `letters_arrive_reversed`، ولما ميجيش بنحكم من الخلية نفسها.
    """
    if not words:
        return ""
    joined = " ".join(word[3] for word in words)
    right_to_left = is_right_to_left(joined)
    sign = -1.0 if right_to_left else 1.0
    ordered = sorted(words, key=lambda word: (round(word[2], 1), sign * word[0]))
    ordered = _islands_left_to_right(ordered)
    # العكس قرار **الكلمة** مش الخلية: خلية فيها عربي ولاتيني (وصف حركة بنك)
    # العربي جواها لسه محتاج يتظبط، واللاتيني ما بيتلمسش. ولما يبقى عندنا مكان
    # الحروف، بنعكس بس الكلمة اللي حروفها مرسومة بعكس ترتيبها — مش كل عربي.
    parts = [
        word_in_logical_order(
            word[3],
            right_to_left=True,
            drawn_backwards=(
                word_drawn_backwards((word[0], word[2], word[1], word[2]), word[3], positions)
                if positions
                else None
            ),
        )
        for word in ordered
    ]
    return " ".join(" ".join(parts).split())
