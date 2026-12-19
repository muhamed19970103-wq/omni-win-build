"""نوع المستند المحاسبي — ميزان مراجعة، مصاريف، إيرادات، بنود، فاتورة، عقد، كشف بنك.

`content_kind` بيقول «ده ملف محاسبي ولا هندسي»، وده كافي لترتيب الشاشات. لكن
شغل المكتب نفسه بيحتاج أدق من كده: ميزان المراجعة ليه أدوات (مطابقة أرصدة،
مدين/دائن، بنود غير عادية) مش زي تحليل المصاريف (تجميع بالبند والفترة).

التعرف هنا **من محتوى الملف نفسه**، مش من اسمه: أسماء الأعمدة هي الإشارة
الأولى، والأرقام هي الثانية. النوع بيتقال لما إشارة واضحة تغلب، وإلا
«مش معروف» — مفيش تخمين.

القاعدة الحاكمة: النوع اللي بيتقال لازم يغيّر حاجة (الشيب، والتابات، والأدوات).
نوع بيتقال ومفيش وراه أداة = ادعاء.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Final, Literal

import polars as pl

DocumentKind = Literal[
    "trial_balance",
    "expenses",
    "revenues",
    "line_items",
    "invoice",
    "contract",
    "bank_statement",
    "unknown",
]

#: اسم النوع كما يظهر لمحمد في الشيب.
DOCUMENT_LABELS: Final[dict[DocumentKind, str]] = {
    "trial_balance": "ميزان مراجعة",
    "expenses": "تحليل مصاريف",
    "revenues": "تحليل إيرادات",
    "line_items": "بنود",
    "invoice": "فاتورة أو إقرار",
    "contract": "عقد",
    "bank_statement": "كشف بنك",
    "unknown": "ملف محاسبي",
}

#: كلمات كل نوع في أسماء الأعمدة. الأطول الأول عند المطابقة مش مطلوب هنا لأن
#: المطابقة كلمة-بكلمة، إلا العبارات اللي فيها مسافة.
VOCABULARY: Final[dict[DocumentKind, tuple[str, ...]]] = {
    # ميزان المراجعة: الحساب + مدين + دائن + رصيد (أو أرصدة مدينة/دائنة).
    "trial_balance": (
        "مدين",
        "دائن",
        "رصيد",
        "الرصيد",
        "حساب",
        "الحساب",
        "كود الحساب",
        "رقم الحساب",
        "اسم الحساب",
        "debit",
        "credit",
        "balance",
        "account",
        "account code",
        "trial balance",
    ),
    # المصاريف: بند/نوع المصروف + مبلغ + تاريخ.
    "expenses": (
        "مصروف",
        "مصاريف",
        "بند المصروف",
        "نوع المصروف",
        "expense",
        "expenses",
        "cost",
        "spending",
    ),
    # الإيرادات: مصدر/بند الإيراد + مبلغ.
    "revenues": (
        "إيراد",
        "ايراد",
        "إيرادات",
        "ايرادات",
        "بند الإيراد",
        "مصدر الإيراد",
        "revenue",
        "revenues",
        "income",
        "sales",
    ),
    # البنود: بيان/وصف + كمية + سعر + إجمالي، من غير كلمة فاتورة.
    "line_items": (
        "بيان",
        "البيان",
        "وصف",
        "الوصف",
        "كمية",
        "الكمية",
        "سعر الوحدة",
        "سعر",
        "إجمالي",
        "اجمالي",
        "description",
        "item",
        "qty",
        "quantity",
        "unit price",
        "amount",
    ),
    # الفاتورة/الإقرار: رقم فاتورة أو ضريبة صريحة.
    "invoice": (
        "فاتورة",
        "رقم الفاتورة",
        "إقرار",
        "اقرار",
        "ضريبة",
        "ض.ق.م",
        "vat",
        "tax",
        "invoice",
        "invoice number",
        "tax return",
    ),
    # العقد: أطراف ومدة وتاريخ بداية/نهاية.
    "contract": (
        "عقد",
        "طرف أول",
        "طرف ثاني",
        "مدة",
        "تاريخ البداية",
        "تاريخ النهاية",
        "تجديد",
        "contract",
        "party",
        "term",
        "start date",
        "end date",
        "renewal",
    ),
    # كشف البنك: تاريخ + مدين/دائن + رصيد جاري، أو «حركة».
    "bank_statement": (
        "كشف",
        "حركة",
        "الحركة",
        "رصيد جاري",
        "رصيد افتتاحي",
        "مدين",
        "دائن",
        "bank",
        "statement",
        "balance b/f",
        "running balance",
    ),
}

#: كلمات بتفرّق النوع عن أقرب نوع ليه: ميزان المراجعة وكشف البنك الاتنين فيهم
#: «مدين/دائن/رصيد»، والفرق الحقيقي في «كود/اسم الحساب» مقابل «كشف/حركة».
SIGNATURE: Final[dict[DocumentKind, tuple[str, ...]]] = {
    "trial_balance": ("كود الحساب", "اسم الحساب", "رقم الحساب", "account code", "trial balance"),
    "expenses": ("مصروف", "مصاريف", "expense", "expenses"),
    "revenues": ("إيراد", "ايراد", "إيرادات", "ايرادات", "revenue", "revenues"),
    "line_items": ("بيان", "البيان", "كمية", "الكمية", "qty", "quantity"),
    "invoice": ("فاتورة", "إقرار", "اقرار", "ضريبة", "invoice", "vat"),
    "contract": ("عقد", "طرف", "تجديد", "contract", "renewal"),
    "bank_statement": ("كشف", "حركة", "الحركة", "رصيد جاري", "bank", "statement"),
    "unknown": (),
}

#: كلمات بتقول «مصروف» جوه بنود الملف نفسه، مش في عنوان عمود.
EXPENSE_WORDS: Final = (
    "إيجار",
    "ايجار",
    "رواتب",
    "راتب",
    "أجور",
    "اجور",
    "كهرباء",
    "كهربا",
    "مياه",
    "إنترنت",
    "انترنت",
    "صيانة",
    "وقود",
    "بنزين",
    "مستلزمات",
    "قرطاسية",
    "نظافة",
    "تأمين",
    "تامين",
    "اتصالات",
    "هاتف",
    "سفر",
    "إعلان",
    "اعلان",
    "مصاريف",
    "مصروف",
    "expense",
    "rent",
    "salary",
    "utilities",
)

#: كلمات بتقول «إيراد» جوه بنود الملف.
REVENUE_WORDS: Final = (
    "مبيعات",
    "إيراد",
    "ايراد",
    "إيرادات",
    "ايرادات",
    "خدمات",
    "عميل",
    "عملاء",
    "اشتراك",
    "تصدير",
    "عمولة",
    "عائد",
    "sales",
    "revenue",
    "service",
)

#: أسماء أعمدة المبلغ والبند والتاريخ، للتعرف من المحتوى لما العناوين ما تقولش.
AMOUNT_COLUMNS: Final = ("مبلغ", "المبلغ", "قيمة", "القيمة", "amount", "value", "total")
LABEL_COLUMNS: Final = ("بند", "البند", "بيان", "البيان", "وصف", "الوصف", "تصنيف", "التصنيف")
DATE_COLUMNS: Final = ("تاريخ", "التاريخ", "date")

#: أقل عدد بنود بتقول «مصروف» (أو «إيراد») عشان النوع يتقال من المحتوى.
MIN_CONTENT_HITS: Final = 2

#: وزن كلمة مميزة في الترجيح.
SIGNATURE_WEIGHT: Final = 2

#: أقل نسبة خلايا رقمية عشان الملف يبقى مستند محاسبي مش جدول نص.
MIN_NUMERIC_SHARE: Final = 0.2

#: أقل عدد كلمات نوع لازم تتطابق عشان النوع يتقال.
MIN_HITS: Final = 2

#: لازم النوع يكسب التاني بفارق كده، وإلا «مش معروف».
MIN_LEAD: Final = 1

#: أقصر كلمة تتحسب بعد شيل «ال» (أقصر من كده زي «ال» نفسها).
MIN_BARE_LENGTH: Final = 4

#: عدد الخلايا اللي بتتقري عشان نميّز الأرقام من النص.
CELL_SAMPLE: Final = 200

_NUMBER: Final = re.compile(r"^-?\d{1,3}(?:[,\u066c]?\d{3})*(?:[.\u066b]\d+)?$")


@dataclass(frozen=True)
class DocClassification:
    """نوع المستند، ودرجته، والدليل اللي قال عليه."""

    kind: DocumentKind
    hits: int
    runner_up: int
    evidence: tuple[str, ...]

    @property
    def label(self) -> str:
        """الاسم العربي اللي بيتعرض في الشيب."""
        return DOCUMENT_LABELS[self.kind]

    @property
    def sure(self) -> bool:
        """النوع اتقال بفارق كافي؟ وإلا «مش معروف»."""
        return (
            self.kind != "unknown"
            and self.hits >= MIN_HITS
            and self.hits - self.runner_up >= MIN_LEAD
        )

    def to_dict(self) -> dict[str, Any]:
        """الوصف زي ما بيتسجّل في نتيجة التحميل."""
        return {
            "kind": self.kind,
            "label": self.label,
            "hits": self.hits,
            "runner_up": self.runner_up,
            "sure": self.sure,
            "evidence": list(self.evidence),
        }


def _tokens(name: str) -> list[str]:
    """اسم العمود مقسوم لكلمات، وبالاسم الكامل كمان (للعبارات)."""
    folded = str(name).strip().lower()
    words = [word for word in re.split(r"[^\w\u0600-\u06ff]+", folded) if word]
    # الاسم الكامل بعد شيل «ال» من كل كلمة: «الرصيد الجاري» لازم يطابق «رصيد جاري».
    bare = [
        " ".join(
            word[2:] if word.startswith("ال") and len(word) >= MIN_BARE_LENGTH else word
            for word in words
        )
    ]
    return [folded, *bare, *words]


def _header_hits(columns: list[str], vocabulary: tuple[str, ...]) -> list[str]:
    """أسماء الأعمدة اللي فيها كلمة من كلمات النوع.

    «ال» في أول الكلمة بتتشال في المطابقة: عمود اسمه «المصروف» لازم يطابق
    «مصروف»، وإلا النوع بيضيع بسبب أداة تعريف.
    """
    found: list[str] = []
    for column in columns:
        pieces = _tokens(column)
        bare = {
            piece[2:] if piece.startswith("ال") and len(piece) >= MIN_BARE_LENGTH else piece
            for piece in pieces
        }
        for word in vocabulary:
            if word in pieces or word in bare:
                found.append(str(column))
                break
    return found


def _signature_hit(columns: list[str], kind: DocumentKind) -> bool:
    """العمود فيه كلمة بتفرّق النوع ده عن أقرب نوع ليه."""
    words = SIGNATURE.get(kind, ())
    if not words:
        return False
    return bool(_header_hits(columns, words))


def _column_with(columns: list[str], words: tuple[str, ...]) -> str | None:
    """أول عمود اسمه فيه واحدة من الكلمات."""
    for column in columns:
        folded = str(column).strip().lower()
        if any(word in folded for word in words):
            return column
    return None


def _word_hits(values: list[str], words: tuple[str, ...]) -> int:
    """كم بند فيه كلمة من الكلمات."""
    hits = 0
    for value in values:
        folded = str(value).strip().lower()
        if any(word in folded for word in words):
            hits += 1
    return hits


def _from_content(frame: pl.DataFrame, columns: list[str]) -> DocClassification | None:
    """النوع من محتوى البنود: عمود مبلغ + عمود بند + كلمات مصروف/إيراد.

    عناوين زي «التاريخ · البند · المبلغ · ملاحظات» ما فيهاش كلمة «مصروف»، لكن
    البنود نفسها بتقول «إيجار» و«رواتب» و«كهرباء». من غير القاعدة دي الملف
    أبسط شكل مصاريف بيطلع «ملف محاسبي» والشيب بيكدب على القارئ.
    """
    amount = _column_with(columns, AMOUNT_COLUMNS)
    label = _column_with(columns, LABEL_COLUMNS)
    if amount is None or label is None:
        return None
    labels = frame.get_column(label).drop_nulls().head(CELL_SAMPLE).to_list()
    expenses = _word_hits(labels, EXPENSE_WORDS)
    revenues = _word_hits(labels, REVENUE_WORDS)
    if expenses < MIN_CONTENT_HITS and revenues < MIN_CONTENT_HITS:
        return None
    if expenses == revenues:
        return None
    kind: DocumentKind = "expenses" if expenses > revenues else "revenues"
    winner = max(expenses, revenues)
    return DocClassification(
        kind=kind,
        hits=winner,
        runner_up=min(expenses, revenues),
        evidence=(label, amount),
    )


def _numeric_share(frame: pl.DataFrame) -> float:
    """نسبة الخلايا الرقمية في عيّنة — الملف المحاسبي أرقامه كتير."""
    total = 0
    numeric = 0
    for name in frame.columns:
        column = frame.get_column(name).drop_nulls().head(CELL_SAMPLE)
        for value in column.to_list():
            total += 1
            text = str(value).strip().replace(",", "")
            if isinstance(value, (int, float)) or _NUMBER.match(text):
                numeric += 1
    return numeric / total if total else 0.0


def classify_document(frame: pl.DataFrame | None) -> DocClassification:
    """نوع المستند المحاسبي من أسماء أعمدته ومحتواه.

    «مش معروف» إجابة كاملة: ملف فيه عمودين أرقام مش ميزان مراجعة بالضرورة،
    والنوع الغلط بيودّي المستخدم لأداة مش أداته.
    """
    if frame is None or frame.height == 0 or not frame.columns:
        return DocClassification(kind="unknown", hits=0, runner_up=0, evidence=())
    columns = [str(name) for name in frame.columns]
    scores: dict[DocumentKind, list[str]] = {}
    weights: dict[DocumentKind, int] = {}
    for kind, vocabulary in VOCABULARY.items():
        hits = _header_hits(columns, vocabulary)
        if not hits:
            continue
        scores[kind] = hits
        weights[kind] = len(hits) + (SIGNATURE_WEIGHT if _signature_hit(columns, kind) else 0)
    # كشف البنك بيفرّق عن ميزان المراجعة بعمود «البيان»: الميزان فيه حساب
    # ومدين ودائن ورصيد، والكشف فيه بيان وتاريخ ورصيد جاري.
    if _header_hits(columns, ("بيان",)) and _header_hits(columns, ("رصيد", "balance")):
        return DocClassification(
            kind="bank_statement",
            hits=SIGNATURE_WEIGHT + 1,
            runner_up=0,
            evidence=("بيان", "رصيد"),
        )
    if not scores:
        from_content = _from_content(frame, columns)
        if from_content is not None and _numeric_share(frame) >= MIN_NUMERIC_SHARE:
            return from_content
        return DocClassification(kind="unknown", hits=0, runner_up=0, evidence=())
    ranked = sorted(scores.items(), key=lambda item: weights[item[0]], reverse=True)
    best_kind, best_hits = ranked[0]
    runner_up = weights[ranked[1][0]] if len(ranked) > 1 else 0
    # ملف بلا رقم واحد مش ميزان مراجعة ولا كشف بنك، مهما كانت عناوينه.
    if _numeric_share(frame) < MIN_NUMERIC_SHARE:
        return DocClassification(
            kind="unknown",
            hits=weights[best_kind],
            runner_up=runner_up,
            evidence=tuple(best_hits),
        )
    return DocClassification(
        kind=best_kind,
        hits=weights[best_kind],
        runner_up=runner_up,
        evidence=tuple(best_hits),
    )


def label_for(classification: DocClassification) -> str:
    """نص الشيب: النوع الدقيق لو اتقال، وإلا الاسم العام."""
    return classification.label if classification.sure else DOCUMENT_LABELS["unknown"]
