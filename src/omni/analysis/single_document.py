"""المستند المفرد: شيك أو إذن صرف أو إيصال — سطر واحد في الجدول.

المستندات دي بتوصل من المكتب كسطر واحد (أو ملف صغير فيه سطر واحد)، وسؤالها
مختلف عن الجداول: **مين الطرف، وبكام، وامتى، وإيه نوعه**.

النوع بيتقال من **نص المستند نفسه** (شيك/إذن صرف/إيصال/تحويل) لما الكلمة تكون
موجودة، وإلا «مستند مفرد» من غير تخمين. مفيش نوع بيتقال من غير كلمة في الملف.

كل رقم محسوب من نفس السطر: مفيش رقم بيتكتب بإيد.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final

import polars as pl

from omni.analysis.contract_table import _as_date, _blank
from omni.analysis.roles import assign_roles
from omni.analysis.trial_balance import parse_amount
from omni.format.numbers import number_text

#: أقصى عدد صفوف يعتبر «مستند واحد»: سطر البيانات، وممكن صف عنوان فوقه أو تحته.
MAX_DOCUMENT_ROWS: Final = 3

#: كلمات النوع، الأطول الأول عشان «إذن صرف» تغلب «صرف».
KIND_WORDS: Final[tuple[tuple[str, tuple[str, ...]], ...]] = (
    ("شيك", ("شيك", "cheque", "check")),
    ("إذن صرف", ("إذن صرف", "اذن صرف", "payment voucher", "voucher")),
    ("إيصال", ("إيصال", "ايصال", "receipt")),
    ("تحويل", ("تحويل", "transfer")),
)

ROLE_NAMES: Final[dict[str, tuple[str, ...]]] = {
    "number": ("رقم", "الرقم", "رقم المستند", "رقم الشيك", "number", "no", "reference"),
    "date": ("التاريخ", "تاريخ", "date"),
    "amount": ("المبلغ", "القيمة", "amount", "value"),
    "party": ("الطرف", "الاسم", "المستفيد", "اسم المستفيد", "party", "payee", "beneficiary"),
    "text": ("البيان", "الوصف", "التفاصيل", "description", "details", "narration"),
}


@dataclass
class SingleDocumentReport:
    """مستند مفرد: نوعه، ورقمه، وتاريخه، ومبلغه، وطرفه."""

    rows: int
    columns: tuple[str, ...]
    roles: dict[str, str]
    kind: str = "مستند مفرد"
    number: str = ""
    when: str = ""
    amount: float | None = None
    party: str = ""
    notes: tuple[str, ...] = ()

    @property
    def usable(self) -> bool:
        """مستند بسطر واحد فيه مبلغ؟ من غير كده مش مستند مفرد.

        الملف ممكن يكون فيه صف عنوان فوق البيانات (٢–٣ صفوف)، فالمستند لسه
        واحد: السطر اللي فيه المبلغ هو المستند.
        """
        return 1 <= self.rows <= MAX_DOCUMENT_ROWS and self.amount is not None

    def headline(self) -> str:
        """سطر الحصيلة: النوع، والمبلغ، والتاريخ، والطرف."""
        if not self.usable:
            return "مش مستند مفرد: مفيش سطر واحد بمبلغ."
        parts = [self.kind, number_text(self.amount or 0.0, "money")]
        if self.when:
            parts.append(self.when)
        if self.party:
            parts.append(self.party)
        return " · ".join(parts) + "."

    def matching_sentence(self) -> str:
        """سطر الناقص: رقم المستند والتاريخ والطرف."""
        missing = []
        if not self.number:
            missing.append("رقم المستند")
        if not self.when:
            missing.append("التاريخ")
        if not self.party:
            missing.append("الطرف")
        if not missing:
            return "المستند فيه رقمه وتاريخه وطرفه."
        return "ناقص: " + " · ".join(missing) + "."

    def details(self) -> tuple[str, ...]:
        """سطور التفاصيل: رقم المستند ونصه."""
        lines = []
        if self.number:
            lines.append(f"رقم المستند: {self.number}.")
        lines.extend(self.notes)
        return tuple(lines)

    def to_dict(self) -> dict[str, Any]:
        """الوصف كامل للأرشفة والتستات."""
        return {
            "usable": self.usable,
            "rows": self.rows,
            "kind": self.kind,
            "number": self.number,
            "when": self.when,
            "amount": None if self.amount is None else round(self.amount, 2),
            "party": self.party,
        }


def _kind_from_text(*texts: str) -> str:
    """نوع المستند من كلامه: أول كلمة معروفة تغلب، وإلا «مستند مفرد»."""
    haystack = " ".join(text for text in texts if text).lower()
    for label, words in KIND_WORDS:
        if any(word.lower() in haystack for word in words):
            return label
    return "مستند مفرد"


def analyse_single_document(frame: pl.DataFrame | None) -> SingleDocumentReport:
    """اقرا المستند المفرد: سطر واحد، بمبلغه وتاريخه وطرفه ونوعه."""
    if frame is None or frame.height != 1:
        return SingleDocumentReport(rows=0 if frame is None else frame.height, columns=(), roles={})
    columns = tuple(str(column) for column in frame.columns)
    roles = assign_roles(list(columns), ROLE_NAMES)
    row = next(frame.iter_rows(named=True))
    amount = parse_amount(row.get(roles["amount"])) if "amount" in roles else None
    report = SingleDocumentReport(rows=1, columns=columns, roles=dict(roles), amount=amount)
    if "number" in roles and not _blank(row.get(roles["number"])):
        report.number = str(row[roles["number"]]).strip()
    if "date" in roles:
        when = _as_date(row.get(roles["date"]))
        report.when = when.isoformat() if when is not None else ""
    if "party" in roles and not _blank(row.get(roles["party"])):
        report.party = str(row[roles["party"]]).strip()
    text = ""
    if "text" in roles and not _blank(row.get(roles["text"])):
        text = str(row[roles["text"]]).strip()
        report.notes = (f"نص المستند: {text}",)
    report.kind = _kind_from_text(text, report.party, *[str(column) for column in columns])
    return report
