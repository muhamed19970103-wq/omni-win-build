"""صياغة العدّ بالعربي: واحد، اتنين، من 3 لـ10، ومن 11 لفوق.

جملة فيها رقم واسم لازم تتفق: «فترة واحدة»، «فترتين»، «3 فترات»، «11 فترة».
قالب واحد فيه `{count}` بيدّي «3 فترة» - ودي كلمة مكسورة بيقراها محمد على
الشاشة، مش تفصيلة.
"""

from __future__ import annotations

from omni.branding.catalog import available_keys, current_locale, t
from omni.format.numbers import number_text, to_numerals

__all__ = ["count_of"]

#: حدود الصيغ: 2 مثنى، ومن 3 لـ10 جمع.
_DUAL = 2
_FEW_MIN = 3
_FEW_MAX = 10

#: البواقي اللي بعدها الاسم مفرد بلا تنوين: 100 و101 و102.
_HUNDRED_REMAINDERS = frozenset({0, 1, 2})

#: الصفر بيتكتب كلمة، لأن «0 صفوف» بيتقري زي عطل عدّاد.
_ZERO = "صفر"


def _zero(key: str) -> str:
    """الصفر: «بلا أخطاء» لو العائلة عندها `none`، وإلا «صفر X».

    «0 صفًا» بتنوين النصب غلط، والكلمة «صفر» أوضح من الرقم في العدّاد اللي بيقول
    «مفيش حاجة». وفي جملة زي «3 نتائج · 0 خطأ · 0 تحذير» الصفر بيتقري زي عطل
    عدّاد، فالعائلة اللي عندها `none` («بلا أخطاء») بتستخدمه، واللي ماعندهاش
    بتفضل على «صفر X» بدل ما ترمي مفتاح مش موجود (DF-220).
    """
    if f"{key}.none" in available_keys(current_locale()):
        return t(f"{key}.none")
    return t(f"{key}.few", count=_ZERO)


def count_of(number: int, key: str, *, latin: bool = False, group: bool = False) -> str:
    """الاسم مع عدده، بصيغته الصح، من مفاتيح `key.one/.two/.few/.many`.

    القاعدة: 1 مفرد، 2 مثنى، 3-10 جمع، 11-99 مفرد منصوب، وما فوقهم بيتحدد
    بآخر رقمين (100 «فترة»، 103 «فترات»).

    `latin=True` بيكتب الرقم لاتيني، وده اللي الواجهة بتطلبه: «٥٠» العربي-الهندي
    في حجم صغير بيتقري «٠». التقارير المطبوعة بتفضل على العربي-الهندي.
    `group=True` بيحط فاصل الآلاف («1,234,567»)، وده لعدّاد كبير على شاشة.
    """
    total = abs(int(number))
    remainder = total % 100
    if total == 0:
        return _zero(key)
    if total == 1:
        return t(f"{key}.one")
    if total == _DUAL:
        return t(f"{key}.two")
    if group:
        # التجميع من الوحدة الواحدة: صيغة الأرقام مكانها `omni.format.numbers`.
        written = number_text(total, "count")
        if not latin:
            written = "".join(part if part == "," else to_numerals(int(part)) for part in written)
    else:
        written = str(total) if latin else to_numerals(total)
    if _FEW_MIN <= remainder <= _FEW_MAX:
        return t(f"{key}.few", count=written)
    if remainder in _HUNDRED_REMAINDERS:
        # 100 و101 و102: الاسم مفرد بلا تنوين («100 صف»، «101 صف»)، مش «صفًا»
        # اللي هي صيغة 11-99.
        return t(f"{key}.hundred", count=written)
    return t(f"{key}.many", count=written)
