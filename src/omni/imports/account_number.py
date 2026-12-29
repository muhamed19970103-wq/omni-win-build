"""رقم الحساب من ترويسة كشف: قواعد صارمة، وأي شك يعني «مفيش رقم».

الرقم ده بيحدد كشف مين ده، فالرقم اللي بيتقري غلط أسوأ من إنه ما يظهرش (قرار
٢٨ ديسمبر ٢٠٢٦). عشان كده:

١. **الترويسة بس** — اللي قبل أول صف في الجدول. رقم في صف حركة مش رقم الكشف.
٢. **لافتة من قايمة مكتوبة** — مفيش تخمين من شكل الرقم.
٣. **القيمة لازم تكون رقم حساب صحيح الشكل** — IBAN مصري (`EG` + ٢٧) أو أرقام
   بطول معقول (٨ إلى ٢٠ رقم) بفواصل مسموحة.
٤. **أي شك → `None`.** رقمين مختلفين مش «نختار واحد»، هما إشارة إننا مش فاهمين
   الترويسة.

الحالة: متصلّح، **غير متحقّق على كشف حقيقي** — الشجرة مفيهاش ولا كشف PDF حقيقي،
والتستات هنا على نصوص ترويسة مكتوبة. البند `DF-306` بيفضل مفتوح لحد ما عيّنة
حقيقية تجرّبه.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

#: اللافتات اللي بنعرف بيها إن اللي بعدها رقم حساب. مقارنة على النص المنظّف،
#: واللاتيني بحروف صغيرة. مفيش لافتة تانية بتتقبل من غير ما تتضاف هنا بقرار.
LABELS: tuple[str, ...] = (
    "رقم الحساب",
    "رقم الحساب البنكي",
    "رقم حساب",
    "الحساب",
    "account number",
    "account no",
    "account #",
    "acctid",
    "iban",
)

#: علامات بتفصل اللافتة عن القيمة.
_SEPARATORS = ":/·-–—|"

#: IBAN مصري: EG + رقمين تحقّق + ٢٥ حرفًا/رقمًا = ٢٩.
_EGYPTIAN_IBAN = re.compile(r"^EG\d{2}[A-Z0-9]{25}$")

#: رقم حساب بأرقام: ٨ إلى ٢٠ رقمًا بعد شيل الفواصل.
_DIGITS = re.compile(r"^\d{8,20}$")

#: تاريخ مكتوب — شكله ممكن يبان رقمًا بعد شيل الفواصل، وهو مش رقم حساب.
_DATE_SHAPE = re.compile(r"^\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}$")

#: أسماء أعمدة التاريخ والفلوس — بنستخدمها عشان نعرف فين الجدول بيبدأ.
_DATE_HINTS = ("التاريخ", "تاريخ", "date")
_MONEY_HINTS = ("المبلغ", "amount", "مدين", "دائن", "debit", "credit", "الرصيد", "balance")


def _clean(text: str) -> str:
    return " ".join(str(text).replace("\u200f", "").replace("\u200e", "").split())


def looks_like_account(value: str) -> bool:
    """القيمة شكلها رقم حساب؟ (مش «رقم مرجعي» ولا رقم مبلغ)."""
    cleaned = _clean(value)
    if not cleaned:
        return False
    if _DATE_SHAPE.match(cleaned):
        return False
    compact = re.sub(r"[\s-]", "", cleaned).upper()
    if _EGYPTIAN_IBAN.match(compact):
        return True
    return bool(_DIGITS.match(re.sub(r"[\s-]", "", cleaned)))


def _value_after(label_line: str) -> str | None:
    """اللي بعد اللافتة في نفس السطر، أو في السطر اللي بعده لو السطر خلص عندها."""
    lowered = label_line.lower()
    for label in LABELS:
        needle = label.lower()
        at = lowered.find(needle)
        if at < 0:
            continue
        rest = label_line[at + len(needle) :]
        rest = rest.lstrip(" " + _SEPARATORS)
        return rest.strip() or None
    return None


def account_number_in(lines: Sequence[str] | Iterable[str]) -> str | None:
    """رقم الحساب من سطور الترويسة، أو `None` لو مش موجود أو مش واضح.

    السطور اللي بتتبعت لازم تكون الترويسة بس (قبل الجدول) — الفلترة دي مسؤولية
    اللي بينادي، والاختبارات بتغطي الحالتين.
    """
    found: list[str] = []
    pending_label = False
    for raw in lines:
        line = _clean(raw)
        if not line:
            continue
        value = _value_after(line)
        if value is None and pending_label:
            value = line.lstrip(" " + _SEPARATORS).strip()
        pending_label = bool(line) and _value_after(line) is None and any(
            line.lower().rstrip(" " + _SEPARATORS).endswith(label.lower()) for label in LABELS
        )
        if value is None:
            continue
        # القيمة ممكن تكون «12345 — الفرع الرئيسي»؛ بناخد أول توكِن معقول.
        for token in re.split(r"[\s·]+", value):
            candidate = token.strip(_SEPARATORS)
            if looks_like_account(candidate):
                found.append(candidate)
                break
    distinct = {re.sub(r"[\s-]", "", item).upper() for item in found}
    if len(distinct) != 1:
        return None
    return found[0]


def header_lines(page_text: str) -> list[str]:
    """سطور الصفحة قبل أول سطر شكلِه رأس جدول (تاريخ + فلوس).

    بعد أول سطر زي ده الكلام بقى صفوف حركة، ورقم من صف حركة مش رقم الكشف.
    """
    kept: list[str] = []
    for raw in page_text.splitlines():
        line = _clean(raw)
        lowered = line.lower()
        has_date = any(hint.lower() in lowered for hint in _DATE_HINTS)
        has_money = any(hint.lower() in lowered for hint in _MONEY_HINTS)
        if has_date and has_money:
            break
        kept.append(raw)
    return kept
