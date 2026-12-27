"""صفحات الـPDF المرجعية: هل الصفحة اللي البرنامج بيرسمها على ويندوز لسه هي هي؟

P1-31 حطّ طبقة نص غير مرئية تحت كل سطر. الدليل إن الصفحة ما اتغيرتش اتقاس على لينكس
(٠ بكسل مختلف)، والحكم على ويندوز ما ينفعش يفضل معلّق على مكنة محمد: الجوب ده بيولّد
نفس التقرير على `windows-2022`، بيرندره بـ`pypdfium2` على 2×، وبيقارن الصفحات بصفحات
مرجعية اتولّدت على ويندوز نفسه.

الاستخدام:
    python scripts/pdf_golden_check.py            # قارن (ده اللي الجوب بيعمله كل مرة)
    OMNI_REGEN_PDF_GOLDEN=1 python scripts/pdf_golden_check.py   # ولّد المرجعيات

المرجعيات في `tests/golden/pdf/`. التوليد بإيد وبعد مراجعة مكتوبة للفرق، زي لقطات الشل:
الحارس اللي بيولّد الأول وبعدين يقارن عمره ما بيمسك تغيير.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_DIR = ROOT / "tests" / "golden" / "pdf"

#: نفس المقياس اللي اتقاس بيه محليًا على لينكس، عشان الرقمين يبقوا قابلين للمقارنة.
SCALE = 2.0

#: حد الفرق المسموح: صفر. الصفحة اللي بتتغيّر بترجع برقمها وعدد البكسلات.
ALLOWED_DIFFERENT_PIXELS = 0


def _report_paths(work: Path) -> list[Path]:
    """التقريران التجريبيان: جدول طويل، وتقرير كامل بعنوان وأقسام."""
    from decimal import Decimal  # noqa: PLC0415 - وقت الحاجة بس

    from omni.reporting import engine  # noqa: PLC0415
    from omni.reporting.model import ProvenanceRef  # noqa: PLC0415
    from omni.reporting.pdf_arabic import ReportColumn, write_arabic_pdf, write_arabic_report  # noqa: PLC0415
    from omni.reporting.provenance import file_sha256  # noqa: PLC0415

    columns = [
        ReportColumn("ID", 16),
        ReportColumn("البيان", 56),
        ReportColumn("الملف", 46),
        ReportColumn("الاختبار", 36),
        ReportColumn("الرقم المقاس", 22),
    ]
    rows = [
        [
            f"A6-{number}",
            "«an ADR is required before implementation»" if number % 3 else "بند بالعربي: تجربة التقارير والقياس",
            "docs/adr/0007-plugin-isolation-and-keys.md",
            "tests/test_plugin_isolation.py",
            f"{number} اختبار",
        ]
        for number in range(1, 61)
    ]
    table_pdf = work / "table.pdf"
    write_arabic_pdf(
        table_pdf,
        title="تقرير المرحلة A6 — إقفال البنود",
        intro="الجدول تحت بيقارن كل بند بما اتسلّم فعلًا.",
        columns=columns,
        rows=rows,
        footer="الإجمالي: بنود واختبارات.",
    )

    source = "docs/sources/nist-sp811-2008.pdf"
    sha = file_sha256(ROOT / source)
    reference = ProvenanceRef("nist", source, sha, page=62, quote="gallon (U.S.)")
    figure = engine.number(
        "الجالون الأمريكي", "U.S. gallon", lambda: Decimal("0.003785412"), unit="m3", ref=reference
    )
    table = engine.table("التحويلات", "Conversions", ["البند", "القيمة"], ["Item", "Value"], [["جالون", figure]])
    long_paragraph = (
        "الفقرة دي طويلة عمدًا عشان تتكسر على أكتر من سطر في الصفحة، وفكرة إن كل سطر فيها "
        "لازم يفضل مقروء لو المستخدم نسخه أو دور على كلمة جواه، وكمان إن الصفحة نفسها ما "
        "اتغيرتش ولا بكسل."
    )
    first = engine.section("الأرقام ومصادرها", "Figures", [engine.paragraph(long_paragraph, "text"), table])
    second = engine.section("الخلاصة", "Conclusion", [engine.paragraph("تم", "done")])
    report = engine.build(
        "تقرير هندسي",
        "Engineering report",
        profession="engineer",
        sections=[first, second],
        sources={"nist": {"path": source, "sha256": sha, "page": 62}},
        root=ROOT,
    )
    report_pdf = work / "report.pdf"
    write_arabic_report(report, report_pdf)
    return [table_pdf, report_pdf]


def _render(pdf: Path, work: Path) -> list[Path]:
    """صفحات الـPDF كصور، بنفس المقياس اللي اتقاس بيه على لينكس."""
    import pypdfium2  # noqa: PLC0415 - رندر وقت الحاجة

    images: list[Path] = []
    document = pypdfium2.PdfDocument(str(pdf))
    for index in range(len(document)):
        target = work / f"{pdf.stem}-{index + 1:02d}.png"
        document[index].render(scale=SCALE).to_pil().convert("RGB").save(target)
        images.append(target)
    return images


def _different_pixels(left: Path, right: Path) -> int:
    from PIL import Image, ImageChops  # noqa: PLC0415

    one = Image.open(left).convert("RGB")
    other = Image.open(right).convert("RGB")
    if one.size != other.size:
        return max(one.size[0] * one.size[1], other.size[0] * other.size[1])
    difference = ImageChops.difference(one, other)
    return sum(1 for pixel in difference.getdata() if pixel != (0, 0, 0))


def _pages_with_the_layer_off(work: Path) -> int:
    """هل الطبقة غير المرئية بتغيّر الصفحة؟ نفس التقرير، والطبقة مطفية.

    ده القياس اللي بيخص P1-31 نفسه: مقارنة المرجعيات بتثبّت الشكل، لكن الرقم اللي
    بيقول «الطبقة ما غيّرتش ولا بكسل» لازم يبقى صفحة بالطبقة ضد نفس الصفحة من
    غيرها، على نفس المكنة. الطبقة بتتطفي من غير ما الكود المشحون يعرف: الدالة
    اللي بتبني نسخة الحروف بتتبدّل هنا في السكربت بس.
    """
    from omni.reporting import pdf_arabic  # noqa: PLC0415

    on_dir = work / "layer-on"
    off_dir = work / "layer-off"
    on_dir.mkdir()
    off_dir.mkdir()
    on_pages: list[Path] = []
    for pdf in _report_paths(on_dir):
        on_pages.extend(_render(pdf, on_dir))

    original = pdf_arabic._invisible_copy
    pdf_arabic._invisible_copy = lambda _drawn: ""
    try:
        off_pages: list[Path] = []
        for pdf in _report_paths(off_dir):
            off_pages.extend(_render(pdf, off_dir))
    finally:
        pdf_arabic._invisible_copy = original

    if [p.name for p in on_pages] != [p.name for p in off_pages]:
        print("the two runs produced a different number of pages", file=sys.stderr)
        return 1
    failures = 0
    for on_page, off_page in zip(on_pages, off_pages):
        different = _different_pixels(on_page, off_page)
        print(f"layer on vs off — {on_page.name}: {different} pixels differ")
        if different > ALLOWED_DIFFERENT_PIXELS:
            failures += 1
    return 1 if failures else 0


def main() -> int:
    if "--layer-off" in sys.argv:
        with tempfile.TemporaryDirectory() as scratch:
            return _pages_with_the_layer_off(Path(scratch))
    regen = bool(os.environ.get("OMNI_REGEN_PDF_GOLDEN"))
    GOLDEN_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        produced: list[Path] = []
        for pdf in _report_paths(work):
            produced.extend(_render(pdf, work))

        if regen:
            for image in produced:
                (GOLDEN_DIR / image.name).write_bytes(image.read_bytes())
            print(f"regenerated {len(produced)} page images in {GOLDEN_DIR}")
            return 0

        missing = [image.name for image in produced if not (GOLDEN_DIR / image.name).exists()]
        if missing:
            print(
                "the Windows PDF goldens are missing: "
                + ", ".join(missing)
                + " — run with OMNI_REGEN_PDF_GOLDEN=1 on windows-2022, review the difference, and commit them",
                file=sys.stderr,
            )
            return 2

        failures: list[str] = []
        for image in produced:
            different = _different_pixels(GOLDEN_DIR / image.name, image)
            if different > ALLOWED_DIFFERENT_PIXELS:
                failures.append(f"{image.name}: {different} pixels differ")
        for line in failures:
            print(line, file=sys.stderr)
        if failures:
            print(f"{len(failures)} page(s) changed on Windows — a visual change, not a rounding difference", file=sys.stderr)
            return 1
        print(f"{len(produced)} page images match the Windows goldens pixel for pixel")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
