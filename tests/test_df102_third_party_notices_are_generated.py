"""DF-101 + DF-102: نصوص تراخيص الحزم بتشحن، ومولّدة مش مكتوبة بإيد.

البرنامج بيشحن عشرات الحزم تحت Apache/BSD/MIT/LGPL، وكل واحدة بتطلب إن نص
ترخيصها يوصل للمستخدم. الملف اللي بيشحن لازم يكون ناتج السكربت بالحرف — أي
تعديل بإيد بيتكشف — ولازم يكون جوه الحزمة اللي بتتبني، مش في الريبو بس.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import gen_third_party_notices as notices  # noqa: E402


def test_the_shipped_file_is_exactly_what_the_script_generates() -> None:
    committed = notices.OUT.read_text(encoding="utf-8")
    assert committed == notices.build(), (
        "ملف الإشعارات مش مطابق للمولّد — شغّل scripts/gen_third_party_notices.py --write"
    )


def test_every_package_in_the_build_set_has_a_section() -> None:
    committed = notices.OUT.read_text(encoding="utf-8")
    missing = [
        f"{name}=={version}"
        for name, version in notices.pins()
        if f"{name}=={version}" not in committed
    ]
    assert not missing, f"حزم في مجموعة البناء ومش في الإشعارات: {missing}"


def test_the_lgpl_texts_are_shipped_in_full() -> None:
    committed = notices.OUT.read_text(encoding="utf-8")
    assert "GNU LESSER GENERAL PUBLIC LICENSE" in committed
    assert "Version 3, 29 June 2007" in committed
    assert "GNU GENERAL PUBLIC LICENSE" in committed
    # نص الـLGPL كامل، مش سطر إشارة: آخر سطر في الترخيص لازم يكون موجود.
    assert "END OF TERMS AND CONDITIONS" in committed


def test_the_notice_says_how_qt_can_be_replaced() -> None:
    header = notices.HEADER
    assert "تقدر تستبدل" in header, "الإشعار مش بيقول لمحمد إزاي يستبدل Qt"
    assert "PySide6" in header
    assert "LGPL" in header
    assert "python-bidi" in header, "LGPL التانية (python-bidi) مش مذكورة"


def test_the_file_is_part_of_the_build() -> None:
    spec = (ROOT / "packaging" / "omnianalyzer.spec").read_text(encoding="utf-8")
    assert "THIRD-PARTY-NOTICES.txt" in spec, "الملف مش داخل الحزمة اللي بتتبني"
