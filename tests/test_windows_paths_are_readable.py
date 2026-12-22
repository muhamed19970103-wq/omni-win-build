"""مسارات ويندوز الحقيقية: عربي بمسافات وأقواس، مجلد للقراءة بس، اسم طويل.

عيب محمد ([OMNI-IO-010]) ظهر على ويندوز وملفنا اللي عندنا بيفتح عادي، فالاحتمال
الباقي إن المسار نفسه هو السبب: اسم عربي فيه مسافات وأقواس، أو مجلد مالوش
صلاحية كتابة، أو اسم قريب من حد المسار. الاختبار ده بيقيس التلاتة على ويندوز
بالرقم — وبينزل skip على غير ويندوز لأنه مالوش معنى هناك.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

WINDOWS_ONLY = pytest.mark.skipif(os.name != "nt", reason="مسارات ويندوز مش موجودة على غير ويندوز")

pytest.importorskip("reportlab")


def a_pdf(path: Path) -> Path:
    """كشف صغير حقيقي على القرص، بالمسار اللي اتبنى فوقه."""
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    path.parent.mkdir(parents=True, exist_ok=True)
    sheet = canvas.Canvas(str(path))
    sheet.drawString(72, 760, "كشف حساب")
    sheet.showPage()
    sheet.save()
    return path


def opens(path: Path) -> tuple[int, str]:
    """يفتح الملف بنفس مسار المنتج ويرجّع عدد الصفحات وأول كلمة، أو يرمي."""
    from omni.extract.pdf import open_document, page_words  # noqa: PLC0415

    document = open_document(path)
    try:
        pages = document.page_count
        words = page_words(document[0], 0)
        return pages, " ".join(str(getattr(word, "text", word)) for word in words)
    finally:
        document.close()


@WINDOWS_ONLY
def test_an_arabic_path_with_spaces_and_parentheses_opens(tmp_path: Path) -> None:
    """«كشف (أغسطس) ٢٠٢٦ - نسخة نهائية.pdf» في مجلد عربي بمسافة."""
    folder = tmp_path / "كشوف الحساب"
    target = folder / "كشف (أغسطس) ٢٠٢٦ - نسخة نهائية.pdf"
    pages, text = opens(a_pdf(target))
    assert pages == 1
    assert text.strip()


@WINDOWS_ONLY
def test_a_file_in_a_read_only_folder_opens(tmp_path: Path) -> None:
    """مجلد مالوش صلاحية كتابة للمستخدم: القراءة لازم تشتغل."""
    import subprocess  # noqa: PLC0415

    folder = tmp_path / "مجلد مقروء فقط"
    target = a_pdf(folder / "كشف.pdf")
    user = os.environ.get("USERNAME", "")
    # نمنع الكتابة للمستخدم الحالي على المجلد: ده اللي بيحصل في مجلدات
    # الشبكة/المستندات المقفولة على ويندوز.
    icacls = str(Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "icacls.exe")
    subprocess.run(  # noqa: S603 - أمر ثابت، من غير shell
        [icacls, str(folder), "/deny", f"{user}:(W)"],
        capture_output=True,
        check=False,
    )
    try:
        pages, _text = opens(target)
        assert pages == 1
    finally:
        subprocess.run(  # noqa: S603
            [icacls, str(folder), "/remove:d", user],
            capture_output=True,
            check=False,
        )


@WINDOWS_ONLY
def test_a_long_file_name_opens(tmp_path: Path) -> None:
    """اسم طويل (قريب من حد ٢٦٠ حرف للمسار) — من غير ما نعدّي الحد."""
    stem = "كشف-حساب-" + "x" * 120
    target = tmp_path / f"{stem}.pdf"
    assert len(str(target)) > 200, len(str(target))
    pages, _text = opens(a_pdf(target))
    assert pages == 1
