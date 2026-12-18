"""One tax case, from the pack to the screen and the printed report.

The tax engine already answered each question on its own: withholding in
:mod:`omni.fiscal.withholding`, dividends and disposals in
:mod:`omni.fiscal.incometax`, brackets in :mod:`omni.fiscal.brackets`, the
invoice rate in the VAT pack, and tax depreciation in
:mod:`omni.fiscal.depreciation`. None of them was reachable from the program:
no screen, no command, no export called any of them (DF-74). This module is the
one door they share.

A case is a named question with the inputs it needs. Asking one produces a
:class:`TaxOutcome`, and that outcome has exactly one of three states:

* ``computed`` — a figure, with the rate, the article, the source and its hash;
* ``provisional`` — a figure whose rate rests on a source that is not an
  official stored text, carrying the words that say so;
* ``not_computed`` — no figure at all, because the stored text excludes the case
  or the program cannot compute it without a decision. The amount is ``None``,
  never zero: a zero would read as «computed, and the answer is nothing».

Nothing here invents a rate, an article or a quotation. Every number and every
sentence about the law comes from a pack file in the tree, and a case the pack
cannot answer raises rather than guesses. No network is used here.
"""

from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

from omni.core.frozen import resource_root
from omni.fiscal import brackets, depreciation, incometax, withholding
from omni.fiscal.money import as_decimal
from omni.fiscal.packs import PackError, RulePack, load_pack
from omni.fiscal.settings import MoneySettings
from omni.format.numbers import number_text
from omni.format.reasons import has_english_sentence

__all__ = [
    "COMPUTED",
    "NOT_COMPUTED",
    "PROVISIONAL",
    "STATUS_AR",
    "CaseInput",
    "Choice",
    "SourceRef",
    "TaxCase",
    "TaxCaseError",
    "TaxOutcome",
    "arabic_input_error",
    "case",
    "cases",
    "compute_case",
    "looks_like_input_error",
    "outcome_from_result",
]

COMPUTED = "computed"
PROVISIONAL = "provisional"
NOT_COMPUTED = "not_computed"

#: The words a reader sees for each state. «مش محسوب — محتاج قرار» is the one
#: that matters: it says the program did not answer, instead of answering zero.
STATUS_AR: dict[str, str] = {
    COMPUTED: "محسوب",
    PROVISIONAL: "محسوب — النسبة مؤقتة غير موثّقة",
    NOT_COMPUTED: "مش محسوب — محتاج قرار",
}

INCOME_PACK = "src/omni/fiscal/data/eg-income-2026.json"
BRACKETS_PACK = "src/omni/fiscal/data/eg-income-91-2005.json"
VAT_PACK = "config/packs/eg-vat-2026.json"
WHT_PACK = "config/packs/eg-wht-2026.json"
ACCOUNTING_PACK = "config/packs/accounting-eg-2026.json"

MONEY = "money"
DAY = "date"
CHOICE = "choice"

#: A short name for each withholding payment type. The pack carries the rate,
#: the article and the long description; these are the labels a picker shows,
#: and a type the pack adds later without a label here still lists by its own
#: ``payment_type`` rather than disappearing.
PAYMENT_LABELS_AR: dict[str, str] = {
    "contracting_and_supplies": "مقاولات وتوريدات",
    "purchases": "مشتريات",
    "services": "خدمات",
    "cooperative_transport_members": "جمعيات تعاونية للنقل بالسيارات",
    "agency_and_brokerage": "وكالة بالعمولة وسمسرة",
    "tobacco_fertilizer_cement_grants": "منح وخصومات شركات الدخان والأسمدة والأسمنت",
    "petroleum_telecom_etc_discounts": "خصومات شركات البترول والاتصالات وغيرها",
    "export_support_fund": "مساندة دعم الصادرات",
}

#: The Article 25 depreciation kinds, by their Arabic names as the pack states
#: them. The rate is the pack's; these labels only say which row of the article.
DEPRECIATION_LABELS_AR: dict[str, str] = {
    "depreciation_buildings_ships_aircraft": "مباني ومنشآت وسفن وطائرات",
    "depreciation_intangibles_including_goodwill": "أصول غير ملموسة (ومنها الشهرة)",
    "depreciation_computers_it_software_storage": "حاسبات ونظم معلومات وبرمجيات",
    "depreciation_other_assets": "باقي الأصول",
}

VAT_LABELS_AR: dict[str, str] = {
    "standard": "النسبة العامة",
    "machinery": "آلات ومعدات",
    "zero_export": "صفر — تصدير",
}


class TaxCaseError(ValueError):
    """Raised when a case cannot be answered from the tree as it stands."""


# --------------------------------------------------------------------------- data


@dataclass(frozen=True)
class Choice:
    """One option of a picker: the key the engine knows and the words a reader sees."""

    key: str
    label_ar: str


@dataclass(frozen=True)
class CaseInput:
    """One thing a case needs before it can answer."""

    key: str
    label_ar: str
    kind: str = MONEY
    choices: tuple[Choice, ...] = ()
    default: str = ""

    def __post_init__(self) -> None:
        """Refuse a kind the screen cannot draw, or a choice with no options."""
        if self.kind not in (MONEY, DAY, CHOICE):
            raise TaxCaseError(f"{self.key}: unknown input kind {self.kind!r}")
        if self.kind == CHOICE and not self.choices:
            raise TaxCaseError(f"{self.key}: a choice input needs at least one option")


