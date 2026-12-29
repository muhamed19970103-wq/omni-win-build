"""رقم الحساب من ترويسة الكشف: يتقرا لو واضح، ويترفض لو فيه أي شك (DF-306).

الشجرة مفيهاش كشف PDF حقيقي، فالتستات دي على نصوص ترويسة — وده مكتوب في
`DF-306`: البند بيفضل مفتوح لحد ما عيّنة حقيقية تجرّبه.
"""

from __future__ import annotations

from omni.imports.account_number import account_number_in, header_lines, looks_like_account

EGYPTIAN = "EG380019000500000000263180002"


def test_a_statement_without_a_number_has_none() -> None:
    """ملف مفيهوش رقم: مفيش رقم."""
    lines = ["بنك القاهرة", "كشف حساب شهر ديسمبر ٢٠٢٦", "العملة: جنيه مصري"]
    assert account_number_in(lines) is None


def test_a_reference_number_in_the_header_is_not_an_account() -> None:
    """أرقام مرجعية في الترويسة شكلها رقم حساب — ومش رقم حساب."""
    lines = [
        "بنك مصر",
        "رقم المستند: 2026122900012345",
        "مرجع العميل: 99887766554433",
        "تاريخ الطباعة: 29/12/2026",
    ]
    assert account_number_in(lines) is None


def test_a_labelled_account_number_is_read() -> None:
    """رقم حساب بلافتة وبشكل صحيح: بيتقري زي ما الملف كتبه."""
    lines = ["بنك مصر", "رقم الحساب: 12345678901234", "العملة: جنيه مصري"]
    assert account_number_in(lines) == "12345678901234"


def test_an_egyptian_iban_is_read() -> None:
    """IBAN مصري: ٢٩ خانة، ولافتة IBAN."""
    assert account_number_in([f"IBAN: {EGYPTIAN}"]) == EGYPTIAN
    assert looks_like_account(EGYPTIAN)


def test_two_different_numbers_are_refused_not_guessed() -> None:
    """رقمين مختلفين معناهم إننا مش فاهمين الترويسة — مفيش اختيار."""
    lines = ["رقم الحساب: 12345678901234", "IBAN: EG380019000500000000263180002"]
    assert account_number_in(lines) is None


def test_a_row_value_after_the_table_is_not_read() -> None:
    """رقم في صف حركة مش رقم الكشف: الترويسة بتقطع عند أول سطر رأس جدول."""
    page = "\n".join(
        [
            "بنك مصر",
            "كشف حساب",
            "التاريخ  البيان  مدين  دائن  الرصيد",
            "2026-12-01  تحويل 12345678901234  0.00  5000.00",
        ]
    )
    kept = header_lines(page)
    assert all("التاريخ" not in line or "الرصيد" not in line for line in kept)
    assert account_number_in(kept) is None


def test_a_short_or_lettered_value_is_refused() -> None:
    """قيمة قصيرة أو فيها حروف مش IBAN مش رقم حساب."""
    assert account_number_in(["رقم الحساب: 12345"]) is None
    assert account_number_in(["رقم الحساب: ABC123456789"]) is None
    assert not looks_like_account("2026-12-29")


def test_the_pdf_screen_reads_the_number_from_the_page_one_header(tmp_path) -> None:
    """ملف PDF حقيقي: الرقم بيتقرا من ترويسة الصفحة الأولى ويظهر على الشاشة."""
    pytest = __import__("pytest")
    pymupdf = pytest.importorskip("pymupdf")
    from omni.ui.app import create_app
    from omni.ui.shell.bank_screen import BankScreen

    create_app([])
    path = tmp_path / "كشف.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 80), "Bank Misr - statement")
    page.insert_text((72, 110), "Account No: 12345678901234")
    doc.save(path)
    doc.close()

    screen = BankScreen("light")
    assert screen._pdf_account_number(path) == "12345678901234"


def test_the_pdf_screen_refuses_a_page_with_no_labelled_number(tmp_path) -> None:
    """ترويسة فيها أرقام مرجعية بس: مفيش رقم حساب على الشاشة."""
    pytest = __import__("pytest")
    pymupdf = pytest.importorskip("pymupdf")
    from omni.ui.app import create_app
    from omni.ui.shell.bank_screen import BankScreen

    create_app([])
    path = tmp_path / "مرجعي.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 80), "Bank Misr - statement")
    page.insert_text((72, 110), "Reference: 2026122900012345")
    doc.save(path)
    doc.close()

    screen = BankScreen("light")
    assert screen._pdf_account_number(path) is None
