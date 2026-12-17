"""صفحة ميزان المراجعة كصورة على الجهاز اللي بيتبني عليه، ومعاها أرقام المحاذاة.

ليه: DF-135 بيقول إن أرقام الفلوس في الورق بتطلع محاذية شمال. القياس على لينكس
مالقاش العيب، والفرق المحتمل في المحرّك (وورد/LibreOffice على ويندوز) مش حاجة
نخمّنها — فبنتولّد الصفحة على ويندوز، وبنحوّلها PNG بـ`pdftoppm`، وبنقيس
حدود الأرقام من نفس الملف. الصورة بتترفع كأرتيفاكت عشان تتعاين بالعين.

بيتشغّل من جوب `.github/workflows/pdf-text-windows.yml`.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

from omni.reporting import pdf, statements
from omni.reporting.provenance import ProvenanceRef

OUT = Path("trial-balance-page")
ACCOUNTS = [
    ("1000", "الصندوق", "Cash", "15000.00", "0.00", "15000.00"),
    ("1100", "البنك", "Bank", "0.00", "1250.50", "-1250.50"),
    ("1200", "العملاء", "Debtors", "987654.25", "0.00", "987654.25"),
    ("1300", "المخزون", "Stock", "0.00", "0.00", "0.00"),
]


def _report(out: Path) -> Any:
    """ميزان مراجعة بأرقام بأطوال مختلفة، عشان المحاذاة تبان لو مش مظبوطة."""
    source = out / "tb.xlsx"
    source.write_bytes(b"trial balance source for the page image")
    ref = ProvenanceRef(
        source_id="tb",
        path="tb.xlsx",
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        title="ميزان المراجعة",
    )
    accounts = [
        statements.AccountLine(
            code, name_ar, name_en, Decimal(debit), Decimal(credit), Decimal(balance)
        )
        for code, name_ar, name_en, debit, credit, balance in ACCOUNTS
    ]
    return statements.trial_balance(
        accounts=accounts,
        debit_total=Decimal("1002654.25"),
        credit_total=Decimal("1250.50"),
        balance_total=Decimal("1001403.75"),
        ref=ref,
        root=str(out),
        client_ar="شركة النور للتجارة",
        client_en="Al Noor Trading",
        stamp="2026-12-11",
        unbalanced_ar="فرق مفتوح من الشهر اللي فات",
        unbalanced_en="Opening difference carried from last month",
    )


def _money_edges(pdf_path: Path) -> dict[str, object]:
    """حدود كل خانة فلوس في الصفحة الأولى، من طبقة نص الـPDF."""
    import pymupdf

    document: Any = pymupdf.open(pdf_path)  # type: ignore[no-untyped-call]
    page: Any = document[0]
    cells = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            for span in line["spans"]:
                text = span["text"].strip().replace("\u2066", "").replace("\u2069", "")
                digits = text.replace(",", "").replace(".", "")
                if digits.isdigit() and digits:
                    cells.append(
                        {
                            "text": text,
                            "left": round(span["bbox"][0], 2),
                            "right": round(span["bbox"][2], 2),
                        }
                    )
    rights = sorted({cell["right"] for cell in cells})
    lefts = sorted({cell["left"] for cell in cells})
    return {"cells": cells, "distinct_lefts": lefts, "distinct_rights": rights}


def _fonts_used(pdf_path: Path) -> list[str]:
    """الخطوط اللي الـPDF بيستخدمها فعلًا — مش اللي المستند طلبها.

    لو «NotoNaskhArabic» مش في القايمة على ويندوز، يبقى الخط مش متثبّت هناك
    وLibreOffice استبدله، والنص بيطلع أكبر من الصف فيتقصّ (DF-273).
    """
    import pymupdf

    document: Any = pymupdf.open(pdf_path)  # type: ignore[no-untyped-call]
    names: list[str] = []
    for page in document:
        for font in page.get_fonts():  # type: ignore[no-untyped-call]
            name = str(font[3])
            if name not in names:
                names.append(name)
    return names


def _installed_fonts() -> dict[str, object]:
    """خطوط التقرير على الجهاز: اللي جوه الحزمة واللي اتثبّت للمستخدم."""
    from omni.reporting import fonts

    bundled = sorted(path.name for path in fonts.REPORT_FONT_DIR.glob("*.ttf"))
    installed: list[str] = []
    try:
        target = fonts._user_font_dir()
        installed = sorted(path.name for path in target.glob("*.ttf"))
    except OSError:
        pass
    return {
        "bundled": bundled,
        "user_font_dir": str(fonts._user_font_dir()),
        "installed": installed,
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    report = _report(OUT)
    target = pdf.to_pdf(report, OUT / "trial-balance.pdf", lang="ar")
    print(f"PDF: {target} ({target.stat().st_size} bytes)")
    png_prefix = OUT / "trial-balance-page"
    tool = shutil.which("pdftoppm")
    if tool is None:
        print("pdftoppm is not on PATH: the page image was not produced")
    else:
        done = subprocess.run(
            [tool, "-png", "-r", "110", "-f", "1", "-l", "1", str(target), str(png_prefix)],
            capture_output=True,
            text=True,
            check=False,
            timeout=180,
        )
        print(f"pdftoppm exit={done.returncode} {done.stderr.strip()[:200]}")
    images = sorted(OUT.glob("trial-balance-page*.png"))
    for image in images:
        print(f"PNG: {image} ({image.stat().st_size} bytes)")
    print("FONTS IN THE PDF: " + json.dumps(_fonts_used(target), ensure_ascii=False))
    print("REPORT FONTS: " + json.dumps(_installed_fonts(), ensure_ascii=False))
    measured = _money_edges(target)
    print(json.dumps(measured, ensure_ascii=False, indent=2))
    (OUT / "money-edges.json").write_text(
        json.dumps(measured, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