@dataclass(frozen=True)
class SourceRef:
    """Where one figure's rate comes from: a file on disk, with its hash."""

    source_id: str
    path: str
    sha256: str
    quote: str = ""
    title_ar: str = ""


@dataclass(frozen=True)
class TaxCase:
    """One named question, the inputs it needs, and where its answer comes from."""

    case_id: str
    title_ar: str
    title_en: str
    group_ar: str
    summary_ar: str
    inputs: tuple[CaseInput, ...]
    pack_path: str


@dataclass(frozen=True)
class TaxOutcome:
    """What one case answered: a figure with its evidence, or a named refusal."""

    case_id: str
    title_ar: str
    status: str
    base: Decimal | None
    rate: Decimal | None
    tax: Decimal | None
    source: SourceRef
    pack: str
    citation: str
    verified: bool
    #: هل الحزمة نفسها راجعها خبير ووقّعها؟ غير «النسبة متحققة من النص» — دي حاجة تانية.
    pack_approved: bool = False
    notes_ar: tuple[str, ...] = ()
    detail: Mapping[str, Any] = field(default_factory=dict)

    @property
    def status_ar(self) -> str:
        """The words for the state, exactly as the screen and the report print them."""
        return STATUS_AR[self.status]

    @property
    def computed(self) -> bool:
        """True only when there is a figure to print."""
        return self.tax is not None

    def row(self) -> dict[str, str]:
        """One row of the results table."""
        return {
            "case": self.title_ar,
            "base": "" if self.base is None else number_text(self.base, "number", places=2),
            "rate": "" if self.rate is None else _percent(self.rate),
            "tax": "" if self.tax is None else number_text(self.tax, "number", places=2),
            "status": self.status_ar,
            "source": self.source.title_ar or self.source.source_id,
        }

    def to_dict(self) -> dict[str, Any]:
        """Canonical, JSON-safe form, for the command line and the tests."""
        return {
            "case_id": self.case_id,
            "title_ar": self.title_ar,
            "status": self.status,
            "status_ar": self.status_ar,
            "base": None if self.base is None else str(self.base),
            "rate": None if self.rate is None else str(self.rate),
            "tax": None if self.tax is None else str(self.tax),
            "citation": self.citation,
            "verified": self.verified,
            "pack_approved": self.pack_approved,
            "pack": self.pack,
            "notes_ar": list(self.notes_ar),
            "source": {
                "source_id": self.source.source_id,
                "path": self.source.path,
                "sha256": self.source.sha256,
                "title_ar": self.source.title_ar,
            },
        }


def _percent(rate: Decimal) -> str:
    """A rate as the reader says it: 0.025 is «2.5%».

    نفس الدالة اللي الورق بيستخدمها (`number_text(kind="percent")`)، عشان
    الشاشة والملف ما يقولوش 2.5% و2.50 % لنفس النسبة.
    """
    return number_text(rate * 100, "percent")


# ------------------------------------------------------------------------- sources


def _root(root: str | Path | None = None) -> Path:
    """The repository root the packs and the stored documents are read from."""
    return Path(root) if root is not None else resource_root()


@lru_cache(maxsize=8)
def _stored_hashes(folder: str) -> tuple[tuple[str, str], ...]:
    """Every stored document's ``(sha256, relative path)``, hashed once per folder."""
    found: list[tuple[str, str]] = []
    base = Path(folder)
    if not base.is_dir():
        return ()
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        found.append((digest, path.relative_to(base).as_posix()))
    return tuple(found)


def source_ref(
    pack_path: str, pack: RulePack, source_id: str, *, root: str | Path | None = None
) -> SourceRef:
    """The stored file behind one pack source, resolved by the hash the pack records.

    A pack may name its document's ``local_file``; when it does not, the file is
    found by matching the recorded SHA-256 against the stored documents, so a
    reference cannot point at a file that is not the one the pack cites. A
    source with no stored copy cites the pack file itself, and the note says so
    rather than pretending the document is in the tree.
    """
    if source_id not in pack.sources:
        raise TaxCaseError(f"pack {pack.pack_id}@{pack.version} cites no source {source_id!r}")
    record = pack.sources[source_id]
    base = _root(root)
    local = record.get("local_file")
    if local and (base / str(local)).is_file():
        return SourceRef(
            source_id=source_id,
            path=str(local),
            sha256=str(record["document_sha256"]),
            quote=str(record.get("citation", "")),
            title_ar=str(record.get("title_ar", "")),
        )
    wanted = str(record["document_sha256"]).lower()
    for digest, relative in _stored_hashes(str(base / "docs" / "sources")):
        if digest == wanted:
            return SourceRef(
                source_id=source_id,
                path=f"docs/sources/{relative}",
                sha256=digest,
                quote=str(record.get("citation", "")),
                title_ar=str(record.get("title_ar", "")),
            )
    pack_file = base / pack_path
    return SourceRef(
        source_id=source_id,
        path=pack_path,
        sha256=hashlib.sha256(pack_file.read_bytes()).hexdigest(),
        quote=f"{record.get('citation', '')} — الحزمة نفسها، المستند مش مخزّن في الشجرة",
        title_ar=str(record.get("title_ar", "")),
    )


# -------------------------------------------------------------------------- cases


def _money(key: str, label: str) -> CaseInput:
    return CaseInput(key=key, label_ar=label, kind=MONEY)


