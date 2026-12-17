"""التقرير المحفوظ بيرجع بكل حاجة: التحذير وفاصل الصفحة (DF-133).

`to_dict` كان بيحفظ `approval_flag` و`break_before`، و`load_report` كان بيبني
`Section` و`Report` من غيرهم — فالتقرير اللي بيترجع بعد شهور بيطلع أرقامه بلا
تحذير «غير معتمدة»، وكشف كل عميل مابيبدأش صفحة.
"""

from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from omni.reporting import engine, html
from omni.reporting.project_report import load_report
from omni.reporting.provenance import ProvenanceRef


def _report(tmp_path: Path) -> engine.Report:  # type: ignore[valid-type]
    source = tmp_path / "source.txt"
    source.write_text("1 gallon (US liquid) = 3.785 412 E-03 m3", encoding="utf-8")
    ref = ProvenanceRef(
        source_id="nist-sp811",
        path=str(source),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        page=62,
    )
    cell = engine.number("مبلغ", "amount", lambda: Decimal("1500.00"), unit="", ref=ref, places=2)
    table = engine.table("جدول", "table", ["المبلغ"], ["amount"], [[cell]])
    first = engine.section("العميل الأول", "first customer", [table], break_before=True)
    second = engine.section("العميل التاني", "second customer", [table])
    return engine.build(
        "كشف حساب",
        "statement",
        profession="accountant",
        sections=[first, second],
        sources={"nist-sp811": {"path": str(source), "sha256": ref.sha256, "page": 62}},
        root=str(tmp_path),
        client_ar="شركة النور للتجارة",
        stamp="2026-12-11",
        unreviewed_packs=("حزمة القواعد المصرية 2026",),
    )


def _saved(tmp_path: Path) -> Path:
    report = _report(tmp_path)
    path = tmp_path / "report.json"
    path.write_text(json.dumps(report.to_dict(), ensure_ascii=False), encoding="utf-8")
    return path


def test_a_saved_report_comes_back_with_its_approval_warning(tmp_path: Path) -> None:
    loaded = load_report(_saved(tmp_path))
    assert loaded.approval_flag, "التقرير رجع بلا تحذير الاعتماد"
    assert loaded.approval_flag == _report(tmp_path).approval_flag
    assert "غير معتمد" in loaded.approval_flag


def test_a_saved_report_comes_back_with_its_page_breaks(tmp_path: Path) -> None:
    loaded = load_report(_saved(tmp_path))
    assert [section.break_before for section in loaded.sections] == [True, False]


def test_the_warning_is_on_the_page_after_the_round_trip(tmp_path: Path) -> None:
    loaded = load_report(_saved(tmp_path))
    page = html.to_html(loaded, lang="ar")
    assert "غير معتمد" in page, page[:400]
