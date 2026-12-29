"""شاشة كشف البنك: الأرقام فوق، والحالة بتقول الحقيقة لما الرصيد ميتطابقش.

المراجع بيدور على أربع أرقام: بنود الكشف، كام بند في الكشف ملهوش مقابل، كام بند
في الدفاتر ملهوش مقابل، والفرق. والحالة لازم تقول «مش مطابق» بالفرق، أو «مفيش
رصيد للمقارنة» لو الملف مفيهوش رصيد ختامي — مش تسكت ويبقى شكلها تمام.
"""

from __future__ import annotations

import ast
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from corpus_bank import CAMT
from omni.branding import catalog as strings
from omni.imports.statement import STATEMENT_COLUMNS
from omni.ui.app import create_app
from omni.ui.shell import bank_screen
from omni.ui.shell.bank_screen import BankScreen

MODULE = Path(__file__).resolve().parents[1] / "src" / "omni" / "ui" / "shell" / "bank_screen.py"

BOOK_BOTH = [
    {
        "date": "2026-01-02",
        "reference": "CAMT1",
        "debit": None,
        "credit": "1500.00",
        "description": "ACME SUPPLIES INVOICE 42",
    },
    {
        "date": "2026-01-10",
        "reference": "CAMT2",
        "debit": "2500.00",
        "credit": None,
        "description": "SALARY JAN",
    },
]
BOOK_ONE = BOOK_BOTH[:1]


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def _statement(tmp_path: Path, text: str = CAMT, name: str = "s.camt") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _screen(tmp_path: Path, book: list[dict[str, object]], balance: str = "6000.00") -> BankScreen:
    screen = BankScreen("light")
    assert screen.open_statement(_statement(tmp_path))
    screen.set_book_rows(book, balance=balance)
    return screen


def test_the_four_numbers_are_on_the_screen_before_any_reconciliation(tmp_path: Path) -> None:
    """أول ما الكشف يتفتح: عدد بنوده ظاهر، والباقي «—» لحد المطابقة."""
    screen = BankScreen("light")
    assert screen.open_statement(_statement(tmp_path))
    assert screen.stat_texts()[0] == "4"
    assert screen.stat_texts()[1:] == ["—", "—", "—"]


def test_a_matching_statement_says_zero_difference(tmp_path: Path) -> None:
    """الدفاتر فيها الحركتين: الفرق صفر، ومفيش بند بلا مقابل."""
    screen = _screen(tmp_path, BOOK_BOTH)
    screen.run_reconcile()
    assert screen.summary_text() == "مطابق: الفرق صفر."
    assert screen.stat_texts() == ["4", "0", "0", "0.00"]


def test_a_missing_book_line_shows_the_difference(tmp_path: Path) -> None:
    """الدفاتر ناقصةها حركة: الشاشة بتقول مش مطابق، وبكام، وبند بلا مقابل واحد."""
    screen = _screen(tmp_path, BOOK_ONE)
    screen.run_reconcile()
    assert screen.summary_text() == "مش مطابق: الفرق 2,500.00."
    assert screen.stat_texts()[1] == "1"


def test_a_statement_without_a_closing_balance_says_so(tmp_path: Path) -> None:
    """مفيش رصيد ختامي: الشاشة بتقول مفيش رصيد للمقارنة، والفرق «—» مش 0.00.

    البطاقة اللي جنب السطر هي اللي المراجع بيبص عليها. «0.00» معناها مفيش فرق،
    والحقيقة إن الفرق مش معروف — فالرقم اللي مش محسوب بيتعرض «—».
    """
    stripped = "\n".join(line for line in CAMT.splitlines() if "<Cd>CLBD</Cd>" not in line)
    screen = BankScreen("light")
    assert screen.open_statement(_statement(tmp_path, stripped, "no-close.camt"))
    screen.set_book_rows(BOOK_BOTH, balance="6000.00")
    screen.run_reconcile()
    assert "مفيش رصيد للمقارنة" in screen.summary_text()
    assert screen.stat_texts()[3] == "—"