def _day(key: str, label: str) -> CaseInput:
    return CaseInput(key=key, label_ar=label, kind=DAY)


def _choice(
    key: str, label: str, options: Sequence[tuple[str, str]], *, default: str = ""
) -> CaseInput:
    return CaseInput(
        key=key,
        label_ar=label,
        kind=CHOICE,
        choices=tuple(Choice(key=option, label_ar=words) for option, words in options),
        default=default or (options[0][0] if options else ""),
    )


def _withholding_cases(root: Path | None = None) -> tuple[TaxCase, ...]:
    """One case per payment type the shipped pack declares, plus the professions."""
    pack = load_pack((root or _root()) / WHT_PACK)
    found: list[TaxCase] = []
    for entry in pack.raw.get("withholding_rules") or ():
        payment_type = str(entry["payment_type"])
        label = PAYMENT_LABELS_AR.get(payment_type, payment_type)
        found.append(
            TaxCase(
                case_id=f"wht_{payment_type}",
                title_ar=f"خصم وإضافة — {label}",
                title_en=f"Withholding — {payment_type}",
                group_ar="الخصم والإضافة",
                summary_ar="نسبة على المبلغ المدفوع، والحد المقرر في المادة مستبعد.",
                inputs=(_money("amount", "المبلغ المدفوع"), _day("day", "تاريخ الدفع")),
                pack_path=WHT_PACK,
            )
        )
    for entry in pack.raw.get("rates") or ():
        kind = str(entry["kind"])
        if kind != "non_commercial_professions":
            continue
        found.append(
            TaxCase(
                case_id="wht_non_commercial_professions",
                title_ar="خصم وإضافة — مهن غير تجارية",
                title_en="Withholding — non-commercial professions",
                group_ar="الخصم والإضافة",
                summary_ar="نسبة على أتعاب المهن غير التجارية، والحد المقرر في المادة مستبعد.",
                inputs=(_money("amount", "قيمة الأتعاب"), _day("day", "تاريخ الدفع")),
                pack_path=WHT_PACK,
            )
        )
    return tuple(found)


def _income_cases(root: Path | None = None) -> tuple[TaxCase, ...]:
    """Dividends and disposals, with every excluded case the pack declares named."""
    base = root or _root()
    pack = load_pack(base / INCOME_PACK)
    estate = [("sale", "بيع أو تصرف خاضع")]
    estate += [
        (entry["kind"], str(entry["label_ar"]))
        for entry in pack.raw.get("exclusions") or ()
        if entry.get("applies_to") == "real_estate_tax"
    ]
    # The stored text of article 56 bis paragraph 4 names the non-resident
    # natural person and the resident or non-resident legal person. Those are
    # «covered»; «other» is the bucket a resident natural person falls in, and
    # the text does not name them, so it answers «not computed» with the gap.
    dividend = [
        ("covered", "شخص طبيعي غير مقيم أو شخص اعتباري مقيم/غير مقيم (المادة 56 مكررًا)"),
        ("other", "حالة تانية — مش محددة في النص"),
        ("bonus_shares", "أسهم مجانية"),
    ]
    dividend += [
        (entry["kind"], str(entry["label_ar"]))
        for entry in pack.raw.get("exclusions") or ()
        if entry.get("applies_to") == "dividend_tax"
    ]
    return (
        TaxCase(
            case_id="dividend",
            title_ar="ضريبة توزيعات الأرباح",
            title_en="Dividend tax",
            group_ar="ضريبة الدخل",
            summary_ar="نسبة على إجمالي التوزيع دون خصم أي تكاليف (المادة 56 مكررًا).",
            inputs=(
                _money("amount", "قيمة التوزيع"),
                _day("day", "تاريخ التوزيع"),
                _choice(
                    "recipient",
                    "الجهة المستفيدة",
                    dividend,
                    default="other",
                ),
                _choice(
                    "listed",
                    "الأوراق المالية",
                    [("no", "غير مقيدة بالبورصة"), ("yes", "مقيدة بالبورصة المصرية")],
                    default="no",
                ),
            ),
            pack_path=INCOME_PACK,
        ),
        TaxCase(
            case_id="real_estate",
            title_ar="ضريبة التصرف في العقارات",
            title_en="Real estate disposal tax",
            group_ar="ضريبة الدخل",
            summary_ar="نسبة على إجمالي قيمة التصرف في العقد دون تخفيض (المادة 42).",
            inputs=(
                _money("amount", "إجمالي قيمة التصرف"),
                _day("day", "تاريخ التصرف"),
                _choice("disposal", "نوع التصرف", estate, default="sale"),
            ),
            pack_path=INCOME_PACK,
        ),
        TaxCase(
            case_id="presumptive",
            title_ar="الوعاء المقطوع للمنشآت الصغيرة",
            title_en="Presumptive assessment",
            group_ar="ضريبة الدخل",
            summary_ar="ربط بشرائح حجم الأعمال (المادة الرابعة من القانون 151 لسنة 2026).",
            inputs=(
                _money("turnover", "حجم الأعمال"),
                _day("period_start", "بداية الفترة"),
                _day("period_end", "نهاية الفترة"),
            ),
            pack_path=INCOME_PACK,
        ),
    )


