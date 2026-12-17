"""حاشية المعادلة في HTML باتجاه لغتها، مش LTR مثبّت (DF-138).

الحاشية كانت `<p class="formula-note" dir="ltr">المعادلة: …` — جملة عربية
بتتقرا من الشمال في تقرير عربي.
"""

from __future__ import annotations

import hashlib
import re
from decimal import Decimal
from pathlib import Path

from omni.reporting import engine, html
from omni.reporting.provenance import ProvenanceRef


def _report(tmp_path: Path) -> object:
    source = tmp_path / "source.txt"
    source.write_text("1 gallon (US liquid) = 3.785 412 E-03 m3", encoding="utf-8")
    ref = ProvenanceRef(
        source_id="nist-sp811",
        path=str(source),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
    )
    first = engine.number("أ", "a", lambda: Decimal("1500"), unit="", ref=ref)
    second = engine.number("ب", "b", lambda: Decimal("250.50"), unit="", ref=ref)
    total = engine.formula(
        "الإجمالي", "total", "{أ} + {ب}", dependencies=("أ", "ب"), unit="", ref=ref
    )
    table = engine.table(
        "جدول",
        "table",
        ["المبلغ", "ملاحظة"],
        ["amount", "note"],
        [[first, "بند"], [second, "بند"], [total, "الإجمالي = أ + ب"]],
    )
    return engine.build(
        "تقرير",
        "report",
        profession="accountant",
        sections=[engine.section("قسم", "section", [table])],
        sources={"nist-sp811": {"path": str(source), "sha256": ref.sha256}},
        root=str(tmp_path),
    )


def _notes(page: str) -> list[str]:
    return re.findall(r'<p class="formula-note"[^>]*>', page)


def test_an_arabic_report_writes_a_right_to_left_note(tmp_path: Path) -> None:
    page = html.to_html(_report(tmp_path), lang="ar")
    notes = _notes(page)
    assert notes, "مفيش حاشية معادلة في الملف"
    for note in notes:
        assert 'dir="rtl"' in note, note
        assert 'dir="ltr"' not in note, note


def test_an_english_report_still_writes_a_left_to_right_note(tmp_path: Path) -> None:
    page = html.to_html(_report(tmp_path), lang="en")
    for note in _notes(page):
        assert 'dir="ltr"' in note, note
