"""خط التقرير اللي الورق بيطلبه لازم يكون متحطوط مع البرنامج ومتثبّت (DF-130).

`word.ARABIC_FONT` بيطلب «Noto Naskh Arabic»، والخط ده مش على ويندوز أصلًا
ومش كان متحطوط مع البرنامج، فالمستند اللي بيوصل للعميل بيتطبع بخط تاني غير
اللي التقديرات والحسابات اتعملت عليه.
"""

from __future__ import annotations

import hashlib
import struct
import zipfile
from decimal import Decimal
from pathlib import Path

import pytest

from omni.reporting import fonts, statements, word
from omni.reporting.provenance import ProvenanceRef


def _family_names(data: bytes) -> set[str]:
    """أسماء العيلة جوه ملف TTF، من جدول `name` — من غير أي مكتبة خطوط."""
    num_tables = struct.unpack(">H", data[4:6])[0]
    name_offset = name_length = None
    for i in range(num_tables):
        start = 12 + i * 16
        if data[start : start + 4] == b"name":
            name_offset, name_length = struct.unpack(">II", data[start + 8 : start + 16])
    assert name_offset is not None, "ملف الخط مفيهوش جدول name"
    assert name_length is not None, "جدول name مفيهوش طول"
    table = data[name_offset : name_offset + name_length]
    count, string_offset = struct.unpack(">HH", table[2:6])
    names: set[str] = set()
    for i in range(count):
        platform, _encoding, _language, name_id, length, offset = struct.unpack(
            ">HHHHHH", table[6 + i * 12 : 18 + i * 12]
        )
        if name_id not in (1, 4):  # 1 = العيلة، 4 = الاسم الكامل
            continue
        raw = table[string_offset + offset : string_offset + offset + length]
        names.add(raw.decode("utf-16-be" if platform == 3 else "mac_roman", errors="replace"))
    return names


def test_the_font_the_report_asks_for_is_the_font_we_ship() -> None:
    """اسم العيلة في الملف المتحطوط هو نفسه اللي `word.ARABIC_FONT` بيطلبه."""
    files = sorted(fonts.REPORT_FONT_DIR.glob("*.ttf"))
    assert files, f"مفيش خط تقرير متحطوط في {fonts.REPORT_FONT_DIR}"
    families = set()
    for path in files:
        families |= _family_names(path.read_bytes())
    assert word.ARABIC_FONT in families, families


def _table_tags(data: bytes) -> set[str]:
    """أسماء الجداول جوه ملف خط."""
    num_tables = struct.unpack(">H", data[4:6])[0]
    return {data[12 + i * 16 : 16 + i * 16].decode("latin-1") for i in range(num_tables)}


def test_the_shipped_font_is_a_static_build_not_a_variable_one() -> None:
    """الملف الثابت هو اللي بيطلع طبقة نص سليمة.

    أول نسخة كانت مبنية من الملف المتغيّر (لها جدول `fvar`)، ولما اتثبّتت على
    الجهاز طلعت طبقة نص الـPDF بحروف مكرّرة: «شش ركةة النن يل» بدل «شركة
    النيل» — ٥ تستات وقعت في `tests/test_reporting_export_defects.py`، ولما
    اتحطّ الملف الثابت الرسمي عدّت الـ٧٠ كلهم.
    """
    for path in sorted(fonts.REPORT_FONT_DIR.glob("*.ttf")):
        tags = _table_tags(path.read_bytes())
        assert "fvar" not in tags, f"{path.name} ملف متغيّر مش ثابت: {sorted(tags)}"


def test_the_installer_build_carries_the_report_font() -> None:
    """المجلد داخل في بيانات البناء، وإلا النسخة المثبّتة تطلبه ومتلاقيهوش."""
    spec = Path("packaging/omnianalyzer.spec").read_text(encoding="utf-8")
    assert "omni/reporting/fonts" in spec, spec[:0]


def test_the_windows_installer_installs_the_report_font(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """مسار ويندوز: الملف بيتنسخ لمجلد خطوط المستخدم وبيتسجّل، والتكرار آمن."""
    registered: list[str] = []
    monkeypatch.setattr(fonts, "_IS_WINDOWS", True)
    monkeypatch.setattr(fonts, "_user_font_dir", lambda: tmp_path / "fonts")
    monkeypatch.setattr(fonts, "_register", lambda path: registered.append(path.name))
    installed = fonts.ensure_report_fonts()
    target = tmp_path / "fonts" / "NotoNaskhArabic-Regular.ttf"
    assert target.is_file()
    assert target.read_bytes() == (fonts.REPORT_FONT_DIR / target.name).read_bytes()
    assert "NotoNaskhArabic-Regular" in installed
    assert "NotoNaskhArabic-Regular.ttf" in registered
    # تاني مرة: مابيكسرش حاجة وبيعيد التسجيل
    again = fonts.ensure_report_fonts()
    assert "NotoNaskhArabic-Regular" in again


def test_writing_a_word_report_installs_the_font_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`to_docx` بينادي التثبيت قبل ما يكتب المستند، والمستند بيسجّل اسم الخط."""
    calls: list[int] = []
    monkeypatch.setattr(word, "ensure_report_fonts", lambda: calls.append(1) or [])
    source = tmp_path / "tb.xlsx"
    source.write_bytes(b"trial balance source")
    ref = ProvenanceRef(
        source_id="tb",
        path="tb.xlsx",
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        title="ميزان",
    )
    report = statements.trial_balance(
        accounts=[
            statements.AccountLine(
                "1000", "الصندوق", "Cash", Decimal("10.00"), Decimal("0.00"), Decimal("10.00")
            )
        ],
        debit_total=Decimal("10.00"),
        credit_total=Decimal("0.00"),
        balance_total=Decimal("10.00"),
        ref=ref,
        root=tmp_path,
        unbalanced_ar="فرق مفتوح",
    )
    written = word.to_docx(report, tmp_path / "تقرير.docx")
    assert calls, "to_docx مابيناديش تثبيت خط التقرير"
    with zipfile.ZipFile(written) as archive:
        styles = archive.read("word/styles.xml").decode("utf-8")
    assert word.ARABIC_FONT in styles, styles[:200]