def _bracket_cases(root: Path | None = None) -> tuple[TaxCase, ...]:
    """The natural-person table and the corporate rate, each with its own pack."""
    del root  # the brackets pack is read through its own module
    return (
        TaxCase(
            case_id="natural_person",
            title_ar="ضريبة الأشخاص الطبيعيين",
            title_en="Natural person income tax",
            group_ar="ضريبة الدخل",
            summary_ar="جدول المادة 8 على صافي الدخل السنوي بعد تقريبه لأقرب عشرة جنيهات.",
            inputs=(_money("income", "صافي الدخل السنوي"), _day("period_end", "نهاية الفترة")),
            pack_path=BRACKETS_PACK,
        ),
        TaxCase(
            case_id="corporate",
            title_ar="ضريبة أرباح الأشخاص الاعتبارية",
            title_en="Corporate income tax",
            group_ar="ضريبة الدخل",
            summary_ar="نسبة عامة على صافي الربح (المادة 49 من قانون 91 لسنة 2005 كما استُبدلت).",
            inputs=(_money("profit", "صافي الربح"), _day("period_end", "نهاية الفترة")),
            pack_path=BRACKETS_PACK,
        ),
    )


def _vat_case(root: Path | None = None) -> tuple[TaxCase, ...]:
    """The invoice rate from the VAT pack, one case per rate kind."""
    pack = load_pack((root or _root()) / VAT_PACK)
    kinds = sorted({rate.kind for rate in pack.rates})
    return (
        TaxCase(
            case_id="vat_invoice",
            title_ar="ضريبة القيمة المضافة على الفاتورة",
            title_en="VAT on an invoice",
            group_ar="ض.ق.م.",
            summary_ar="نسبة على قيمة الفاتورة، من جدول المادة 3 في الحزمة.",
            inputs=(
                _money("value", "قيمة الفاتورة"),
                _day("day", "تاريخ الفاتورة"),
                _choice(
                    "rate_kind",
                    "نوع السلعة أو الخدمة",
                    [(kind, VAT_LABELS_AR.get(kind, kind)) for kind in kinds],
                    default="standard",
                ),
            ),
            pack_path=VAT_PACK,
        ),
    )


def _depreciation_case(root: Path | None = None) -> tuple[TaxCase, ...]:
    """Tax depreciation by the Article 25 rates, which had no screen (DF-75)."""
    pack = load_pack((root or _root()) / ACCOUNTING_PACK)
    kinds = [
        str(entry["kind"])
        for entry in pack.raw.get("rates") or ()
        if str(entry.get("method")) in ("straight_line_cost", "declining_base")
    ]
    # القايمة لازم تكون كاملة: الحزمة نفسها بتقول إن الأراضي والأعمال الفنية
    # والآثار «مش أصل قابل للإهلاك»، والمحرك بيرد عليهم بـ«مش محسوب» بسبب.
    # من غيرهم كان اختيارهم بيبان قيمة غلط، وهو جواب مقصود.
    for entry in pack.raw.get("non_depreciable") or ():
        kind = str(entry.get("kind") or "")
        if kind and kind not in kinds:
            kinds.append(kind)
    return (
        TaxCase(
            case_id="tax_depreciation",
            title_ar="إهلاك ضريبي — المادة 25",
            title_en="Tax depreciation (Article 25)",
            group_ar="الإهلاك الضريبي",
            summary_ar="نسبة المادة 25 على التكلفة أو القاعدة، من حزمة المحاسبة.",
            inputs=(
                _money("base", "التكلفة أو القاعدة القابلة للإهلاك"),
                _choice(
                    "kind",
                    "نوع الأصل",
                    [(kind, DEPRECIATION_LABELS_AR.get(kind, kind)) for kind in kinds],
                    default=kinds[0] if kinds else "",
                ),
            ),
            pack_path=ACCOUNTING_PACK,
        ),
    )


def cases(root: str | Path | None = None) -> tuple[TaxCase, ...]:
    """Every case the program can answer, in the order a picker shows them."""
    base = Path(root) if root is not None else None
    return (
        *_withholding_cases(base),
        *_income_cases(base),
        *_bracket_cases(base),
        *_vat_case(base),
        *_depreciation_case(base),
    )


def case(case_id: str) -> TaxCase:
    """One case by id, refused by name when it does not exist."""
    every = cases()
    for entry in every:
        if entry.case_id == case_id:
            return entry
    known = ", ".join(item.case_id for item in every)
    raise TaxCaseError(f"unknown tax case {case_id!r}; known cases are: {known}")


# ----------------------------------------------------------------------- computing


#: أسباب رفض المدخل، بالماركر اللي الطبقة بتكتبه وبالجملة اللي الشاشة بتقولها.
_INPUT_ERRORS: tuple[tuple[str, str], ...] = (
    ("is not an ISO date", "التاريخ لازم يكون بصيغة YYYY-MM-DD، زي 2026-12-13."),
    ("is not a number", "المبلغ مش رقم صالح. اكتب رقم زي 10000 أو 10,000.00."),
    ("is empty", "المبلغ فاضي — اكتب رقم."),
    ("is a float", "المبلغ لازم يتكتب نص أو Decimal بالظبط، مش float."),
    ("unknown tax case", "مفيش بند ضريبي بالاسم ده. اعرض البنود بـ`omni tax cases`."),
    ("is not one of", "القيمة دي مش من الاختيارات المتاحة للبند."),
)


def looks_like_input_error(text: str) -> bool:
    """خطأ إدخال ولا رفض من الطبقة؟ الإدخال ليه ماركر معروف أو خانة ناقصة."""
    return bool(re.match(r"the case needs '", text)) or any(
        marker in text for marker, _ in _INPUT_ERRORS
    )


