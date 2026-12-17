"""فهرس الـPDF بيدي كل قسم صفحته الحقيقية، حتى لو العناوين تختلف في الرقم بس (DF-132).

البحث عن عنوان في الورق كان بيبدأ من أول الملف كل مرة، وبعد ما الأرقام
بتتشال من المقارنة (المستخرج بيرتّبها في مكان تاني في السطر) «القسم 1» و«القسم
2» بقوا نفس النص، فكلهم خدوا صفحة القسم الأول.
"""

from __future__ import annotations

import hashlib
import re
from decimal import Decimal
from pathlib import Path

import pytest

from omni.reporting import engine, pdf
from omni.reporting.provenance import ProvenanceRef

pymupdf = pytest.importorskip("pymupdf")

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")

ARABIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"


@pytest.fixture(scope="module")
def numbered_pdf(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """تقرير ٦ أقسام مرقّمة كل واحد صفحتين، وعناوينهم مش بتفرّق إلا في الرقم."""
    if pdf.find_converter() is None:
        pytest.skip("مفيش محوّل PDF على الجهاز")
    out = tmp_path_factory.mktemp("index")
    source = out / "source.txt"
    source.write_text("1 gallon (US liquid) = 3.785 412 E-03 m3", encoding="utf-8")
    ref = ProvenanceRef(
        source_id="nist-sp811",
        path=str(source),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        page=62,
    )
    sections = []
    for i in range(1, 7):
        rows = [
            [
                engine.number(
                    f"صف {i} {row}",
                    f"row {i} {row}",
                    lambda value=Decimal(str(row + 1)): value,
                    unit="",
                    ref=ref,
                    places=2,
                )
            ]
            for row in range(40)
        ]
        table = engine.table(f"جدول {i}", f"table {i}", ["العمود"], ["column"], rows)
        sections.append(engine.section(f"القسم {i}", f"Section {i}", [table]))
    report = engine.build(
        "تقرير مرقّم",
        "numbered report",
        profession="accountant",
        sections=sections,
        sources={"nist-sp811": {"path": str(source), "sha256": ref.sha256, "page": 62}},
        root=str(out),
    )
    return pdf.to_pdf(report, out / "numbered.pdf", lang="ar")


def _flat(text: str) -> str:
    return "".join(character for character in text if not character.isspace())


def _printed_page(toc: str, number: int) -> int:
    """رقم الصفحة اللي الفهرس كتبه جنب «القسم {number}»."""
    for marker in (f"القسم{number}", f"القسم{ARABIC_DIGITS[number]}"):
        found = re.search(marker + r"[\u2066\u2069\u200e\u200f]*(\d+)", toc)
        if found is not None:
            return int(found.group(1))
    raise AssertionError(f"القسم {number} مش في الفهرس: {toc[:300]}")


def test_each_numbered_section_points_at_its_own_page(numbered_pdf: Path) -> None:
    """رقم كل قسم في الفهرس = الصفحة اللي العنوان طالع فيها على الورق."""
    document = pymupdf.open(numbered_pdf)
    toc = _flat(document[0].get_text())
    pages = [_flat(page.get_text()) for page in document]
    for i in range(1, 7):
        marker = f"القسم{i}"
        arabic = f"القسم{ARABIC_DIGITS[i]}"
        number = _printed_page(toc, i)
        actual = [index for index, text in enumerate(pages, 1) if marker in text or arabic in text]
        assert number in actual, f"القسم {i}: الفهرس قال {number} وهو في {actual}"


def test_the_index_does_not_send_every_section_to_one_page(numbered_pdf: Path) -> None:
    """أرقام الأقسام مختلفة — ده اللي كان بيقع قبل الإصلاح (كلهم ٢)."""
    toc = _flat(pymupdf.open(numbered_pdf)[0].get_text())
    numbers = [_printed_page(toc, i) for i in range(1, 7)]
    assert len(set(numbers)) == len(numbers), numbers
    assert numbers == sorted(numbers), numbers
