"""خط التقرير اللي الورق بيطلبه لازم يكون متحطوط مع البرنامج ومتثبّت (DF-130).

التقرير بيطلب «Noto Naskh Arabic»، والخط ده مش على ويندوز أصلًا ومش كان
متحطوط مع البرنامج، فالمستند اللي بيوصل للعميل بيتطبع بخط تاني غير اللي
التقديرات اتحسبت عليه.
"""

from __future__ import annotations

import hashlib
import struct
import zipfile
from decimal import Decimal
from pathlib import Path

from omni.reporting import report_font, statements, word
from omni.reporting.provenance import ProvenanceRef


def _family_names(data: bytes) -> set[str]:
    """أسماء العيلة جوه ملف TTF، من جدول `name` — من غير أي مكتبة خطوط."""
    num_tables = struct.unpack(">H", data[4:6])[0]
    name_offset = name_length = None
    for i in range(num_tables):
        start = 12 + i * 16
        tag = data[start : start + 4]
        if tag == b"name":
            name_offset, name_length = struct.unpack(">II", data[start + 8 : start + 16])
    assert name_offset is not None, "ملف الخط مفيهوش جدول name"
    assert name_length is not None, "جدول name مفيهوش طول"
    table = data[name_offset : name_offset + name_length]
    count, string_offset = struct.unpack(">HH", table[2:6])
    names: set[str] = set()
    for i in range(count):
        record = table[6 + i * 12 : 18 + i * 12]
        platform, _encoding, _language, name_id, length, offset = struct.unpack(">HHHHHH", record)
        if name_id not in (1, 4):  # 1 = العيلة، 4 = الاسم الكامل
            continue
        raw = table[string_offset + offset : string_offset + offset + length]
        names.add(raw.decode("utf-16-be" if platform == 3 else "mac_roman", errors="replace"))
    return names


def test_the_font_the_report_asks_for_is_the_font_we_ship() -> None:
    """الاسم في `word.ARABIC_FONT` هو نفسه اسم العيلة في الملف المتحطوط."""
    path = report_font.bundled_font()
    assert path.is_file(), f"الخط مش متحطوط: {path}"
    assert word.ARABIC_FONT in _family_names(path.read_bytes()), word.ARABIC_FONT


def test_the_installer_build_carries_the_report_font() -> None:
    """الملف داخل في قائمة بيانات البناء، وإلا النسخة المثبتة تطلبه ومتلاقيهوش."""
    spec = Path("packaging/omnianalyzer.spec").read_text(encoding="utf-8")
    assert "omni/reporting/fonts" in spec, spec[:0]


def test_installing_the_font_copies_it_and_can_run_twice(tmp_path: Path) -> None:
    """التثبيت بينسخ الملف فعلًا، وتكراره مابيكسرش حاجة."""
    first = report_font.install_report_font(tmp_path)
    assert first.is_file()
    assert first.read_bytes() == report_font.bundled_font().read_bytes()
    again = report_font.install_report_font(tmp_path)
    assert again == first
    assert again.is_file()


def test_a_report_says_the_font_it_asked_for(tmp_path: Path, monkeypatch) -> None:
    """المستند نفسه بيسجّل اسم الخط، فلو اتغيّر الاسم في الكود التست ده يقع."""
    # التست ميكتبش في مجلد خطوط الجهاز الحقيقي: التثبيت هنا في مجلد مؤقت.
    monkeypatch.setattr(report_font, "_user_font_dir", lambda: tmp_path / "fonts")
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
    with zipfile.ZipFile(written) as archive:
        document_xml = archive.read("word/styles.xml").decode("utf-8")
    assert word.ARABIC_FONT in document_xml, document_xml[:200]