def arabic_input_error(definition: Any, error: Exception) -> str:
    """جملة عربية لخطأ إدخال جاي من الطبقة، من غير نص إنجليزي على الشاشة.

    الأخطاء في الطبقة مكتوبة بالإنجليزي للّوج والتستات، واللي بيقرا الشاشة
    مستخدم عربي. التحويل هنا عند الحدّ، والتفصيل التقني بيتطبع بس لو
    `OMNI_DEBUG` مظبوط.
    """
    text = str(error)
    # رسالة مكتوبة عربي أصلًا هي الأدق، وبترجع زي ما هي.
    if text and not has_english_sentence(text) and any("\u0600" <= c <= "\u06ff" for c in text):
        return text
    if definition is None:
        # البند نفسه مش موجود: مفيش خانات نسمّيها، والرسالة عن الاسم.
        return "مفيش بند ضريبي بالاسم ده. اعرض البنود المتاحة بـ`omni tax cases`."
    match = re.match(r"the case needs '(.+)'", text)
    if match:
        key = match.group(1)
        label = next((spec.label_ar for spec in definition.inputs if spec.key == key), key)
        return f"البند محتاج «{label}» — اكتبها بـ--{key}."
    for marker, sentence in _INPUT_ERRORS:
        if marker in text:
            return sentence
    message = "المدخل مش مقبول، والبرنامج مش عارف يشرحه بالعربي."
    if os.environ.get("OMNI_DEBUG"):
        message += f" ({text})"
    return message


def _need(inputs: Mapping[str, Any], key: str) -> Any:
    """One input, refused by name when it was not given."""
    if key not in inputs or inputs[key] in (None, ""):
        raise TaxCaseError(f"the case needs {key!r}")
    return inputs[key]


def _as_day(inputs: Mapping[str, Any], key: str) -> date:
    """A date input, refused by name when it is not an ISO date."""
    value = _need(inputs, key)
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError as exc:
        raise TaxCaseError(f"{key} is not an ISO date: {value!r}") from exc


#: المبالغ المالية بتقيّد لخانتين عند المدخل (قرار 13 ديسمبر 2026، DEC-02): رقم
#: زي 2,869.497 مش مبلغ بيتدفع، والضريبة عليه بتطلع بفرق قرش عن «الأساس المطبوع ×
#: النسبة». التقريب عند المدخل بيخلي الحساب كله على المبلغ اللي على الورق، فالورق
#: بيثبت نفسه.
MONEY_QUANTUM = Decimal("0.01")


def _amount(inputs: Mapping[str, Any], key: str) -> Decimal:
    """A money input as a Decimal, refused by name when it is not a number.

    The value is rounded to two places here, once, before any arithmetic: every
    later figure is computed from the amount the paper shows, so
    «base × rate = tax» holds for every case instead of for 98% of them.
    """
    value = as_decimal(_need(inputs, key), field=key)
    # المبلغ السالب مش قيمة على ورقة ضريبية: -500 × 14% = -70 كانت بتطلع
    # «محسوب» بثقة. الإشعار الدائن نوع مستند تاني مش فاتورة بإشارة سالبة،
    # فالرفض هنا مقصود ومكتوب، مش صفر مخترع.
    if value < 0:
        raise TaxCaseError(
            f"المبلغ «{key}» بالسالب ({value}) — الإشعار الدائن مستند تاني مش فاتورة بإشارة سالبة"
        )
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def outcome_from_result(
    definition: TaxCase,
    result: Mapping[str, Any],
    *,
    pack_path: str,
    pack: RulePack,
    verified: bool,
    notes_ar: Sequence[str] = (),
    root: str | Path | None = None,
) -> TaxOutcome:
    """Turn one engine result into an outcome, keeping the words the engine wrote.

    A result with no figure is a refusal and stays one: the state comes from the
    engine's own ``status``, so a case the law excludes cannot be reported as a
    computed zero on the way to the screen.
    """
    status = str(result.get("status") or COMPUTED)
    if status not in STATUS_AR:
        # Reading an unknown state as «computed» prints a figure under a heading
        # that says the program computed it, when nothing said it did. The engine
        # wrote a word this build does not know: that is a defect to name.
        raise TaxCaseError(
            f"{definition.case_id}: the engine reported status {status!r}, which this "
            f"build does not know: {', '.join(sorted(STATUS_AR))}"
        )
    provisional = bool(result.get("provisional"))
    if status == COMPUTED and (provisional or not verified):
        status = PROVISIONAL
    tax_raw = result.get("tax")
    base_raw = result.get("base")
    rate_raw = result.get("rate")
    source = source_ref(pack_path, pack, str(result["source_id"]), root=root)
    written = list(notes_ar)
    for key in (
        "note_ar",
        "floor_note_ar",
        "boundary_note_ar",
        "exclusion_ar",
        "exclusion_quoted_ar",
        "article13_note_ar",
        "provisional_reason_ar",
        "rounding_note_ar",
    ):
        text = result.get(key)
        if text:
            written.append(str(text))
    if not verified and status == PROVISIONAL and str(result.get("status")) == COMPUTED:
        written.append("النسبة مش متحققة مقابل النص الرسمي المخزّن، فبتتعرض معلّمة.")
    # صفر كدّاب: 0.01 × 2.5% = 0.00025 جنيه، وبيتطبع «0.00» بحالة «محسوب» كأن
    # الضريبة صفر. الصفر هنا تقريب، ولازم يتقال.
    if (
        status == COMPUTED
        and tax_raw is not None
        and base_raw is not None
        and rate_raw is not None
        and Decimal(str(tax_raw)) == 0
        and Decimal(str(base_raw)) * Decimal(str(rate_raw)) != 0
    ):
        exact = Decimal(str(base_raw)) * Decimal(str(rate_raw))
        written.append(
            f"الضريبة الحسابية {exact} جنيه، وأقل من نصف قرش فبتتطبع 0.00 بعد التقريب — "
            "الخانة دي مش صفر حقيقي."
        )
    return TaxOutcome(
        case_id=definition.case_id,
        title_ar=definition.title_ar,
        status=status,
        base=None if base_raw is None else Decimal(str(base_raw)),
        rate=None if rate_raw is None else Decimal(str(rate_raw)),
        tax=None if tax_raw is None else Decimal(str(tax_raw)),
        source=source,
        pack=f"{pack.pack_id}@{pack.version}",
        citation=str(result.get("citation", "")),
        verified=verified,
        pack_approved=pack.is_approved,
        notes_ar=tuple(written),
        detail=dict(result),
    )


