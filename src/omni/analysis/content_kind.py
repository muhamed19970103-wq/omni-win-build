"""نوع محتوى الجدول المستورد — والملف هو اللي يحدد الشاشات (DF-1xx).

السؤال اللي الملف بيجاوب عليه قبل أي تاب: ده محتوى **محاسبي** ولا **هندسي/فني**
ولا **نص** بس ولا **نص وأرقام**؟ والإجابة بتتقال لما الإشارات تتفق، وإلا
النوع «مش متأكد» — والتخمين ممنوع.

الإشارات خمسة، وكلها من الجدول نفسه:

1. **أسماء الأعمدة** (صف العناوين) — كلمات المحاسبة والقياس.
2. **نوع كل عمود** من `omni.analysis.profile`: رقم · فلوس · نص · تاريخ · منطقي.
3. **نمط القيم**: وحدات القياس (مم · سم · كجم · م² · بوصة · ±) مقابل مبالغ
   بعشريتين.
4. **شكل الجدول**: كله نص، ولا نص وأرقام مع بعض.
5. **عدد الصفوف والأعمدة** — جدول بعمود واحد مش «تحليل بيانات» بأي نوع.

النتيجة فيها الدرجات والتفسير، مش النوع بس: الشاشة بتعرض «الملف ده: محاسبي»
وعليها ضغطة تفتح الاختيار، فلازم تعرف على إيه بنت.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Any, Final, Literal

import polars as pl

from omni.analysis.profile import DatasetProfile, profile_frame

ContentKind = Literal["accounting", "engineering", "text", "text_numbers", "unsure"]

#: الحد اللي تحته النوع مايتقالش.
MIN_CONFIDENCE: Final = 0.6
#: أقصى فرق مسموح بين النوع الأول والتاني.
MIN_LEAD: Final = 0.2

#: كلمات المحاسبة في أسماء الأعمدة.
ACCOUNTING_HEADERS: Final = (
    "مدين",
    "دائن",
    "رصيد",
    "حساب",
    "قيد",
    "فاتورة",
    "ضريبة",
    "اجمالي",
    "إجمالي",
    "خصم",
    "عميل",
    "مورد",
    "مبلغ",
    "سعر",
    "تكلفة",
    "debit",
    "credit",
    "balance",
    "account",
    "invoice",
    "vat",
    "tax",
    "total",
    "amount",
)

#: كلمات القياس الفني في أسماء الأعمدة.
ENGINEERING_HEADERS: Final = (
    "قطر",
    "سماكة",
    "سمك",
    "طول",
    "عرض",
    "ارتفاع",
    "وزن",
    "كمية",
    "وحدة",
    "مادة",
    "مواصفة",
    "درجة",
    "مقطع",
    "بعد",
    "مساحة",
    "حجم",
    "كثافة",
    "اجهاد",
    "إجهاد",
    "قطر خارجي",
    "diameter",
    "thickness",
    "length",
    "width",
    "weight",
    "quantity",
    "material",
    "grade",
    "spec",
)

#: وحدات القياس اللي بتظهر جوه الخلايا.
UNIT_TOKENS: Final = (
    "مم",
    "سم",
    "م2",
    "م²",
    "م3",
    "م³",
    "كجم",
    "كج",
    "طن",
    "بوصة",
    "لتر",
    "متر",
    "mm",
    "cm",
    "kg",
    "ton",
    "inch",
    "±",
)

#: رمز عملة أو كلمة مبلغ جوه الخلية.
MONEY_TOKENS: Final = ("ج.م", "جنيه", "egp", "usd", "$", "€", "ريال", "درهم")

#: مبلغ بعشريتين — الشكل اللي الفلوس بتتكتب بيه.
_MONEY_NUMBER: Final = re.compile(r"^-?\d{1,3}(?:[,\u066c]?\d{3})*(?:[.\u066b]\d{2})$")
_NUMBER: Final = re.compile(r"^-?\d+(?:[.\u066b]\d+)?$")

#: عدد الخلايا اللي بتتقري عشان نمط القيم — عيّنة الشكل بس، مش الأرقام.
CELL_SAMPLE: Final = 400


@dataclass(frozen=True, slots=True)
class Classification:
    """نوع المحتوى، ودرجته، وإيه اللي بنى عليه."""

    kind: ContentKind
    confidence: float
    scores: dict[str, float] = field(default_factory=dict)
    evidence: tuple[str, ...] = ()
    runner_up: str | None = None

    @property
    def is_sure(self) -> bool:
        """هل النوع اتقال بثقة كافية."""
        return self.kind != "unsure"

    def to_dict(self) -> dict[str, Any]:
        """صيغة جاهزة للعرض والتخزين."""
        return {
            "kind": self.kind,
            "confidence": round(self.confidence, 3),
            "scores": {name: round(value, 3) for name, value in self.scores.items()},
            "evidence": list(self.evidence),
            "runner_up": self.runner_up,
        }


def _text(value: Any) -> str:
    """خلية كنص مطبّع للمقارنة."""
    if value is None:
        return ""
    return " ".join(str(value).split()).strip().lower()


def _cells(frame: pl.DataFrame, limit: int = CELL_SAMPLE) -> list[str]:
    """عيّنة خلايا من الجدول — أول صفوف من كل عمود، مش كل الجدول."""
    values: list[str] = []
    for name in frame.columns:
        column = frame.get_column(name).head(max(1, limit // max(1, frame.width)))
        values.extend(_text(item) for item in column.to_list())
    return [value for value in values if value]


def _header_hits(headers: Iterable[str], vocabulary: Sequence[str]) -> list[str]:
    """أسماء الأعمدة اللي فيها كلمة من القاموس.

    المطابقة على **كلمة كاملة** مش على جزء منها: «المدينة» فيها حروف «مدين»،
    ومطابقة الجزء كانت بتخلي ورقة أسماء ومدن تتصنّف ورقة حسابات. التعريف
    بيتقبل «ال» في الأول، والكلمة المركّبة («قطر خارجي») بتتقبل كجزء.
    """
    hits: list[str] = []
    for header in headers:
        folded = _text(header)
        if not folded:
            continue
        tokens = [token for token in re.split(r"[^\w\u0600-\u06ff]+", folded) if token]
        for word in vocabulary:
            if " " in word:
                matched = word in folded
            else:
                matched = any(token in (word, f"ال{word}") for token in tokens)
            if matched:
                hits.append(str(header))
                break
    return hits


def _unit_cells(cells: Sequence[str]) -> int:
    """عدد الخلايا اللي فيها وحدة قياس."""
    return sum(1 for cell in cells if any(token in cell for token in UNIT_TOKENS))


def _money_cells(cells: Sequence[str]) -> int:
    """عدد الخلايا اللي شكلها مبلغ."""
    found = 0
    for cell in cells:
        plain = cell.replace(" ", "")
        if any(token in plain for token in MONEY_TOKENS) or _MONEY_NUMBER.match(plain):
            found += 1
    return found


def _numeric_cells(cells: Sequence[str]) -> int:
    """عدد الخلايا اللي رقم صافي."""
    return sum(1 for cell in cells if _NUMBER.match(cell.replace(" ", "")))


def _shape_scores(measured: DatasetProfile, cells: Sequence[str]) -> tuple[float, float, str]:
    """درجات «نص» و«نص وأرقام» من شكل الأعمدة والخلايا."""
    text_kinds = [item for item in measured.profiles if item.kind == "text"]
    numeric_kinds = [item for item in measured.profiles if item.kind in {"numeric", "money"}]
    numbers = _numeric_cells(cells)
    if text_kinds and numeric_kinds:
        return 0.0, 2.5, f"نص وأرقام: {len(text_kinds)} نص · {len(numeric_kinds)} رقمي"
    if numeric_kinds:
        # جدول كله أرقام: أقرب لتحليل أرقام محاسبي/فني من كونه نص.
        return 0.0, 0.0, "كل الأعمدة أرقام"
    if numbers:
        # كل الأعمدة نص، بس فيه خلايا أرقام جوّاها: «نص وأرقام» مش «نص».
        return 0.0, 2.5, f"نص فيه أرقام في {numbers} خلية"
    return 3.0, 0.0, "كل الأعمدة نص"


def _score_signals(
    headers: Sequence[str], cells: Sequence[str], measured: DatasetProfile
) -> tuple[dict[str, float], list[str]]:
    """درجة كل نوع من الإشارات، والتفسير المكتوب لكل إشارة اتقاست."""
    scores: dict[str, float] = {
        "accounting": 0.0,
        "engineering": 0.0,
        "text": 0.0,
        "text_numbers": 0.0,
    }
    evidence: list[str] = []

    accounting_headers = _header_hits(headers, ACCOUNTING_HEADERS)
    if accounting_headers:
        scores["accounting"] += min(3.0, float(len(accounting_headers)))
        evidence.append(f"أعمدة محاسبية: {', '.join(accounting_headers[:4])}")

    engineering_headers = _header_hits(headers, ENGINEERING_HEADERS)
    if engineering_headers:
        scores["engineering"] += min(3.0, float(len(engineering_headers)))
        evidence.append(f"أعمدة قياس: {', '.join(engineering_headers[:4])}")

    money_columns = [item.name for item in measured.profiles if item.kind == "money"]
    if money_columns:
        scores["accounting"] += min(2.0, float(len(money_columns)))
        evidence.append(f"أعمدة مبالغ: {', '.join(money_columns[:3])}")

    units = _unit_cells(cells)
    if units:
        scores["engineering"] += min(3.0, units / 2.0)
        evidence.append(f"وحدات قياس في {units} خلية")

    money = _money_cells(cells)
    if money:
        scores["accounting"] += min(2.0, money / 4.0)
        evidence.append(f"مبالغ في {money} خلية")

    text_score, mixed_score, shape_note = _shape_scores(measured, cells)
    scores["text"] += text_score
    scores["text_numbers"] += mixed_score
    evidence.append(shape_note)
    if shape_note == "كل الأعمدة أرقام":
        # أرقام بس مش دليل كافي لنوع: الاتنين ياخدوا نفس الدرجة الضعيفة.
        scores["accounting"] += 1.0
        scores["engineering"] += 1.0
    return scores, evidence


def classify_frame(frame: pl.DataFrame, *, profile: DatasetProfile | None = None) -> Classification:
    """نوع محتوى جدول من إشاراته، مع درجاته وتفسيره."""
    if frame.height == 0 or frame.width == 0:
        return Classification(kind="unsure", confidence=0.0, evidence=("الجدول فاضي",))

    measured = profile or profile_frame(frame)
    cells = _cells(frame)
    scores, evidence = _score_signals(list(frame.columns), cells, measured)

    if measured.columns <= 1:
        evidence.append("عمود واحد: مش جدول تحليل")
        return Classification(
            kind="unsure", confidence=0.0, scores=scores, evidence=tuple(evidence)
        )

    total = sum(scores.values())
    if total <= 0:
        return Classification(
            kind="unsure", confidence=0.0, scores=scores, evidence=tuple(evidence)
        )

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best, best_score = ranked[0]
    runner, runner_score = ranked[1]
    confidence = best_score / total
    lead = (best_score - runner_score) / total
    decided = confidence >= MIN_CONFIDENCE and lead >= MIN_LEAD
    return Classification(
        kind=best if decided else "unsure",  # type: ignore[arg-type]
        confidence=confidence,
        scores=scores,
        evidence=tuple(evidence),
        runner_up=runner if runner_score > 0 else None,
    )