def test_a_comma_decimal_statement_is_refused_on_the_screen(tmp_path: Path) -> None:
    """الكشف المخالف بيتقال إنه مرفوض، والجدول بيفضل فاضي."""
    screen = BankScreen("light")
    refused = screen.open_statement(_statement(tmp_path, CAMT.replace(">1500.00<", ">1500,00<")))
    assert refused is False
    assert "مرفوض" in screen.info_text()
    assert screen.stat_texts() == ["—", "—", "—", "—"]


def test_the_footer_page_size_is_the_one_the_screen_asked_for() -> None:
    """الفوتر بيقول نفس اللي الجدول بيقسّم عليه، ومش صفر صف."""
    screen = BankScreen("light")
    footer = screen._table.footer.page_size
    assert footer.currentData() == screen._table._page_size
    assert int(footer.currentData()) > 0


def test_the_table_shows_debit_and_credit_apart(tmp_path: Path) -> None:
    """الجدول بعمودين منفصلين، والصف اللي فيه مدين ملهوش دائن."""
    screen = BankScreen("light")
    screen.open_statement(_statement(tmp_path))
    headers = [column.title for column in screen._table.model.columns]
    assert "مدين" in headers
    assert "دائن" in headers
    assert "المبلغ" not in headers


def _arabic_literals() -> list[str]:
    """النصوص العربية المكتوبة في الملف نفسه، مع استثناء الdocstrings."""
    tree = ast.parse(MODULE.read_text(encoding="utf-8"), filename=str(MODULE))
    docstrings = set()
    for node in ast.walk(tree):
        is_scope = isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        )
        if is_scope and node.body and isinstance(node.body[0], ast.Expr):
            docstrings.add(id(node.body[0].value))
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        if id(node) in docstrings:
            continue
        if any("\u0600" <= character <= "\u06ff" for character in node.value):
            found.append(f"{node.lineno}: {node.value}")
    return found


def test_the_screen_spells_no_arabic_word_itself() -> None:
    """ولا كلمة عربية في الملف: العناوين بتيجي من الكتالوج بمفتاح.

    قبل الإصلاح كان فيه ٩ نصوص: ستة عناوين في `_SHOWN` وتلاتة في `_MONEY`،
    والعناوين كانت بتتعرض من النص المكتوب مش من الكتالوج.
    """
    assert _arabic_literals() == []


def test_the_column_titles_follow_the_language() -> None:
    """العنوان بيتغيّر مع اللغة: نفس الشاشة إنجليزي بتوري Date/Reference."""
    arabic_titles = [column.title for column in BankScreen("light")._table.model.columns]
    strings.set_locale("en")
    try:
        english_titles = [column.title for column in BankScreen("light")._table.model.columns]
    finally:
        strings.set_locale(strings.DEFAULT_LOCALE)
    assert arabic_titles == ["التاريخ", "المرجع", "مدين", "دائن", "البيان", "الرصيد"]
    assert english_titles == ["Date", "Reference", "Debit", "Credit", "Description", "Balance"]


def test_the_money_columns_are_numbers_and_the_rest_are_text() -> None:
    """مدين/دائن/الرصيد أعمدة أرقام مصفوفة لليمين — مش نص.

    قبل الإصلاح `_MONEY` كان فيه أسماء عربية والعمود بيتنادى بمفتاح الكتالوج،
    فما كانش بيطابق ولا مرة: التلاتة كانوا `text` ومصفوفين للشمال.
    """
    screen = BankScreen("light")
    columns = {column.title: column for column in screen._table.model.columns}
    for title in ("مدين", "دائن", "الرصيد"):
        assert columns[title].kind == "number", title
        assert columns[title].align == "end", title
    for title in ("التاريخ", "المرجع", "البيان"):
        assert columns[title].kind == "text", title
        assert columns[title].align == "start", title


def test_every_shown_column_key_is_in_the_catalog() -> None:
    """كل مفتاح في `_SHOWN` موجود في الكتالوج، ومفيش مفتاح متكرر."""
    words = strings.load_catalog("ar")
    for key in bank_screen._SHOWN:
        assert key in words, key
    assert len(set(bank_screen._SHOWN)) == len(bank_screen._SHOWN)
    assert set(bank_screen._SHOWN) >= bank_screen._MONEY


