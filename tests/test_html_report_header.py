"""ترويسة تقرير HTML: اسم العميل والتاريخ (DF-128).

التقرير اللي بيتبعت للعميل لازم يقول تبع مين وامتى — الوورد كان بيقول، وHTML
كان بيطلع من غيرهم، والواجهة مكانت بتبعت اسم العميل أصلًا.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.reporting import engine
from omni.reporting.html import to_html, write_html
from omni.reporting.provenance import ProvenanceRef


@pytest.fixture
def report(tmp_path):
    """تقرير صغير باسم عميل وتاريخ، ومصدره موجود على القرص."""
    source = tmp_path / "data.xlsx"
    source.write_bytes(b"x")
    digest = hashlib.sha256(b"x").hexdigest()
    ref = ProvenanceRef(source_id="جدول", path=source.name, sha256=digest)
    section = engine.section(
        "الأرقام",
        "Numbers",
        [
            engine.table(
                "الجدول",
                "Table",
                ["البند", "المبلغ"],
                ["Item", "Amount"],
                [["مبيعات", "100"]],
            )
        ],
    )
    return engine.build(
        "تقرير",
        "Report",
        profession="accountant",
        sections=[section],
        sources={"جدول": {"path": ref.path, "sha256": ref.sha256}},
        root=tmp_path,
        client_ar="شركة النور للتجارة",
        client_en="Al Nour Trading",
        stamp="2026-12-17",
    )


def test_the_html_carries_the_client_name_and_the_date(report) -> None:
    """اسم العميل والتاريخ مكتوبين في الملف نفسه."""
    html = to_html(report, lang="ar")
    assert "شركة النور للتجارة" in html
    assert "2026-12-17" in html
    assert 'class="report-meta"' in html


def test_the_english_html_carries_the_english_client(report) -> None:
    """النسخة الإنجليزية بتكتب الاسم الإنجليزي."""
    html = to_html(report, lang="en")
    assert "Al Nour Trading" in html
    assert "شركة النور للتجارة" not in html


def test_a_report_without_a_client_has_no_empty_line() -> None:
    """تقرير بلا اسم ولا تاريخ: مفيش سطر فاضي في الـHTML."""
    section = engine.section("قسم", "Section", [engine.paragraph("نص", "text")])
    bare = engine.build("تقرير", "Report", profession="accountant", sections=[section], sources={})
    html = to_html(bare, lang="ar")
    assert 'class="report-meta"' not in html


def test_writing_the_file_keeps_the_header(report, tmp_path: Path) -> None:
    """`write_html` بيكتب نفس الترويسة على القرص."""
    written = write_html(report, tmp_path / "تقرير.html", lang="ar")
    text = written.read_text(encoding="utf-8")
    assert "شركة النور للتجارة" in text
    assert "2026-12-17" in text