def _refusal(
    definition: TaxCase,
    reason: str,
    *,
    source: SourceRef,
    pack: str,
    reason_en: str = "",
) -> TaxOutcome:
    """An answer the program cannot give, said plainly instead of as a zero."""
    return TaxOutcome(
        case_id=definition.case_id,
        title_ar=definition.title_ar,
        status=NOT_COMPUTED,
        base=None,
        rate=None,
        tax=None,
        source=source,
        pack=pack,
        citation="",
        verified=False,
        notes_ar=(reason,),
        detail={
            "status": NOT_COMPUTED,
            "status_ar": STATUS_AR[NOT_COMPUTED],
            "reason": reason,
            "reason_en": reason_en,
        },
    )


def _article_of(rule: Any) -> str:
    """رقم المادة من الاستشهاد نفسه («Article (70)» ← «70»)."""
    text = str(getattr(rule, "citation", "") or "")
    digits = "".join(character for character in text if character.isdigit())
    return digits or "70"


def _withholding(definition: TaxCase, inputs: Mapping[str, Any], root: Path | None) -> TaxOutcome:
    """One withholding payment type, at or above its article's threshold."""
    pack = load_pack((root or _root()) / WHT_PACK)
    day = _as_day(inputs, "day")
    amount = _amount(inputs, "amount")
    name = definition.case_id.removeprefix("wht_")
    if name == "non_commercial_professions":
        rules = withholding.load_rates(pack.raw.get("rates") or ())
    else:
        rules = withholding.load_rules(pack.raw.get("withholding_rules") or ())
    rule = rules[name]
    due = withholding.compute(amount, rule, on=day)
    # المادة اللي نصها «يزيد عن» بتحتمل قراءتين (على المبلغ كله، ولا على الزيادة
    # بس)، ومحمد لسه ما أكّدش. الرقم المطبَّق بيتعرض باسمه، والفرق مكتوب جنبه في
    # نفس المخرَج — شاشة وتقرير — مش في هامش.
    bases = withholding.both_bases(amount, rule)
    status = COMPUTED if rule.verified else PROVISIONAL
    source = source_ref(WHT_PACK, pack, rule.source_id, root=root)
    notes = [
        withholding.THRESHOLD_NOTE_AR if rule.threshold is not None else "",
        bases.note_ar(_article_of(rule)),
        f"حالة القاعدة: {rule.status_ar}.",
    ]
    if rule.threshold is not None and amount <= rule.threshold:
        # صفر من غير سبب بيبان عطل: القارئ مش عارف إذا الصفر صح ولا البرنامج
        # مالقاش حاجة. الرقمين بيتكتبوا صريحين، والفرق بين «أقل من» و«يساوي»
        # بيقول أي فرع من النص اتطبق.
        below = "أقل من" if amount < rule.threshold else "يساوي"
        notes.append(
            f"المبلغ {number_text(amount, 'money', places=2)} {below} حد المادة "
            f"{number_text(rule.threshold, 'money', places=2)}، والنص بيخصم على "
            f"«كل مبلغ يزيد عن» الحد، فمفيش خصم مستحق."
        )
    if not rule.verified:
        notes.append("النسبة مش متحققة مقابل النص الرسمي المخزّن، فبتتعرض معلّمة.")
    threshold_source = None
    for entry in pack.raw.get("withholding_rules") or ():
        if entry.get("payment_type") == name and entry.get("threshold_citation"):
            threshold_source = str(entry["threshold_citation"])
    if threshold_source:
        notes.append(f"الحد من نص المادة: {threshold_source}")
    detail: dict[str, Any] = {}
    if bases.excess is not None and bases.difference:
        # الرقمين موجودين في التفاصيل، مش في النص بس: أي مخرَج عايز يعرضهم
        # مايحسبهمش تاني، ومايخترعش قراءة تالتة.
        detail["other_reading"] = {
            "basis": "excess",
            "tax": str(bases.excess),
            "difference": str(bases.difference),
            "applied_basis": bases.applied,
        }
    return TaxOutcome(
        case_id=definition.case_id,
        title_ar=definition.title_ar,
        status=status,
        base=amount,
        rate=rule.rate,
        tax=due,
        source=source,
        pack=f"{pack.pack_id}@{pack.version}",
        citation=rule.citation,
        verified=rule.verified,
        pack_approved=pack.is_approved,
        notes_ar=tuple(note for note in notes if note),
        detail={
            "payment_type": rule.payment_type,
            "threshold": None if rule.threshold is None else str(rule.threshold),
            "rule_status_ar": rule.status_ar,
            "status": status,
            **detail,
        },
    )


