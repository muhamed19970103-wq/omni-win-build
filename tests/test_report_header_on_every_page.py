"""ترويسة التقرير لازم تكون على كل صفحة، مش على الأولى بس (DF-127).

القسم اللي بيتفتح لجدول عريض أو للملحق كان بينسخ `titlePg` من اللي قبله،
فأول صفحة فيه بتطلع بلا ترويسة ولا تذييل — وهي آخر ورقة بتوصل للعميل.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import subprocess
import zipfile
from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from omni.reporting import engine, statements, word
from omni.reporting.model import Section
from omni.reporting.provenance import ProvenanceRef

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")


@pytest.fixture
def report(tmp_path: Path):
    """تقرير فيه جدول عريض (صفحة بالعرض) وملحق بعده (صفحة بالطول)."""
    source = tmp_path / "tb.xlsx"
    source.write_bytes(b"source bytes for the header test")
    ref = ProvenanceRef(
        source_id="tb",
        path="tb.xlsx",
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        title="ميزان",
    )

    def number(label: str, value: Decimal) -> object:
        return engine.number(label, label, lambda: value, unit="", ref=ref, places=2)

    accounts = [
        statements.AccountLine(
            f"10{i:02d}",
            f"حساب {i}",
            f"Account {i}",
            Decimal("10.00"),
            Decimal("0.00"),
            Decimal("10.00"),
        )
        for i in range(1, 20)
    ]
    built = statements.trial_balance(
        accounts=accounts,
        debit_total=Decimal("190.00"),
        credit_total=Decimal("0.00"),
        balance_total=Decimal("190.00"),
        ref=ref,
        root=tmp_path,
        client_ar="شركة النور للتجارة",
        client_en="Al Noor Trading",
        stamp="2026-12-11",
        unbalanced_ar="فرق مفتوح",
    )
    headers = [f"عمود {i}" for i in range(1, 15)]
    wide = engine.table(
        "جدول عريض",
        "Wide table",
        headers,
        headers,
        [[number(f"خلية {r}-{c}", Decimal(str(r * c))) for c in range(1, 15)] for r in range(1, 6)],
    )
    return replace(built, sections=(*built.sections, Section("ملحق", "Appendix", [wide])))


def _sections(document_xml: str) -> list[str]:
    return re.findall(r"<w:sectPr.*?</w:sectPr>", document_xml, re.S)


def test_only_the_title_page_is_allowed_to_drop_the_header(report, tmp_path: Path) -> None:
    """`titlePg` على أول قسم بس؛ أي قسم بعده بيورث الترويسة والتذييل."""
    written = word.to_docx(report, tmp_path / "report.docx")
    with zipfile.ZipFile(written) as archive:
        document_xml = archive.read("word/document.xml").decode("utf-8")
    sections = _sections(document_xml)
    assert len(sections) >= 2, sections
    assert "titlePg" in sections[0], "أول صفحة لازم تفضل بلا تكرار للعنوان"
    for index, section in enumerate(sections[1:], 2):
        assert "titlePg" not in section, f"القسم {index} لسه بيمنع الترويسة"


def test_every_page_after_the_first_carries_the_client_and_title(report, tmp_path: Path) -> None:
    """القياس على PDF: اسم العميل وعنوان التقرير في ترويسة كل صفحة بعد الأولى."""
    if shutil.which("soffice") is None and shutil.which("libreoffice") is None:
        pytest.skip("مفيش محوّل PDF على الجهاز")
    written = word.to_docx(report, tmp_path / "report.docx")
    out = tmp_path / "pdf"
    out.mkdir()
    subprocess.run(  # noqa: S603 - أمر ثابت على ملف التست
        [
            shutil.which("soffice") or "soffice",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(out),
            str(written),
        ],
        check=False,
        capture_output=True,
        timeout=180,
    )
    pdf = out / "report.pdf"
    assert pdf.is_file(), "التحويل مطلّعش PDF"
    if shutil.which("pdftotext") is None:
        pytest.skip("مفيش pdftotext")
    pages = subprocess.run(  # noqa: S603 - أداة ثابتة على ملف التست
        [shutil.which("pdftotext") or "pdftotext", str(pdf), "-"],
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    ).stdout.split("\f")
    pages = [page for page in pages if page.strip()]
    assert len(pages) >= 2, pages
    for number, page in enumerate(pages[1:], 2):
        flat = page.replace(" ", "").replace("\u200b", "")
        assert "شركةالنور" in flat, f"صفحة {number} بلا اسم العميل في الترويسة"
        assert "·" in flat, f"صفحة {number} بلا فاصل الترويسة (يعني مفيش ترويسة)"
