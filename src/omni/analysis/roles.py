"""مطابقة أعمدة الجدول بأدوار: «ده عمود الصافي»، «ده عمود التاريخ».

المطابقة على مرحلتين: **تامة** الأول (اسم العمود زي الاسم المعروف بالحرف بعد
توحيد الحروف والمسافات)، وبعدها **جزئية** بالأطول — عشان «صافي قبل الضريبة»
تغلب «صافي» لو الاتنين موجودين.

الموديول ده مقصود يكون مستقل: كل تحليل بيقول أدواره هو، ومش بيورث أدوار تحليل
تاني. الوراثة كانت بتخلي «تاريخ النهاية» في العقود يتاكل كـ«تاريخ» بتاع تحليل
فلوس، فالعمود يفضل من غير دور والنهاية متتحسبش.
"""

from __future__ import annotations

from omni.analysis.trial_balance import _fold


def assign_roles(
    columns: list[str] | tuple[str, ...], names: dict[str, tuple[str, ...]]
) -> dict[str, str]:
    """دور كل عمود من الأسماء المعروفة، من غير ما دور ياخد عمودين."""
    folded = {_fold(column): column for column in columns}
    roles: dict[str, str] = {}
    taken: set[str] = set()
    for role, candidates in names.items():
        for name in candidates:
            hit = folded.get(_fold(name))
            if hit is not None and hit not in taken:
                roles[role] = hit
                taken.add(hit)
                break
    for role, candidates in names.items():
        if role in roles:
            continue
        best: str | None = None
        best_length = 0
        for name in candidates:
            for column in columns:
                if column in taken:
                    continue
                if _fold(name) in _fold(column) and len(name) > best_length:
                    best = column
        if best is not None:
            roles[role] = best
            taken.add(best)
    return roles