def _income(definition: TaxCase, inputs: Mapping[str, Any], root: Path | None) -> TaxOutcome:
    """Dividends, disposals and the presumptive assessment."""
    pack = load_pack((root or _root()) / INCOME_PACK)
    if definition.case_id == "dividend":
        recipient = str(inputs.get("recipient") or "other")
        if recipient == "bonus_shares":
            result = incometax.dividend_tax(
                _amount(inputs, "amount"), day=_as_day(inputs, "day"), bonus_shares=True, pack=pack
            )
        else:
            result = incometax.dividend_tax(
                _amount(inputs, "amount"),
                day=_as_day(inputs, "day"),
                listed=str(inputs.get("listed") or "no") == "yes",
                recipient=recipient,
                pack=pack,
            )
    elif definition.case_id == "real_estate":
        result = incometax.real_estate_tax(
            _amount(inputs, "amount"),
            day=_as_day(inputs, "day"),
            disposal=str(inputs.get("disposal") or "sale"),
            pack=pack,
        )
    else:
        result = incometax.presumptive_tax(
            _amount(inputs, "turnover"),
            period_start=_as_day(inputs, "period_start"),
            period_end=_as_day(inputs, "period_end"),
            pack=pack,
        )
    verified = str(result.get("status")) == COMPUTED and not result.get("provisional")
    return outcome_from_result(
        definition, result, pack_path=INCOME_PACK, pack=pack, verified=verified, root=root
    )


def _brackets(definition: TaxCase, inputs: Mapping[str, Any], root: Path | None) -> TaxOutcome:
    """The natural-person table, or the general corporate rate."""
    pack = brackets.load_brackets_pack()
    if definition.case_id == "corporate":
        result = brackets.corporate_tax(
            _amount(inputs, "profit"), period_end=_as_day(inputs, "period_end"), pack=pack
        )
    else:
        result = brackets.natural_person_tax(
            _amount(inputs, "income"), period_end=_as_day(inputs, "period_end"), pack=pack
        )
    return outcome_from_result(
        definition,
        result,
        pack_path=BRACKETS_PACK,
        pack=pack,
        verified=not result.get("provisional"),
        root=root,
    )


def _vat(definition: TaxCase, inputs: Mapping[str, Any], root: str | Path | None) -> TaxOutcome:
    """VAT on an invoice value at the pack's rate for that kind of goods or service."""
    pack = load_pack((_root(root)) / VAT_PACK)
    day = _as_day(inputs, "day")
    value = _amount(inputs, "value")
    kind = str(inputs.get("rate_kind") or "standard")
    entry = pack.rate_on(kind, day)
    settings = MoneySettings()
    tax = settings.round(value * entry.rate)
    result = {
        "kind": "vat_invoice",
        "base": str(value),
        "rate": str(entry.rate),
        "tax": str(tax),
        "status": COMPUTED,
        "source_id": entry.source_id,
        "citation": entry.citation,
        "provisional": False,
        "note_ar": entry.note_ar,
    }
    return outcome_from_result(
        definition, result, pack_path=VAT_PACK, pack=pack, verified=True, root=root
    )


def _tax_depreciation(
    definition: TaxCase, inputs: Mapping[str, Any], root: Path | None
) -> TaxOutcome:
    """One period of tax depreciation, by the Article 25 rate of the chosen kind."""
    pack = load_pack((root or _root()) / ACCOUNTING_PACK)
    kind = str(_need(inputs, "kind"))
    base = _amount(inputs, "base")
    for item in pack.raw.get("non_depreciable") or ():
        if item.get("kind") == kind:
            source, pack_name = _pack_source(ACCOUNTING_PACK, root)
            return _refusal(
                definition,
                f"{item.get('item_ar', kind)} مش أصل قابل للإهلاك بنص المادة 25 بند 4، "
                f"فمفيش إهلاك يتحسب: {item.get('citation', '')}",
                source=source,
                pack=pack_name,
            )
    computed = depreciation.depreciate(kind, base, pack=pack)
    result = {
        "kind": "tax_depreciation",
        "base": str(computed.base),
        "rate": str(computed.rate),
        "tax": str(computed.amount),
        "status": COMPUTED,
        "source_id": computed.source_id,
        "citation": "",
        "provisional": False,
    }
    entry = next((row for row in pack.raw.get("rates") or () if row.get("kind") == kind), {})
    result["citation"] = str(entry.get("citation", ""))
    notes = [str(entry.get("note_ar", ""))] if entry.get("note_ar") else []
    if computed.fully_deducted:
        notes.append("القاعدة خلصت في الفترة دي، فالمبلغ ده آخر إهلاك ليها.")
    if computed.review_note:
        notes.append(computed.review_note)
    return outcome_from_result(
        definition,
        result,
        pack_path=ACCOUNTING_PACK,
        pack=pack,
        verified=bool(computed.verified),
        notes_ar=notes,
        root=root,
    )


