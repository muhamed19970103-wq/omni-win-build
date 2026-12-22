"""حالة محمد على ويندوز: كشف ١١ صفحة، اسم فيه «(1)»، ومكان متزامن.

عيب [OMNI-IO-010] ظهر على جهاز محمد، وملفنا اللي عندنا بيفتح. اللي فاضل من
الاحتمالات هو المكان والاسم: ملف في مجلد OneDrive (OneDrive بيحجز الملف وبيحط
عليه attributes)، أو على قرص شبكة، أو اسم فيه أقواس و«(1)» من التنزيل المتكرر.
الاختبار ده بيبني الملفات دي على ويندوز ويقيس فتحها بنفس مسار المنتج.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

WINDOWS_ONLY = pytest.mark.skipif(os.name != "nt", reason="حالات ويندوز مش موجودة على غير ويندوز")

pytest.importorskip("reportlab")

#: بنية قريبة من كشف بنك: عناوين، صفوف حركة، أرقام، وإجماليات.
ROWS_PER_PAGE = 25


def a_statement(path: Path, pages: int = 11) -> Path:
    """كشف بحجم كشف محمد: ١١ صفحة، عربي، جدول مرسوم بخطوط."""
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    path.parent.mkdir(parents=True, exist_ok=True)
    sheet = canvas.Canvas(str(path))
    left, right, columns = 50, 545, 5
    for page in range(pages):
        top = 800
        sheet.drawString(left, top, "كشف حساب — البنك الأهلي المصري")
        sheet.drawString(left, top - 18, f"صفحة {page + 1} من {pages}")
        table_top = top - 40
        height = 22
        rows = ROWS_PER_PAGE + 1
        for line in range(rows + 1):
            sheet.line(left, table_top - line * height, right, table_top - line * height)
        for column in range(columns + 1):
            x = left + column * (right - left) / columns
            sheet.line(x, table_top, x, table_top - rows * height)
        for column, title in enumerate(("التاريخ", "البيان", "مدين", "دائن", "الرصيد")):
            sheet.drawString(left + 6 + column * 99, table_top - 16, title)
        for row in range(1, rows):
            y = table_top - row * height - 16
            sheet.drawString(left + 6, y, f"2026-08-{row:02d}")
            sheet.drawString(left + 105, y, f"حركة رقم {row}")
            sheet.drawString(left + 204, y, f"{row * 1250:,}")
            sheet.drawString(left + 303, y, "0")
            sheet.drawString(left + 402, y, f"{9000 + row * 250:,}")
        sheet.showPage()
    sheet.save()
    return path


def opens_with_tables(path: Path) -> tuple[int, int, int]:
    """عدد الصفحات، وعدد البلوكات، وإجمالي الصفوف — بنفس مسار المنتج."""
    from omni.export.pdf_workbook import read_tables  # noqa: PLC0415
    from omni.extract.pdf import open_document, page_words  # noqa: PLC0415

    document = open_document(path)
    try:
        pages = document.page_count
        page_words(document[0], 0)
    finally:
        document.close()
    blocks = read_tables(path)
    rows = sum(len(getattr(block, "rows", []) or []) for block in blocks)
    return pages, len(blocks), rows


@WINDOWS_ONLY
def test_an_eleven_page_arabic_statement_opens_with_a_block_per_page(tmp_path: Path) -> None:
    """نفس حجم كشف محمد: ١١ صفحة، وكل صفحة بلوك."""
    target = a_statement(tmp_path / "كشف حساب.pdf")
    pages, blocks, rows = opens_with_tables(target)
    assert pages == 11
    assert blocks == 11, blocks
    assert rows > 0


@WINDOWS_ONLY
def test_a_downloaded_copy_named_with_one_and_parentheses_opens(tmp_path: Path) -> None:
    """«كشف حساب (1).pdf» — الاسم اللي بينزل لما تنزّل الملف مرتين."""
    target = a_statement(tmp_path / "كشف حساب (1).pdf")
    pages, _blocks, _rows = opens_with_tables(target)
    assert pages == 11


@WINDOWS_ONLY
def test_a_statement_inside_a_onedrive_folder_opens() -> None:
    """مجلد OneDrive الحقيقي على المكنة، لو موجود.

    OneDrive بيحجز الملف وقت المزامنة وبيحط عليه attributes؛ لو المكنة مفيهاش
    OneDrive، الحالة دي مش قابلة للقياس هنا وبتتخطى بقصد.
    """
    synced = os.environ.get("OneDrive") or os.environ.get("OneDriveCommercial")  # noqa: SIM112 - الأسماء دي هي اللي OneDrive بيحطها
    if not synced or not Path(synced).is_dir():
        pytest.skip("مفيش مجلد OneDrive على المكنة دي")
    folder = Path(synced) / "omni-path-check"
    target = a_statement(folder / "كشف حساب (1).pdf")
    try:
        pages, blocks, _rows = opens_with_tables(target)
        assert pages == 11
        assert blocks == 11, blocks
    finally:
        for child in folder.glob("*"):
            child.unlink(missing_ok=True)
        folder.rmdir() if folder.exists() else None


@WINDOWS_ONLY
def test_a_statement_on_a_network_share_opens(tmp_path: Path) -> None:
    r"""قرص شبكة (\\localhost\share) لو المكنة بتسمح بإنشائه."""
    import subprocess  # noqa: PLC0415

    share = tmp_path / "share"
    share.mkdir()
    system_root = Path(os.environ.get("SYSTEMROOT", r"C:\Windows"))
    net = str(system_root / "System32" / "net.exe")
    made = subprocess.run(  # noqa: S603 - أمر ثابت
        [net, "share", "omni_share", str(share)],
        capture_output=True,
        text=True,
        check=False,
    )
    if made.returncode != 0:
        pytest.skip("المكنة مش بتسمح بعمل share شبكة")
    try:
        target = a_statement(Path(r"\\localhost\omni_share") / "كشف حساب (1).pdf")
        pages, blocks, _rows = opens_with_tables(target)
        assert pages == 11
        assert blocks == 11, blocks
    finally:
        subprocess.run(  # noqa: S603
            [net, "share", "omni_share", "/delete"],
            capture_output=True,
            text=True,
            check=False,
        )


@WINDOWS_ONLY
def test_a_statement_with_cloud_attributes_still_opens(tmp_path: Path) -> None:
    """محاكاة attributes بتاعة OneDrive — **مش** OneDrive حقيقي.

    بنحط على نسخة من الكشف نفس الأعلام اللي OneDrive بيحطها
    (OFFLINE | RECALL_ON_DATA_ACCESS) وبنقيس الفتح. لو الفتح نجح، يبقى
    الأعلام لوحدها مش سبب عيب محمد؛ السبب يبقى إن البايتات نفسها مش موجودة.
    """
    import ctypes  # noqa: PLC0415

    target = a_statement(tmp_path / "كشف حساب (1).pdf")
    offline_and_recall = 0x00001000 | 0x00400000
    ctypes.windll.kernel32.SetFileAttributesW(str(target), offline_and_recall)
    try:
        pages, blocks, _rows = opens_with_tables(target)
        assert pages == 11
        assert blocks == 11, blocks
    finally:
        ctypes.windll.kernel32.SetFileAttributesW(str(target), 0x80)  # NORMAL
