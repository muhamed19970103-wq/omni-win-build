"""تعبيرات القواعد: أي رقم في تعبير لازم يكون سعر في الباك بمصدره.

DF-21: الباك فيه ٥٨ قاعدة نصية بمصادرها، وصفر تعبيرات — والمحرّك بيفهم تعبيرات.
الحارس ده بيمنع إن حد يضيف تعبير برقم مخترع: الرقم لازم يتحلّ لسعر موجود في نفس
الباك، والقاعدة لازم تكون بمصدرها.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest

from omni.fiscal.packs import Rate, RulePack
from omni.fiscal.rule_expressions import expression_problems, rules_without_expression

DATA = Path(__file__).resolve().parents[1] / "src" / "omni" / "fiscal" / "data"


def _pack(raw: dict[str, Any]) -> RulePack:
    """باك صغير من dict: نفس الشكل اللي الملفات بتستعمله."""
    return RulePack(
        pack_id=str(raw.get("pack_id", "probe")),
        version=str(raw.get("version", "1.0")),
        jurisdiction=str(raw.get("jurisdiction", "EG")),
        title_ar=str(raw.get("title_ar", "حزمة اختبار")),
        effective_from=date(2026, 1, 1),
        effective_to=None,
        review_required=True,
        sources={str(source["id"]): source for source in raw.get("sources", [])},
        rates=tuple(
            Rate(
                kind=str(rate["kind"]),
                rate=Decimal(str(rate["rate"])),
                start=date(2026, 1, 1),
                end=None,
                source_id=str(rate.get("source_id", "law-151-2026")),
                citation=str(rate.get("citation", "المادة")),
            )
            for rate in raw.get("rates", [])
        ),
        rules=(),
        unsourced_items=(),
        raw=raw,
    )


def _base(expression: str | None, *, rate: str = "0.10", cite: bool = True) -> dict[str, Any]:
    rule: dict[str, Any] = {
        "rule_id": "probe-dividend",
        "kind": "dividend_tax",
        "applies_to": "dividend_standard",
        "statement_ar": "توزيعات الأرباح 10%.",
    }
    if cite:
        rule["source_id"] = "law-151-2026"
        rule["citation"] = "المادة 56 مكررًا"
    if expression is not None:
        rule["expression"] = expression
    return {
        "pack_id": "probe",
        "version": "1.0",
        "jurisdiction": "EG",
        "sources": [{"id": "law-151-2026", "title_ar": "قانون", "document_sha256": "0" * 64}],
        "rates": [{"kind": "dividend_standard", "rate": rate, "source_id": "law-151-2026"}],
        "rules": [rule],
    }


def test_an_expression_that_uses_the_packs_own_rate_passes() -> None:
    assert expression_problems(_pack(_base("declared_rate == 0.10"))) == []


def test_an_invented_number_in_an_expression_is_refused() -> None:
    problems = expression_problems(_pack(_base("declared_rate == 0.25")))
    assert problems, "تعبير برقم مش في الباك عدّى"
    assert "0.25" in problems[0]


def test_an_expression_without_a_citation_is_refused() -> None:
    problems = expression_problems(_pack(_base("declared_rate == 0.10", cite=False)))
    assert any("بلا مصدر" in problem for problem in problems), problems


def test_a_rule_without_an_expression_is_named_not_ignored() -> None:
    pack = _pack(_base(None))
    assert rules_without_expression(pack) == ["probe-dividend"]
    assert expression_problems(pack) == []


def test_every_pack_that_ships_has_no_unsourced_expression() -> None:
    """الباكات اللي في الشجرة: مفيش تعبير برقم مش مسنود لسعر."""
    packs = [path for path in DATA.glob("*.json") if path.name != "pack-ledger.json"]
    assert packs, "مفيش باكات في الشجرة"
    for path in packs:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or "rules" not in raw:
            continue
        assert expression_problems(_pack(raw)) == [], path.name


def test_the_shipped_packs_still_have_no_expression_at_all() -> None:
    """القياس الصادق للفجوة: كل قاعدة لسه نص بمصدرها، وصفر تعبيرات."""
    raw = json.loads((DATA / "eg-income-2026.1.8.json").read_text(encoding="utf-8"))
    pack = _pack(raw)
    assert len(rules_without_expression(pack)) == len(raw["rules"])
    assert expression_problems(pack) == []
