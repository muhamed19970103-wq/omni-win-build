"""القياس اللي بيقول ليه العربي في الـPDF بيتقرا غلط على ويندوز.

الفشل (رن `50010839419`): خمس تستات بتقرا الـPDF المصدَّر رجوع، والنص بيرجع حروف
مفصولة. السؤال اللي بيفرّق بين الأسباب: هل الخط متضمّن؟ هل فيه `ToUnicode`؟ ونص
الـdocx نفسه سليم ولا لأ؟ `scripts/pdf_text_layer.py` بيجاوب التلاتة، والتستات دي
بتتأكد إنه بيقيس فعلًا — على PDF بنعمله إحنا، من غير ما تحتاج محوّل.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "pdf_text_layer.py"
FONTS = ROOT / "src" / "omni" / "ui" / "fonts"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("pdf_text_layer", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_font_inventory_sees_an_embedded_font_with_a_text_map(tmp_path: Path) -> None:
    """PDF بنكتبه هنا بخط عربي متضمّن: لازم يتشاف متضمّن، وفيه `ToUnicode`."""
    font_path = FONTS / "IBMPlexSansArabic-Regular.ttf"
    assert font_path.is_file(), font_path
    pdfmetrics.registerFont(TTFont("MeasureArabic", str(font_path)))
    target = tmp_path / "measure.pdf"
    drawing = canvas.Canvas(str(target))
    drawing.setFont("MeasureArabic", 14)
    drawing.drawString(40, 700, "الجالون الأمريكي")
    drawing.save()

    module = _load()
    inventory = module.font_inventory(target)
    assert inventory, "the inventory found no font at all"
    assert any(entry["embedded"] for entry in inventory), inventory
    assert any(entry["to_unicode"] for entry in inventory), inventory


def test_the_converter_facts_name_every_candidate() -> None:
    """السكربت بيقول كل اسم بيدوّر بيه المنتج ومسار كل واحد منهم."""
    module = _load()
    facts = module.converter_facts()
    assert set(facts["which"]) == {
        "soffice",
        "soffice.exe",
        "soffice.COM",
        "libreoffice",
        "libreoffice.exe",
    }
    assert facts["platform"]
    assert "chosen" in facts


def test_the_word_it_looks_for_is_the_one_the_tests_assert() -> None:
    """الكلمة اللي بنقيس عليها هي نفسها اللي التستات بتدور عليها."""
    module = _load()
    assert module.WORD == "الجالون"
    assert module.REVERSED == "نولاجلا"


def test_the_acceptance_words_come_out_of_the_docx_text() -> None:
    """شرط القبول: كل كلمة عربية في الـdocx لازم تتلاقى في الـPDF بنفس حروفها."""
    module = _load()
    words = module._arabic_words("البند | القيمة | الجالون الأمريكي | \u20660.003785 m3\u2069")
    assert words[:3] == ["البند", "القيمة", "الجالون"], words
    assert "الأمريكي" in words, words
    assert all(not word.isdigit() for word in words), words
    # التشكيل ما بيكسرش الكلمة
    assert module._arabic_words("مُحَمَّد") == ["محمد"], module._arabic_words("مُحَمَّد")
