"""الأرقام الحرجة في سجلات التوقيع بتتولد من الحزم، مش مكتوبة بإيد.

سجلات `docs/signoff/tax-*.md` فيها نِسَب وحدود كنص. العدسة راجعتهم على الحزم
ولقت صفر انحراف، بس ده مش محروس: حد يعدّل نسبة في الحزمة والسجل يفضل زي ما
هو، والصفحة تفضل تقرا «موقّعة» وهي بتقول رقم مش موجود في الشجرة.

الملف ده بيطلّع، لكل سجل، جدول بالنسب والحدود المالية المقروءة من حزمته،
وبيكتبه جوه السجل بين علامتين. تست `tests/test_fiscal_signoff_records.py`
بيعيد حساب الجدول من الحزمة ويحمرّ لو السجل اختلف.

الأرقام اللي مش في الجدول (جداول الشرائح، شرائح المبيعات، المدد بالأيام) نص
وصفي مش محروس برقم، ومكتوب كده في السجل نفسه.

الأمر:
    python scripts/signoff_numbers.py            # اطبع الجداول
    python scripts/signoff_numbers.py --write    # حدّث الجداول في السجلات
    python scripts/signoff_numbers.py --check    # اختبار الحرس
"""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SIGNOFF = ROOT / "docs" / "signoff"
BEGIN = "<!-- signoff-numbers:start -->"
END = "<!-- signoff-numbers:end -->"

#: (معرّف السجل، ملف الحزمة) — نفس القايمة اللي في تست السجلات.
PACKS: tuple[tuple[str, str], ...] = (
    ("tax-eg-accounting", "config/packs/accounting-eg-2026.json"),
    ("tax-eg-income", "src/omni/fiscal/data/eg-income-2026.json"),
    ("tax-eg-income-91", "src/omni/fiscal/data/eg-income-91-2005.json"),
    ("tax-eg-vat", "config/packs/eg-vat-2026.json"),
    ("tax-eg-wht", "config/packs/eg-wht-2026.json"),
)


#: سطور بتنزل في جدول سجل معيّن ومش جاية من رقم في الحزمة، لكنها جزء من نفس
#: الحقيقة: رقم موجود في نص القاعدة ومحروس سلوكيًا مش بمقارنة نص.
NOTES: dict[str, str] = {
    "tax-eg-wht": (
        "حد الـ300 موجود في **نص القاعدة** (`eg-wht-commercial-ceiling`) مش حقل مهيكل، "
        "ومحروس سلوكيًا مش بمقارنة رقم: "
        "`test_the_services_threshold_is_an_exclusion_and_not_a_computation` (300 → صفر · 300.01 → 9.00) و"
        "`test_the_professions_threshold_is_the_same_rule_at_one_hundred` (100 → صفر · 100.01 → 5.00). "
        "أي تغيير في الرقم لازم يكسر واحد منهم."
    ),
}


def _decimal(value: Any) -> Decimal:
    """رقم الحزمة كنص عشري، بلا تقريب وبلا float."""
    return Decimal(str(value))


def _percent(value: Any) -> str:
    """نسبة الحزمة (`0.14`) كما بتتقرا في السجل (`14%`)."""
    rate = _decimal(value)
    shown = rate * 100 if abs(rate) <= 1 else rate
    text = format(shown.normalize(), "f")
    return f"{text}%"


def _money(value: Any) -> str:
    """مبلغ بفواصل الآلاف زي ما بيتكتب في السجل."""
    amount = _decimal(value)
    if amount == amount.to_integral_value():
        return f"{int(amount):,}"
    return f"{amount:,}"


def guarded_numbers(pack: dict[str, Any]) -> list[tuple[str, str]]:
    """(البند، الرقم) لكل رقم حرج في الحزمة: كل نسبة، وكل حد بالجنيه، وكل سقف."""
    rows: list[tuple[str, str]] = []
    for rate in pack.get("rates", ()):
        window = f"{rate.get('from') or '—'} ← {rate.get('to') or '—'}"
        rows.append((f"النسبة: {rate['kind']} ({window})", _percent(rate["rate"])))
        if rate.get("threshold") is not None:
            rows.append((f"حد النسبة: {rate['kind']}", _money(rate["threshold"])))
    for ceiling in pack.get("ceilings", ()):
        rows.append((f"سقف النسبة: {ceiling['kind']}", _percent(ceiling["max_rate"])))
    for threshold in pack.get("thresholds", ()):
        if not str(threshold["kind"]).endswith("_egp"):
            continue  # المدد بالأيام والأشهر مش مبالغ، وبتتقرا في نص السجل
        rows.append((f"الحد المالي: {threshold['kind']}", _money(threshold["value"])))
    return rows


def block(pack_path: Path, record_id: str = "") -> str:
    """البلوك اللي بيتكتب في السجل، بين العلامتين."""
    pack = json.loads(pack_path.read_text(encoding="utf-8"))
    rows = guarded_numbers(pack)
    lines = [
        BEGIN,
        "**الأرقام الحرجة** — مولّدة من `scripts/signoff_numbers.py` من الحزمة، "
        "وتست `tests/test_fiscal_signoff_records.py` بيعيد حسابها ويفشل لو اختلفت:",
        "",
        "| البند | الرقم |",
        "| --- | --- |",
    ]
    lines.extend(f"| {item} | {number} |" for item, number in rows)
    note = NOTES.get(record_id)
    if note:
        lines += ["", note]
    lines.extend(
        [
            "",
            f"عدد الأرقام المحروسة هنا: **{len(rows)}**.",
            "الباقي في السجل (جداول الشرائح، شرائح المبيعات، المدد بالأيام) نص "
            "وصفي مقروء من الحزمة، ومش محروس برقم في التست.",
            END,
        ]
    )
    return "\n".join(lines)


def write() -> int:
    """حدّث البلوك في كل سجل؛ السجل اللي مالهوش علامات بيترفض."""
    written = 0
    for record_id, pack_file in PACKS:
        record = SIGNOFF / f"{record_id}.md"
        text = record.read_text(encoding="utf-8")
        if BEGIN not in text or END not in text:
            raise SystemExit(f"{record.name}: no {BEGIN} … {END} block to update")
        head, _, rest = text.partition(BEGIN)
        _, _, tail = rest.partition(END)
        updated = head + block(ROOT / pack_file, record_id) + tail
        if updated != text:
            record.write_text(updated, encoding="utf-8")
            written += 1
    return written


def check() -> int:
    """حرس: كل سجل لازم يحمل البلوك اللي الحزمة بتطلّعه النهاردة."""
    stale: list[str] = []
    for record_id, pack_file in PACKS:
        text = (SIGNOFF / f"{record_id}.md").read_text(encoding="utf-8")
        if block(ROOT / pack_file, record_id) not in text:
            stale.append(record_id)
    if stale:
        print(f"stale sign-off numbers: {', '.join(stale)}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="update the block in every record")
    group.add_argument("--check", action="store_true", help="fail if a record is stale")
    arguments = parser.parse_args(argv)
    if arguments.write:
        print(f"updated {write()} record(s)")
        return 0
    if arguments.check:
        return check()
    for record_id, pack_file in PACKS:
        print(f"===== {record_id} ({pack_file})")
        print(block(ROOT / pack_file, record_id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