def _answer_for(definition: TaxCase) -> Callable[[TaxCase, Mapping[str, Any], Any], TaxOutcome]:
    """The function that answers one case, chosen by the case's id."""
    if definition.case_id.startswith("wht_"):
        return _withholding
    if definition.case_id in ("dividend", "real_estate", "presumptive"):
        return _income
    if definition.case_id in ("natural_person", "corporate"):
        return _brackets
    if definition.case_id == "vat_invoice":
        return _vat
    if definition.case_id == "tax_depreciation":
        return _tax_depreciation
    raise TaxCaseError(f"no answer is wired for case {definition.case_id!r}")


#: The engine's own refusals: a case the stored text does not let the program
#: compute. Each becomes a «not computed» answer carrying the reason, never a zero.
_ENGINE_REFUSALS: tuple[type[Exception], ...] = (
    PackError,
    incometax.IncomeTaxError,
    brackets.BracketsError,
    withholding.WithholdingError,
    depreciation.AccountingPackError,
)


#: نص المحرك الإنجليزي ← الجملة العربية اللي بتوصل للمستخدم. اللي مش هنا
#: بياخد الجملة العامة، ومش بنترجم كلمة بكلمة: بنقول السبب والخطوة اللي بعدها.
_REFUSAL_AR: tuple[tuple[str, str], ...] = (
    (
        "outside the window",
        "الفترة المطلوبة برّه الفترة اللي المادة بتغطيها، فمفيش حساب عليها من غير قرار مراجع.",
    ),
    (
        "not covered by the article",
        "المبلغ أكبر من الحد اللي المادة بتغطيه، فالحالة دي برّه الحساب ده.",
    ),
    (
        # المحرك بيكتب «has no 'real_estate_disposal' rate covering»، فالماركر
        # لازم يكون الجزء اللي مش بيتغير، مش الجملة كاملة.
        "rate covering",
        "الحزمة مفيهاش نسبة سارية في التاريخ اللي اتكتب، فمفيش رقم يتحسب.",
    ),
    (
        "cannot be withheld from",
        "المبلغ سالب، ومينفعش يتخصم منه خصم وإضافة.",
    ),
    (
        "negative",
        "فيه قيمة سالبة في مدخلات البند، والحساب مش بيمشي على سالب.",
    ),
    (
        "is not an ISO date",
        "التاريخ مكتوب بصيغة مش مفهومة. اكتبه سنة-شهر-يوم.",
    ),
)

#: الجملة العربية اللي بتوصل لما السبب مش من الحالات المعروفة.
GENERIC_REFUSAL_AR = (
    "الحزمة المخزّنة مش بتسمح بالحساب ده. السبب التفصيلي مسجّل في الناتج، والقرار لمراجع."
)


def arabic_refusal(text: str) -> str:
    """جملة عربية عن سبب رفض المحرك، من غير ما نص المحرك يطلع للشاشة."""
    # أسماء البنود بين علامتي تنصيص بيتغيّر شكلها مع كل بند، فبتتشال قبل
    # المطابقة عشان الماركر يلاقي مكانه.
    lowered = re.sub(r"'[^']*'", "", (text or "").lower())
    for marker, sentence in _REFUSAL_AR:
        if marker in lowered:
            return sentence
    return GENERIC_REFUSAL_AR


def _pack_source(pack_path: str, root: str | Path | None) -> tuple[SourceRef, str]:
    """A reference to the pack file itself, for an answer that cites no article."""
    base = _root(root)
    pack = load_pack(base / pack_path)
    file_sha = hashlib.sha256((base / pack_path).read_bytes()).hexdigest()
    return (
        SourceRef(
            source_id=pack_path.rsplit("/", 1)[-1],
            path=pack_path,
            sha256=file_sha,
            quote=pack.title_ar,
            title_ar=pack.title_ar,
        ),
        f"{pack.pack_id}@{pack.version}",
    )


def compute_case(
    case_id: str, inputs: Mapping[str, Any], *, root: str | Path | None = None
) -> TaxOutcome:
    """Answer one case, or say in words why it cannot be answered.

    A refusal the engine raises is not turned into a number and not turned into
    zero: it becomes a ``not_computed`` outcome carrying the engine's own reason,
    because the reader has to see that the program stopped rather than answered.
    A missing input or an unknown case is a caller's mistake and raises, so a
    screen cannot quietly ask half a question.
    """
    definition = case(case_id)
    # الاختيارات المعلنة هي العقد: قيمة برّاها خطأ إدخال، مش قرار قانون.
    for spec in definition.inputs:
        if spec.kind == CHOICE and spec.key in inputs and inputs[spec.key] not in (None, ""):
            known = [choice.key for choice in spec.choices]
            if str(inputs[spec.key]) not in known:
                raise TaxCaseError(f"{spec.key} is not one of the known values: {', '.join(known)}")
    answer = _answer_for(definition)
    try:
        return answer(definition, inputs, Path(root) if root is not None else None)
    except TaxCaseError:
        raise
    except _ENGINE_REFUSALS as error:
        source, pack = _pack_source(definition.pack_path, root)
        # DF-15: السبب اللي على الشاشة عربي. نص المحرك (إنجليزي) بيفضل في
        # `detail` بتاع الناتج، عشان اللي بيقرا اللوج يشوفه واللي بيقرا الشاشة يفهم.
        return _refusal(
            definition,
            arabic_refusal(str(error)),
            source=source,
            pack=pack,
            reason_en=str(error),
        )
