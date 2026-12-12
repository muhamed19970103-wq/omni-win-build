"""Income tax figures that rest on Law 151 of 2026, and nothing else.

Only provisions read from the stored text of the law are here: dividend tax
(Article 56 bis), the real estate disposal tax (Article 43), the presumptive
assessment for small businesses (Article 4 of the law) and the bad-debt
exemption limits (Article 28). Rates and limits come from the pack
``eg-income-2026.json``; no number is written in this file. A date before the
law took effect is refused, because the pack carries no sourced rate for it.

The natural-person brackets and the corporate rate are not here: the stored
text of Law 91 of 2005 is the original, which later laws changed. They stay in
the pack's ``unsourced_items`` until the consolidated text is stored.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from omni.fiscal.money import as_decimal
from omni.fiscal.packs import PackError, RulePack, load_pack
from omni.fiscal.settings import MoneySettings

__all__ = [
    "NOT_COMPUTED_AR",
    "IncomeTaxError",
    "bad_debt_check",
    "dividend_tax",
    "exclusions",
    "load_income_pack",
    "presumptive_tax",
    "real_estate_tax",
]

PACK_PATH = Path(__file__).parent / "data" / "eg-income-2026.json"
REVIEW_AR = "تحتاج مراجعة مهني"
ZERO = Decimal("0")
#: النتيجة اللي بتتعرض لما الحالة مستبعدة بنص مخزّن: مش صفر، ومش رقم ضريبة.
NOT_COMPUTED_AR = "مش محسوب — محتاج قرار"


class IncomeTaxError(ValueError):
    """Raised when an income tax figure cannot be produced from sourced rules."""


def load_income_pack(path: str | Path = PACK_PATH) -> RulePack:
    """The validated income pack."""
    return load_pack(path)


def _raw(pack: RulePack | None = None) -> dict[str, Any]:
    """The pack file as it was read.

    The file the caller passed is the file that answers: reading the default path
    here would mix a corrected pack's rates with the shipped file's thresholds, and
    the result would carry the corrected version string over the old numbers.
    """
    if pack is not None and pack.raw:
        return dict(pack.raw)
    parsed: object = json.loads(Path(PACK_PATH).read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise IncomeTaxError(f"{PACK_PATH} does not hold a JSON object")
    return {str(key): value for key, value in parsed.items()}


def _threshold(raw: Mapping[str, Any], kind: str) -> Mapping[str, Any]:
    """One declared threshold by kind, refused by name when the pack has none."""
    for entry in raw.get("thresholds") or ():
        if entry.get("kind") == kind:
            found: Mapping[str, Any] = entry
            return found
    raise IncomeTaxError(f"the pack declares no {kind!r} threshold")


def _amount(value: Any, field: str) -> Decimal:
    number = as_decimal(value, field=field)
    if number < ZERO:
        raise IncomeTaxError(f"{field} is negative")
    return number


def exclusions(pack: RulePack | None = None, *, applies_to: str | None = None) -> dict[str, dict]:
    """The disposal and dividend cases the stored text takes outside the tax.

    Each entry is data in the pack: the kind, the Arabic label, the quoted words
    it rests on, and the source. Nothing here decides whether a case applies; it
    only says which cases the pack knows, so a caller can name one instead of the
    code silently taxing it.
    """
    loaded = pack or load_income_pack()
    found: dict[str, dict] = {}
    for entry in _raw(loaded).get("exclusions") or ():
        if applies_to is not None and entry.get("applies_to") != applies_to:
            continue
        kind = str(entry.get("kind") or "").strip()
        if not kind:
            raise IncomeTaxError("the pack holds an exclusion with no kind")
        found[kind] = dict(entry)
    return found


def _excluded(
    kind: str, base: Decimal, entry: Mapping[str, Any], pack: RulePack, **more: Any
) -> dict[str, Any]:
    """A case the text excludes: no tax figure at all, and the reason named.

    The result carries ``tax: None`` on purpose. A zero would read as «computed,
    and the answer is nothing», while the true answer is «the program cannot
    compute this one; a professional has to decide it».
    """
    return {
        "kind": kind,
        "base": str(base),
        "rate": None,
        "tax": None,
        "status": "not_computed",
        "status_ar": NOT_COMPUTED_AR,
        "exclusion": entry["kind"],
        "exclusion_ar": entry.get("label_ar", ""),
        "exclusion_quoted_ar": entry.get("quoted_ar", ""),
        "source_id": entry.get("source_id"),
        "citation": entry.get("citation", ""),
        "pack": f"{pack.pack_id}@{pack.version}",
        "provisional": False,
        "provisional_label_ar": "",
        "review_note_ar": REVIEW_AR,
        **more,
    }


def _result(
    kind: str, tax: Decimal, base: Decimal, rate: Decimal | None, pack: RulePack, **more: Any
) -> dict[str, Any]:
    source_id = more.pop("source_id")
    return {
        "kind": kind,
        "base": str(base),
        "rate": str(rate) if rate is not None else None,
        "tax": str(tax),
        "status": "computed",
        "status_ar": "محسوب",
        "source_id": source_id,
        "citation": more.pop("citation"),
        "pack": f"{pack.pack_id}@{pack.version}",
        "provisional": False,
        "provisional_label_ar": "",
        "review_note_ar": REVIEW_AR,
        **more,
    }


def dividend_tax(
    amount: Any,
    *,
    day: date,
    listed: bool = False,
    bonus_shares: bool = False,
    recipient: str = "other",
    settings: MoneySettings | None = None,
    pack: RulePack | None = None,
) -> dict[str, Any]:
    """Tax on a dividend of ``amount`` paid on ``day``, no costs deducted.

    Free (bonus) shares are outside the tax. A day before the law took effect
    raises :class:`PackError`, not a guess.

    ``recipient`` names who receives the dividend. Article 56 bis takes a
    dividend a resident company receives from another resident company out of
    the tax, and that case is one of the pack's ``exclusions``; naming it here
    answers «not computed», never a rate on a dividend the law excludes. An
    unknown name is refused with the list of names the pack knows, because a
    misspelt exclusion would otherwise compute tax on an excluded case.
    """
    loaded = pack or load_income_pack()
    base = _amount(amount, "amount")
    known = exclusions(loaded, applies_to="dividend_tax")
    if recipient not in known and recipient not in {"other", "covered"}:
        raise IncomeTaxError(
            f"unknown dividend recipient {recipient!r}; "
            f"known: {', '.join(sorted([*known, 'other']))}"
        )
    if recipient in known:
        return _excluded("dividend", base, known[recipient], loaded, listed=listed)
    rate_entry = loaded.rate_on("dividend_listed" if listed else "dividend_standard", day)
    cfg = settings or MoneySettings()
    if bonus_shares:
        return _result(
            "dividend",
            ZERO,
            base,
            ZERO,
            loaded,
            source_id=rate_entry.source_id,
            citation=rate_entry.citation,
            exempt_ar="الأسهم المجانية مستثناة",
        )
    if recipient == "other":
        # Article 56 bis paragraph 4 as stored names "the non-resident natural
        # person and the resident or non-resident legal person". A resident
        # natural person is not in that list, and "other" is the one name that
        # can be one, so the honest answer is «not computed» with the gap
        # written down — never the standard rate on a reader the text omits.
        return {
            "kind": "dividend",
            "base": str(base),
            "rate": None,
            "tax": None,
            "status": "not_computed",
            "status_ar": NOT_COMPUTED_AR,
            "source_id": "eg-income-tax-law-151-2026",
            "citation": "المادة 56 مكررًا (النص المستبدل) — فقرة من يخضع للضريبة",
            "pack": f"{loaded.pack_id}@{loaded.version}",
            "provisional": False,
            "provisional_label_ar": "",
            "review_note_ar": REVIEW_AR,
            "note_ar": (
                "النص المخزّن لمادة 56 مكررًا بند 4 بيسمّي الشخص الطبيعي غير المقيم "
                "والشخص الاعتباري المقيم أو غير المقيم؛ الشخص الطبيعي المقيم مش في "
                "القايمة، فمفيش نسبة تتحسب عليها."
            ),
        }
    tax = cfg.round(base * rate_entry.rate)
    return _result(
        "dividend",
        tax,
        base,
        rate_entry.rate,
        loaded,
        source_id=rate_entry.source_id,
        citation=rate_entry.citation,
        listed=listed,
    )


def real_estate_tax(
    gross_value: Any,
    *,
    day: date,
    disposal: str = "sale",
    settings: MoneySettings | None = None,
    pack: RulePack | None = None,
) -> dict[str, Any]:
    """Tax on the gross disposal value stated in the contract; no deduction.

    The payment period is the pack's: Article 43 makes the disposer pay within
    sixty days of the disposal, and that number is data, not a constant here.

    ``disposal`` names the kind of disposal. Article 43 and its definition
    paragraph take six of them outside the tax (a forced sale, administrative or
    judicial; expropriation for public benefit or improvement; a donation or gift
    to the government, local administration, public legal persons or public-benefit
    projects; a gift to ascendants, spouses or descendants; real estate contributed
    as an in-kind share of a joint-stock company's capital with the shares locked
    for five years), and each one is an entry in the pack's ``exclusions``. Naming
    one answers «not computed» with the quoted words, never a tax figure; an
    unknown name is refused with the names the pack knows.
    """
    loaded = pack or load_income_pack()
    base = _amount(gross_value, "gross_value")
    known = exclusions(loaded, applies_to="real_estate_tax")
    if disposal not in known and disposal != "sale":
        raise IncomeTaxError(
            f"unknown disposal {disposal!r}; known: {', '.join(sorted([*known, 'sale']))}"
        )
    if disposal in known:
        return _excluded("real_estate", base, known[disposal], loaded)
    rate_entry = loaded.rate_on("real_estate_disposal", day)
    payment = _threshold(_raw(loaded), "real_estate_payment_days")
    tax = (settings or MoneySettings()).round(base * rate_entry.rate)
    return _result(
        "real_estate",
        tax,
        base,
        rate_entry.rate,
        loaded,
        source_id=rate_entry.source_id,
        citation=rate_entry.citation,
        payment_days=int(payment["value"]),
        payment_days_source_id=payment["source_id"],
        payment_days_citation=payment["citation"],
    )


def presumptive_tax(
    turnover: Any,
    *,
    period_start: date,
    period_end: date,
    declared_tax: Any | None = None,
    settings: MoneySettings | None = None,
    pack: RulePack | None = None,
) -> dict[str, Any]:
    """Presumptive assessment for a period in the law's window.

    The result is never below the tax already declared. A turnover of exactly
    1,000,000 falls only under the 0.5% band: the heading of "secondly" says
    "not exceeding one million", but its own top band stops below one million,
    so no band under it covers the edge. The result carries the pack's note on
    that edge. A turnover above 10,000,000 is outside the article.
    """
    loaded = pack or load_income_pack()
    block = _raw(loaded)["presumptive"]
    if period_start < date.fromisoformat(
        block["period_start_min"]
    ) or period_end >= date.fromisoformat(block["period_end_before"]):
        raise IncomeTaxError("the period is outside the window the article covers")
    value = _amount(turnover, "turnover")
    cfg = settings or MoneySettings()
    # The boundary and the ceiling are the pack's numbers, not copies of them.
    one_million = Decimal(str(block["boundary_turnover_egp"]))
    ceiling = max(
        Decimal(str(band["max_inclusive"]))
        if "max_inclusive" in band
        else Decimal(str(band["max_exclusive"]))
        for band in block["turnover_bands"]
    )
    if value > ceiling:
        raise IncomeTaxError(f"turnover above {ceiling} is not covered by the article")
    at_boundary = value == one_million
    tax: Decimal
    band_id: str
    if value >= one_million:
        band = next(
            b
            for b in block["turnover_bands"]
            if value >= Decimal(b["min"])
            and (
                value < Decimal(b["max_exclusive"])
                if "max_exclusive" in b
                else value <= Decimal(b["max_inclusive"])
            )
        )
        tax = cfg.round(value * Decimal(band["rate"]))
        band_id = band["id"]
        rate: Decimal | None = Decimal(band["rate"])
    else:
        band = next(
            b
            for b in block["fixed_bands"]
            if Decimal(b["min"]) <= value < Decimal(b["max_exclusive"])
        )
        tax = Decimal(band["amount"])
        band_id = band["id"]
        rate = None
    floor_note = None
    if declared_tax is not None:
        declared = _amount(declared_tax, "declared_tax")
        if declared > tax:
            tax = declared
            floor_note = "الناتج هو الضريبة المقرّة لأنها أعلى من الربط"
    return _result(
        "presumptive",
        tax,
        value,
        rate,
        loaded,
        source_id=block["source_id"],
        citation=block["citation"],
        band=band_id,
        floor_note_ar=floor_note,
        boundary_note_ar=block["boundary_note_ar"] if at_boundary else None,
    )


def bad_debt_check(
    debts: list[Any],
    *,
    debtors_balance: Any,
    pack: RulePack | None = None,
) -> dict[str, Any]:
    """Which written-off debts fit the no-proceedings exemption.

    Each debt must be at most the single-debt limit, and the exempt total must
    not exceed the share of the debtors' year-end balance. When the total is
    over the cap, none is declared exempt: the text gives no order to pick by.
    """
    loaded = pack or load_income_pack()
    raw = _raw(loaded)
    limit = _threshold(raw, "bad_debt_single_egp")
    single = Decimal(str(limit["value"]))
    cap_limit = _threshold(raw, "bad_debt_total_cap_pct")
    cap_rate = Decimal(str(cap_limit["value"])) / Decimal(100)
    balance = _amount(debtors_balance, "debtors_balance")
    values = [_amount(d, f"debts[{i}]") for i, d in enumerate(debts)]
    small = [v for v in values if v <= single]
    total_small = sum(small, ZERO)
    cap = balance * cap_rate
    within = total_small <= cap
    return {
        "single_limit": str(single),
        "total_cap": str(cap),
        "total_cap_pct": str(Decimal(str(cap_limit["value"]))),
        "total_cap_source_id": cap_limit["source_id"],
        "total_cap_citation": cap_limit["citation"],
        "candidates_total": str(total_small),
        "exempt_from_proceedings": [str(v) for v in small] if within else [],
        "needs_proceedings": [str(v) for v in values if v > single]
        + ([] if within else [str(v) for v in small]),
        "total_within_cap": within,
        "source_id": limit["source_id"],
        "citation": limit["citation"],
        "pack": f"{loaded.pack_id}@{loaded.version}",
        "review_note_ar": REVIEW_AR,
    }


_ = PackError  # re-exported for callers that catch a missing-rate day
