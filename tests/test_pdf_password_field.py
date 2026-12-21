"""الملف المقفول بكلمة سر: الحقل في الشاشة بيفتحه بدل رسالة «تالف».

محمد شاف «[OMNI-IO-010] تعذّر قراءة ملف PDF: قد يكون محميًا بكلمة مرور أو
تالفًا» على كشف مش مقفول أصلًا (ده اتصلح لوحده). اللي فاضل هو الحالة اللي
الملف فيها مقفول بكلمة سر فعلية: الكلمة بتتكتب في الشاشة، والملف بيتفتح —
بدل ما الرسالة تسيب المستخدم واقف.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("pypdf")
pytest.importorskip("reportlab")

from omni.pdf.document import PDF_LOCK_PASSWORD, pdf_lock


def locked_pdf(path: Path, secret: str) -> Path:
    """ملف PDF مقفول بكلمة سر فعلية (كلمة مستخدم، مش صلاحيات بس)."""
    from pypdf import PdfReader, PdfWriter  # noqa: PLC0415 - عند الحاجة
    from reportlab.pdfgen import canvas  # noqa: PLC0415

    plain = path.with_name("plain-" + path.name)
    sheet = canvas.Canvas(str(plain))
    sheet.drawString(72, 760, "كشف حساب")
    sheet.showPage()
    sheet.save()
    writer = PdfWriter()
    for page in PdfReader(str(plain)).pages:
        writer.add_page(page)
    writer.encrypt(secret)
    with path.open("wb") as handle:
        writer.write(handle)
    return path


def test_the_lock_is_a_password_and_not_a_damaged_file(tmp_path: Path) -> None:
    """من غير كلمة سر الملف بيتقال عليه «كلمة سر»، ومش «تالف»."""
    locked = locked_pdf(tmp_path / "locked.pdf", "224-765245")
    assert pdf_lock(locked) == PDF_LOCK_PASSWORD
    assert pdf_lock(locked, "224-765245") != PDF_LOCK_PASSWORD


def test_the_password_opens_the_file(tmp_path: Path) -> None:
    """بكلمة السر الصح الملف بيتفتح، وبالغلط بيفضل مقفول."""
    from omni.extract.pdf import open_document  # noqa: PLC0415

    locked = locked_pdf(tmp_path / "locked.pdf", "224-765245")
    document = open_document(locked, password="224-765245")  # noqa: S106 - ملف تجريبي
    try:
        assert document.page_count >= 1
    finally:
        document.close()
    assert pdf_lock(locked, "غلط") == PDF_LOCK_PASSWORD


def test_the_screen_shows_the_field_and_sends_what_was_typed() -> None:
    """الحقل مخفي لحد ما الملف يطلبه، وبيرجّع اللي المستخدم كتبه."""
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from omni.ui.app import create_app  # noqa: PLC0415
    from omni.ui.shell.import_screen import ImportScreen  # noqa: PLC0415

    create_app([])
    screen = ImportScreen(None)
    assert not screen.password_field.isVisibleTo(screen)
    screen.ask_for_password("كشف.pdf")
    assert screen.password_field.isVisibleTo(screen)
    seen: list[tuple[str, str]] = []
    screen.password_submitted.connect(lambda name, secret: seen.append((name, secret)))
    screen.password_field.setText("224-765245")
    screen.submit_password()
    assert seen == [("كشف.pdf", "224-765245")]
    # الحقل بيتخفي بعد المحاولة، والكلمة مش بتفضل مكتوبة على الشاشة.
    assert not screen.password_field.isVisibleTo(screen)
    assert screen.password_field.text() == ""


def test_the_window_asks_for_the_password_and_then_opens_the_file(tmp_path: Path) -> None:
    """الرحلة كاملة: طلب فتح → حقل كلمة السر → الملف مفتوح."""
    pytest.importorskip("PySide6")
    pytest.importorskip("duckdb")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import duckdb  # noqa: PLC0415

    from omni.ui.app import create_app, main_window  # noqa: PLC0415
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415

    create_app([])
    con = duckdb.connect()
    con.execute("CREATE TABLE src AS SELECT 1 AS رقم")
    win = main_window(DuckTableModel(con, "src"), dataset_label="اختبار", with_shell=True)
    try:
        shell = win.shell
        locked = locked_pdf(tmp_path / "locked.pdf", "224-765245")
        # أول طلب: مفيش قراءة، ومفيش رسالة «تالف» — الحقل بيظهر.
        assert shell.load_path(str(locked), "src") is None
        assert shell.import_screen.password_field.isVisibleTo(shell.import_screen)
        assert shell.load_state.get("error") is None
        # الكلمة بتوصل من الشاشة زي ما المستخدم كتبها.
        shell._on_password_submitted(locked.name, "224-765245")
        facts = shell.wait_for_load(60)
        assert facts is not None, shell.load_state.get("error")
        assert shell.load_state["target"] == locked
    finally:
        win.close()


def test_a_wrong_password_keeps_the_field_and_says_it_is_wrong(tmp_path: Path) -> None:
    """الكلمة الغلط مابتسيبش المستخدم في رسالة «تالف» — الحقل بيفضل والسطر بيقول."""
    pytest.importorskip("PySide6")
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import duckdb  # noqa: PLC0415

    from omni.ui.app import create_app, main_window  # noqa: PLC0415
    from omni.ui.grid import DuckTableModel  # noqa: PLC0415

    create_app([])
    con = duckdb.connect()
    con.execute("CREATE TABLE src AS SELECT 1 AS رقم")
    win = main_window(DuckTableModel(con, "src"), dataset_label="اختبار", with_shell=True)
    try:
        shell = win.shell
        locked = locked_pdf(tmp_path / "locked.pdf", "224-765245")
        shell.load_path(str(locked), "src")
        screen = shell.import_screen
        shell._on_password_submitted(locked.name, "مش-الكلمة")
        assert screen.password_field.isVisibleTo(screen)
        assert screen.status.text()
        assert shell.load_state.get("error") is None
    finally:
        win.close()