def test_every_shown_field_resolves_to_a_statement_column() -> None:
    """كل مفتاح معروض بيلاقي عموده في الكشف، فالجدول مبيقعش على صف فاضي."""
    for key in bank_screen._SHOWN:
        field = bank_screen._field(key)
        assert bank_screen.STATEMENT_FIELDS[field] in STATEMENT_COLUMNS, key


def test_the_loaded_line_counts_the_rows_in_the_right_plural(tmp_path: Path) -> None:
    """«كشف camt: 4 صفوف» — الرقم بكلمته الصح، مش «4 صف» على طول."""
    screen = BankScreen("light")
    screen.open_statement(_statement(tmp_path))
    assert screen.info_text() == "كشف camt: 4 صفوف."


def test_the_details_line_shows_the_account_and_the_opening_balance(tmp_path: Path) -> None:
    """كشف CAMT فيه رقم حساب ورصيد افتتاحي — الاتنين لازم يبانوا تحت الحالة."""
    screen = BankScreen("light")
    assert screen.open_statement(_statement(tmp_path))
    text = screen.details_text()
    assert "EG380019000500000000263180002" in text, text
    assert strings.t("shell.bank.account", account="X").split("X")[0].strip() in text
    assert "5,000.00" in text or "5000.00" in text, text


def test_the_details_line_hides_when_the_statement_carries_neither() -> None:
    """كشف مفيهوش رقم حساب ولا رصيد افتتاحي: السطر يختفي، مش يعرض «—»."""
    from omni.analysis.bank_statement import BankStatementReport

    screen = BankScreen("light")
    bare = BankStatementReport(rows=1, counted=1, columns=("debit",), roles={"debit": "debit"})
    screen.show_statement_report(bare)
    assert screen.details_text() == ""


def test_a_statement_without_a_balance_column_does_not_claim_a_zero_opening() -> None:
    """مفيش عمود رصيد = «مش عارف»، مش «الرصيد الافتتاحي صفر»."""
    import polars as pl
    from omni.analysis.bank_statement import analyse_bank_statement

    frame = pl.DataFrame(
        {"التاريخ": ["2026-01-02"], "البيان": ["ACME"], "مدين": [100.0], "دائن": [None]}
    )
    report = analyse_bank_statement(frame)
    assert report.checked is False
    screen = BankScreen("light")
    screen.show_statement_report(report)
    assert screen.details_text() == ""


def test_a_report_without_an_account_never_invents_one() -> None:
    """رقم الحساب بيتعرض زي ما الملف قاله أو مايتعرضش — مفيش تخمين."""
    from omni.analysis.bank_statement import BankStatementReport

    screen = BankScreen("light")
    without = BankStatementReport(
        rows=1, counted=1, columns=("balance",), roles={"balance": "balance"},
        opening=5000.0, closing=6000.0, checked=True,
    )
    screen.show_statement_report(without)
    text = screen.details_text()
    assert strings.t("shell.bank.account", account="X").split("X")[0].strip() not in text

    with_account = BankStatementReport(
        rows=1, counted=1, columns=("balance",), roles={"balance": "balance"},
        opening=5000.0, closing=6000.0, checked=True, account="EG38",
    )
    screen.show_statement_report(with_account)
    assert "EG38" in screen.details_text()


def test_a_number_column_that_is_not_an_account_never_becomes_one() -> None:
    """عمود أرقام مرجعية مش رقم حساب — التقرير مابيخترعش منه رقم حساب."""
    import polars as pl
    from omni.analysis.bank_statement import analyse_bank_statement

    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-02", "2026-01-10"],
            "البيان": ["ACME", "SALARY"],
            "مدين": [100.0, None],
            "دائن": [None, 1500.0],
            "الرصيد": [4900.0, 6400.0],
        }
    )
    report = analyse_bank_statement(frame)
    assert report.checked is True
    assert report.account is None, report.account


