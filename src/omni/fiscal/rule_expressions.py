"""تعبيرات القواعد ومصادرها: أي رقم في تعبير لازم يكون له سعر في الباك بمصدره.

الباك بيحمل القواعد كنص عربي بمصدرها (`statement_ar` · `source_id` · `citation`)
وبيحمل الأسعار (`rates`) بمصدرها. الناقص هو **التعبير** اللي بيتنفّذ: محرّك
القواعد (`omni.rules.engine`) بيفهم تعبيرات، بس مفيش قاعدة في الباك بتحمل واحد.

الموديول ده بيحرس الجسر: أي قاعدة تاخد `expression` لازم كل رقم فيها يتحلّ لسعر
موجود في نفس الباك بمصدره (`source_id` + `citation`)، والقاعدة نفسها لازم تكون
بمصدرها. تعبير فيه رقم مخترع بيسقّط الفحص، ومش بيتخزن.
"""

from __future__ import annotations

import re
from typing import Any

from omni.fiscal.packs import RulePack

#: الأرقام في تعبير: 0.10 · 10 · 1_200.5 — مش أسماء ولا حروف.
NUMBER = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.])")


def _rules(pack: RulePack) -> list[dict[str, Any]]:
    """قواعد الباك كما هي في الملف (الـdataclass مابيمثّلش التعبير)."""
    rules = pack.raw.get("rules") or []
    return [rule for rule in rules if isinstance(rule, dict)]


def _rate_values(pack: RulePack) -> dict[str, str]:
    """قيمة كل سعر في الباك كنص، بمفتاح نوعه (kind).

    القراءة من `RulePack.rates` (الأسعار المحلّلة) مش من `raw`: حارس
    `test_withholding_rate_is_never_shown_as_approved` بيمنع أي ملف جديد يقرا
    `rates` من الملف الخام ويلفّ حوالين طبقة الحالات — والفحص ده مابيعرضش رقم،
    بيسأل بس «الرقم ده هو نفسه سعر في الباك؟».
    """
    values: dict[str, str] = {}
    for rate in pack.rates:
        if rate.kind:
            values[str(rate.kind)] = str(rate.rate)
    return values


def _justified(rate_kind: str, constant: str, rates: dict[str, str]) -> bool:
    """الرقم ده هو نفسه سعر الباك؟ (مقارنة رقمية، مش نصية)."""
    if rate_kind not in rates:
        return False
    try:
        return float(rates[rate_kind]) == float(constant)
    except (TypeError, ValueError):
        return False


def expression_problems(pack: RulePack) -> list[str]:
    """كل تعبير بيرجع رقمه لسعر بمصدره؟ ولا قايمة مشاكل.

    الفحص بيتنفّذ على كل قاعدة فيها `expression`:
    - القاعدة لازم تكون بمصدرها (`source_id` و`citation`)؛
    - كل رقم في التعبير لازم يتحلّ لسعر في الباك، والسعر ده بيتمسك بـ
      `expression_rate` (نوع السعر) أو `expression_sources` (خريطة رقم ← نوع سعر).
    """
    problems: list[str] = []
    rates = _rate_values(pack)
    for rule in _rules(pack):
        expression = rule.get("expression")
        if not expression:
            continue
        rule_id = str(rule.get("rule_id") or "?")
        if not rule.get("source_id") or not rule.get("citation"):
            problems.append(f"{rule_id}: تعبير بلا مصدر (source_id/citation)")
        mapping = rule.get("expression_sources")
        default_kind = str(rule.get("expression_rate") or rule.get("applies_to") or "")
        for constant in NUMBER.findall(str(expression)):
            kinds = mapping.get(constant) if isinstance(mapping, dict) else None
            candidates = [str(kind) for kind in (kinds if isinstance(kinds, list) else [kinds])] if kinds else [default_kind]
            if not any(_justified(kind, constant, rates) for kind in candidates):
                problems.append(
                    f"{rule_id}: الرقم {constant} في التعبير مش سعر في الباك"
                    f" ({', '.join(candidates) or 'مفيش نوع سعر'})"
                )
    return problems


def rules_without_expression(pack: RulePack) -> list[str]:
    """القواعد اللي لسه من غير تعبير — بتتقال بالاسم بدل ما تتجاهل بصمت."""
    return [str(rule.get("rule_id") or "?") for rule in _rules(pack) if not rule.get("expression")]
