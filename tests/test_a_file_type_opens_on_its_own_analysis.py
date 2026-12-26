"""كل نوع ملف بيفتح على تحليل حقيقي من الجدول المستورد، مش تاب عام.

طلب محمد (فويس ١٩ ديسمبر، عبر الأب): «ميزان المراجعة · تحليل المصاريف · تحليل
الإيرادات · تحليل البنود · الفواتير والإقرارات · كشوف البنك · المستندات المفردة ·
العقود — كل نوع لازم يفتح على تحليل حقيقي من الجدول المستورد».

الميزان والكشف ليهم تستات لوحدهم (`test_a_trial_balance_file_opens_on_its_analysis`
و`test_a_bank_statement_file_opens_on_its_analysis`). هنا الخمسة التانية: كارت
النوع فوق شاشة التحليل، بأرقام محسوبة من نفس الجدول.

وكل نوع ليه كونترول سالب: رقم غلط في الملف لازم يطلع «مكسور/غير مطابق».
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import openpyxl

from omni.desktop import build_window

# التواريخ في التست بتتحسب من النهاردة، عشان «خلص» و«هيخلص» يبقوا ثابتين.
TODAY = datetime.now(UTC).date()


def _book(path: Path, rows: tuple[tuple[object, ...], ...]) -> Path:
    """مصنف من صفوف مكتوبة بالإيد — مفيش بيانات عميل حقيقية."""
    book = openpyxl.Workbook()
    sheet = book.active
    for row in rows:
        sheet.append(list(row))
    book.save(path)
    return path


def _open(path: Path) -> tuple[object, object]:
    _app, window, _facts = build_window(["--file", str(path)])
    return _app, window


def test_an_invoice_file_opens_on_the_analysis_with_its_own_numbers(tmp_path: Path) -> None:
    """فاتورة: الشيب بيقول النوع، والتاب التحليل، والكارت فيه مطابقة الضريبة."""
    path = _book(
        tmp_path / "فواتير.xlsx",
        (
            ("رقم الفاتورة", "التاريخ", "صافي", "ضريبة", "إجمالي"),
            ("INV-1", "2026-08-01", 1000.0, 140.0, 1140.0),
            ("INV-2", "2026-08-02", 2000.0, 280.0, 2290.0),
            ("", "2026-08-03", 500.0, 70.0, 570.0),
        ),
    )
    _app, window = _open(path)
    try:
        shell = window.shell
        assert "فاتورة" in shell.kind_chip.text()
        assert window.tabs.tabText(window.tabs.currentIndex()) == "التحليل"
        report = shell.analysis.kind_card.report
        assert report is not None
        assert report.counted == 3
        assert round(report.gross_total, 2) == 4000.00
        assert round(report.net_total, 2) == 3500.00
        assert round(report.tax_total, 2) == 490.00
        assert report.missing_number == 1
        # كونترول سالب: الفاتورة اللي إجماليها غلط بتطلع بالفرق.
        assert len(report.breaks) == 1
        assert report.breaks[0].reference == "INV-2"
        assert round(report.breaks[0].difference, 2) == 10.00
        assert "مكسور" in report.matching_sentence()
        # سطر الفلوس كان بيقول «مفيش عمود مبلغ في الجدول» وفيه ٣ أعمدة مبالغ
        # (صافي/ضريبة/إجمالي) — لأن «إجمالي» بلا «ال» مكانش معروف كاسم مبلغ.
        assert "مفيش عمود مبلغ" not in shell.analysis.summary()
    finally:
        window.close()


def test_contracts_open_on_the_analysis_and_a_finished_one_is_named(tmp_path: Path) -> None:
    """عقد: التواريخ والقيم من الجدول، والعقد اللي خلص بيتسمّى."""
    path = _book(
        tmp_path / "عقود.xlsx",
        (
            ("رقم العقد", "الطرف التاني", "تاريخ النهاية", "قيمة العقد"),
            ("C-1", "شركة أ", (TODAY - timedelta(days=10)).isoformat(), 100000.0),
            ("C-2", "شركة ب", (TODAY + timedelta(days=200)).isoformat(), 50000.0),
        ),
    )
    _app, window = _open(path)
    try:
        report = window.shell.analysis.kind_card.report
        assert report is not None
        assert report.counted == 2
        assert round(report.total_value, 2) == 150000.00
        # كونترول سالب: العقد اللي نهايته عدّت بيتحسب «خلص»، مش يتعدّى.
        assert report.expired == ("C-1",)
        assert report.expiring == ()
        assert "C-1" in report.dates_sentence()
    finally:
        window.close()


def test_line_items_open_on_the_analysis_with_balances_and_aging(tmp_path: Path) -> None:
    """بنود: مدين ودائن وأعمار، والإشارة المقلوبة بتطلع بالصف."""
    path = _book(
        tmp_path / "بنود.xlsx",
        (
            ("اسم البند", "البيان", "التاريخ", "مدين", "دائن"),
            ("أ", "إيجار", (TODAY - timedelta(days=10)).isoformat(), 1000.0, 0.0),
            ("ب", "كهرباء", (TODAY - timedelta(days=200)).isoformat(), 500.0, 0.0),
            ("ج", "مرتجع", (TODAY - timedelta(days=5)).isoformat(), -100.0, 0.0),
            ("د", "صيانة", (TODAY - timedelta(days=20)).isoformat(), 250.0, 0.0),
        ),
    )
    _app, window = _open(path)
    try:
        report = window.shell.analysis.kind_card.report
        assert report is not None
        assert round(report.debit_total, 2) == 1650.00
        assert round(report.net, 2) == 1650.00
        assert report.aging.get("0-30") == 1350.00  # 1000 + 100 + 250 (المبلغ المطلق)
        assert report.aging.get("أكثر من 90") == 500.00
        # كونترول سالب: المدين السالب بيتقال بصفه.
        assert len(report.abnormal) == 1
        assert "صف 3" in report.abnormal[0]
    finally:
        window.close()


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        (
            (
                ("البند", "التاريخ", "المبلغ"),
                ("إيجار", "2026-08-01", 5000.0),
                ("رواتب", "2026-08-02", 20000.0),
            ),
            "expense",
        ),
        (
            (
                ("بند الإيراد", "التاريخ", "المبلغ"),
                ("مبيعات", "2026-08-01", 9000.0),
                ("خدمات", "2026-08-02", 4000.0),
            ),
            "revenue",
        ),
    ],
)
def test_expenses_and_revenues_set_the_money_direction(
    tmp_path: Path, rows: tuple[tuple[object, ...], ...], expected: str
) -> None:
    """مصاريف/إيرادات: اتجاه تحليل الفلوس بيتظبط من النوع، والكارت بيتخفي."""
    path = _book(tmp_path / "فلوس.xlsx", rows)
    _app, window = _open(path)
    try:
        analysis = window.shell.analysis
        assert analysis._money_direction == expected
        assert analysis.kind_card.report is None
    finally:
        window.close()


def test_a_plain_table_shows_no_kind_card(tmp_path: Path) -> None:
    """ملف مش معروف نوعه: مفيش كارت، والشاشة ما بتتقلبش."""
    path = _book(tmp_path / "عادي.xlsx", (("ملاحظة", "قيمة"), ("سطر أول", 1)))
    _app, window = _open(path)
    try:
        assert window.shell.analysis.kind_card.report is None
        assert window.shell.analysis.kind_card.text() == ""
    finally:
        window.close()


def test_a_one_row_document_is_read_as_a_single_document(tmp_path: Path) -> None:
    """شيك: سطر واحد بمبلغ بيتقرا مستند مفرد، ونوعه من نصه مش من اسم الملف."""
    path = _book(
        tmp_path / "شيك.xlsx",
        (
            ("رقم الشيك", "التاريخ", "المبلغ", "اسم المستفيد", "البيان"),
            ("CH-901", "2026-12-10", 15000.0, "شركة النور", "شيك بمبلغ الإيجار"),
        ),
    )
    _app, window = _open(path)
    try:
        report = window.shell.analysis.kind_card.report
        assert report is not None
        assert report.kind == "شيك"
        assert report.number == "CH-901"
        assert round(report.amount, 2) == 15000.00
        assert report.party == "شركة النور"
        assert "15,000.00" in report.headline()
    finally:
        window.close()


def test_a_two_row_table_is_not_a_single_document(tmp_path: Path) -> None:
    """كونترول سالب: سطرين مش مستند مفرد، حتى لو فيه مبلغ وتاريخ."""
    path = _book(
        tmp_path / "سطرين.xlsx",
        (
            ("رقم الشيك", "التاريخ", "المبلغ"),
            ("CH-901", "2026-12-10", 15000.0),
            ("CH-902", "2026-12-11", 2500.0),
        ),
    )
    _app, window = _open(path)
    try:
        report = window.shell.analysis.kind_card.report
        assert not (report is not None and getattr(report, "kind", "") in {"شيك", "إيصال"})
    finally:
        window.close()


def test_opening_a_workbook_does_not_claim_the_sheet_was_swapped(tmp_path: Path) -> None:
    """فتح مصنف عادي ما بيقولش «فتحتلك ورقة بدلها» — مفيش ورقة اتطلبت أصلًا.

    اللي حصل في مراجعة 0.1.23: ملف عادي (٣ صفوف) طلع سطر «الورقة «بيانات» فيها
    عنوان بس — فتحتلك «بيانات» بدلها»، والورقة هي هي.
    """
    path = _book(
        tmp_path / "عادي2.xlsx",
        (("ملاحظة", "قيمة"), ("سطر أول", 1), ("سطر تاني", 2)),
    )
    _app, window, _facts = build_window(["--file", str(path)])
    try:
        # نفس المسار اللي الشاشة بتقرا منه، بالحرف: فتح من غير ورقة مطلوبة.
        prepared = window.prepare_load(path, sheet=None)
        assert prepared["sheet"] == "Sheet"
        # مفيش ورقة اتطلبت، فمفيش «بدّلتلك» — الرسالة دي كانت بتطلع هنا.
        assert prepared["sheet_substituted"] is False
    finally:
        window.close()


def test_eta_invoice_column_names_are_read_as_a_net_column(tmp_path: Path) -> None:
    """أسماء ETA: «قبل الضريبة · ض.ق.م · إجمالي الفاتورة» — نفس اللي بيطلع من ETA.

    الكود كان بيعرف «الصافي قبل الضريبة» و«المبلغ قبل الضريبة» بس، فملف ETA
    بأعمدة «قبل الضريبة» مكانش بيتقرا خالص (`usable=False`) ومفيش كارت.
    """
    path = _book(
        tmp_path / "فواتير-eta.xlsx",
        (
            ("رقم الفاتورة", "التاريخ", "قبل الضريبة", "ض.ق.م", "إجمالي الفاتورة"),
            ("ETA-1", "2026-08-01", 1000.0, 140.0, 1140.0),
            ("ETA-2", "2026-08-02", 2000.0, 280.0, 2280.0),
        ),
    )
    _app, window = _open(path)
    try:
        report = window.shell.analysis.kind_card.report
        assert report is not None, "ملف ETA بأسماء أعمدة ETA مطلعش كارت"
        assert report.usable is True
        assert report.roles["net"] == "قبل الضريبة"
        assert round(report.net_total, 2) == 3000.00
        assert round(report.tax_total, 2) == 420.00
        assert round(report.gross_total, 2) == 3420.00
        assert report.balanced is True
    finally:
        window.close()


@pytest.mark.parametrize(
    ("rows", "kind"),
    [
        (
            (
                ("رقم الإيصال", "التاريخ", "المبلغ", "الاسم", "البيان"),
                ("REC-77", "2026-03-01", 4500.0, "شركة النور", "إيصال استلام"),
            ),
            "إيصال",
        ),
        (
            (
                ("رقم الشيك", "التاريخ", "المبلغ", "اسم المستفيد", "البيان"),
                ("CH-901", "2026-12-10", 15000.0, "شركة النور", "شيك بمبلغ الإيجار"),
            ),
            "شيك",
        ),
    ],
)
def test_a_single_document_that_the_classifier_cannot_name_still_gets_its_card(
    tmp_path: Path, rows: tuple[tuple[object, ...], ...], kind: str
) -> None:
    """إيصال وشيك: المصنّف بيقول `unknown`، والكارت لازم يظهر والتاب يفتح عليه.

    الكارت كان بيتحط في تاب «التحليل» والشاشة فاضلة على «البيانات»، فالمستخدم
    ما كانش بيشوفه. دلوقتي المستند المفرد بيفتح على تاب التحليل بكارتّه.
    """
    path = _book(tmp_path / f"{kind}.xlsx", rows)
    _app, window = _open(path)
    try:
        shell = window.shell
        report = shell.analysis.kind_card.report
        assert report is not None, f"{kind}: مفيش كارت"
        assert report.kind == kind
        assert report.usable is True
        assert window.tabs.tabText(window.tabs.currentIndex()) == "التحليل"
        # DF-285: «التحليل» بيتفتح، ومكانه في الشريط ما بيتغيّرش.
        assert window.tabs.tabText(window.tabs.currentIndex()) == "التحليل"
        assert window.tabs.tabText(0) == "الرئيسية"
    finally:
        window.close()


def test_a_receipt_with_a_title_row_still_gets_its_card(tmp_path: Path) -> None:
    """إيصال بصف عنوان فوق البيانات: المستند لسه واحد، والكارت بيظهر."""
    path = _book(
        tmp_path / "إيصال-بعنوان.xlsx",
        (
            ("إيصال استلام", None, None, None, None),
            ("رقم الإيصال", "التاريخ", "المبلغ", "الاسم", "البيان"),
            ("REC-77", "2026-03-01", 4500.0, "شركة النور", "إيصال استلام"),
        ),
    )
    _app, window = _open(path)
    try:
        report = window.shell.analysis.kind_card.report
        assert report is not None, "إيصال بصف عنوان مطلعش كارت"
        assert report.usable is True
        assert report.number == "REC-77"
        assert round(report.amount, 2) == 4500.00
    finally:
        window.close()


def test_a_three_row_text_table_is_not_a_single_document(tmp_path: Path) -> None:
    """كونترول سالب: ٣ صفوف نص مش مستند — مفيش مبلغ، فمفيش كارت."""
    path = _book(
        tmp_path / "نص.xlsx",
        (("ملاحظة", "قيمة"), ("سطر أول", "أ"), ("سطر تاني", "ب")),
    )
    _app, window = _open(path)
    try:
        assert window.shell.analysis.kind_card.report is None
    finally:
        window.close()
