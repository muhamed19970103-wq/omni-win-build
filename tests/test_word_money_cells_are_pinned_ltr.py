"""خانة الفلوس في الورد اتجاهها مثبّت LTR ومحاذاة يمين (DF-135).

خلية الفلوس في جدول عربي بتورث اتجاه RTL، وفي فقرة RTL معنى «right» هو
الناحية الشمال. القياس على PDF عندي (لينكس) مابيورّيش فرق قبل/بعد — الأرقام
بتقف على نفس الحد اليمين في الحالتين — فالتثبيت هنا مش لإصلاح مرئي متحقّق،
لكنه بيمنع الاعتماد على اتجاه الجدول اللي بيختلف بين وورد وLibreOffice.
"""

from __future__ import annotations

import hashlib
import re
import zipfile
from decimal import Decimal
from pathlib import Path

from omni.reporting import statements, word
from omni.reporting.provenance import ProvenanceRef


def test_a_money_cell_is_pinned_ltr_and_right_aligned(tmp_path: Path) -> None:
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
                "1000", "الصندوق", "Cash", Decimal("15000.00"), Decimal("0.00"), Decimal("15000.00")
            )
        ],
        debit_total=Decimal("15000.00"),
        credit_total=Decimal("0.00"),
        balance_total=Decimal("15000.00"),
        ref=ref,
        root=tmp_path,
        unbalanced_ar="فرق مفتوح",
    )
    written = word.to_docx(report, tmp_path / "r.docx")
    with zipfile.ZipFile(written) as archive:
        document = archive.read("word/document.xml").decode("utf-8")
    paragraphs = re.findall(r"<w:p>.*?</w:p>", document, re.S)
    money = [item for item in paragraphs if "\u2066" in item and "15,000" in item]
    assert money, "مفيش خانة فلوس في المستند"
    for paragraph in money:
        assert '<w:bidi w:val="0"/>' in paragraph, paragraph[:300]
        assert 'w:val="right"' in paragraph, paragraph[:300]