def test_the_summary_never_invents_a_zero_balance() -> None:
    """كشف من غير عمود رصيد: السطر يقول «مفيش عمود رصيد»، مش «من 0.00 إلى 0.00».

    الصفر هنا رقم مخترع على شاشة محاسب — «مفيش رصيد» حقيقة، و«الرصيد صفر» مش
    حقيقة (DF-305، اتصلح ٢٩ ديسمبر ٢٠٢٦).
    """
    import polars as pl
    from omni.analysis.bank_statement import analyse_bank_statement

    frame = pl.DataFrame(
        {"التاريخ": ["2026-01-02"], "البيان": ["ACME"], "مدين": [100.0], "دائن": [None]}
    )
    screen = BankScreen("light")
    screen.show_statement_report(analyse_bank_statement(frame))
    text = screen._summary.text()
    assert "من 0.00 إلى 0.00" not in text, text
    assert "مفيش عمود رصيد" in text, text


def test_a_statement_with_a_balance_column_still_says_the_range() -> None:
    """الطرف التاني: لما فيه عمود رصيد، «من كام لكام» بيفضل موجود."""
    import polars as pl
    from omni.analysis.bank_statement import analyse_bank_statement

    frame = pl.DataFrame(
        {
            "التاريخ": ["2026-01-02", "2026-01-03"],
            "البيان": ["ACME", "SALARY"],
            "مدين": [100.0, None],
            "دائن": [None, 500.0],
            "الرصيد": [1000.0, 600.0],
        }
    )
    screen = BankScreen("light")
    screen.show_statement_report(analyse_bank_statement(frame))
    text = screen._summary.text()
    assert "من 900.00 إلى 600.00" in text, text
    assert "مفيش عمود رصيد" not in text


@pytest.mark.xfail(strict=True, reason="DF-306: رقم الحساب مش بيتقري من مسار PDF")
def test_a_pdf_statement_carries_its_account_number(tmp_path: Path) -> None:
    """كشف PDF فيه رقم حساب في ترويسته: لازم يوصل للشاشة، مش يفضل فاضي."""
    from omni.imports.statement import read_statement_details

    pdf = tmp_path / "statement.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")  # مفيش قارئ بيرجّع رقم حساب من PDF لسه
    _fmt, _rows, account, _opening = read_statement_details(pdf)
    assert account is not None, "مفيش رقم حساب من PDF"


def test_a_refused_file_clears_the_account_line_of_the_statement_before_it(
    tmp_path: Path,
) -> None:
    """كشف سليم بعده ملف مش كشف: رقم الحساب القديم مايفضلش على الشاشة.

    ده اللي السطر اتبنى عشان يمنعه — رقم حساب مستند مش اللي على الشاشة.
    (مراجعة ٢٩ ديسمبر: `open_statement` كان بيرفض من غير `_show_details()`.)
    """
    screen = BankScreen("light")
    assert screen.open_statement(_statement(tmp_path))
    assert "EG38" in screen.details_text()

    not_a_statement = tmp_path / "invoice.txt"
    not_a_statement.write_text("ده ملف فاتورة، مش كشف حساب.\n", encoding="utf-8")
    assert screen.open_statement(not_a_statement) is False
    assert "مرفوض" in screen.info_text()
    assert screen.details_text() == ""


def test_the_open_button_clears_the_account_line_when_the_next_file_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الزرار الحقيقي «افتح كشف»، مرتين: كشف سليم بعده ملف مرفوض.

    نفس مسار المستخدم: كشف CAMT سليم → السطر بيقول رقم الحساب. بعدها ملف مش
    كشف من نفس الزرار → الشاشة بتقول «مرفوض»، والسطر **لازم** يفضى. ده البند
    اللي المراجعين لقوه: رقم حساب مستند مش اللي على الشاشة (٢٩ ديسمبر ٢٠٢٦).
    """
    from PySide6.QtWidgets import QFileDialog

    screen = BankScreen("light")
    good = _statement(tmp_path)
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(good), ""))
    )
    screen._open.click()
    assert "EG38" in screen.details_text()

    junk = tmp_path / "not-a-statement.xml"
    junk.write_text("<root><nothing/></root>", encoding="utf-8")
    monkeypatch.setattr(
        QFileDialog, "getOpenFileName", staticmethod(lambda *a, **k: (str(junk), ""))
    )
    screen._open.click()
    assert "مرفوض" in screen.info_text()
    assert screen.details_text() == ""
