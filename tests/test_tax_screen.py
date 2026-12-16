"""شاشة الضريبة موصولة بالنافذة: تاب، ومدخل، وناتج، وتصدير بملفاته.

الاختبارات دي بتقيس اللي محمد بيشوفه ويلمسه، مش الدالة لوحدها: النافذة الحقيقية
بتفتح، «الضرائب» في الشريط الجانبي بتوصل للتاب، والحساب بيتعرض على الجدول،
والزرار بيكتب ملف وورد فيه الرقم — والحالة اللي البرنامج مش بيحسبها بتظهر
«مش محسوب — محتاج قرار» من غير رقم.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QFileDialog

from omni.fiscal.taxcase import NOT_COMPUTED, cases
from omni.ui.shell.tax_screen import TaxScreen

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def app() -> QApplication:
    """A QApplication for the offscreen widget tests."""
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    return QApplication([])


@pytest.fixture
def screen(app: QApplication) -> TaxScreen:  # noqa: ARG001 - the app must exist first
    widget = TaxScreen("light", root=ROOT)
    widget.resize(1180, 760)
    return widget


@pytest.fixture(scope="module")
def window() -> Any:
    """نافذة واحدة على عينة حقيقية، للملف كله — نفس نمط اختبار مداخل الشريط."""
    from omni import desktop  # noqa: PLC0415 - inside the test on purpose

    built_app, built, facts = desktop.build_window(["--check"])
    built.shell._after_load(facts)
    built.show()
    for _ in range(3):
        built_app.processEvents()
    yield built
    built.close()


def test_the_tax_destination_opens_the_tax_tab(window: Any) -> None:
    """«الضرائب» في الشريط الجانبي بتفتح تاب الضريبة نفسه."""
    assert window.shell.navigate_side("tax") is True
    assert window.tabs.currentWidget() is window.shell.tax
    assert window.shell.side_nav.current() == "tax"


def test_the_window_carries_the_tax_screen_with_its_cases(window: Any) -> None:
    """التاب فيه البنود اللي الحزم بتقولها، مش قايمة مكتوبة في الشاشة."""
    assert window.shell.tax.case_picker.combo.count() == len(cases(ROOT))


def test_the_screen_lists_every_case_and_swaps_its_inputs(screen: TaxScreen) -> None:
    """كل بند بيعرض مدخلاته: مبلغ وتاريخ، واختيار لما البند محتاج اختيار."""
    assert screen.case_picker.combo.count() == len(cases(ROOT))
    screen.set_case("real_estate")
    assert set(screen.inputs()) == {"amount", "day", "disposal"}
    screen.set_case("vat_invoice")
    assert set(screen.inputs()) == {"value", "day", "rate_kind"}


def test_a_computed_case_shows_the_figure_and_its_source(screen: TaxScreen) -> None:
    """14% على 10,000 = 1,400.00، والمصدر والقانون مكتوبين على الشاشة."""
    screen.set_case("vat_invoice")
    screen.set_value("value", "10000")
    screen.set_value("day", "2026-12-12")
    outcome = screen.compute()
    assert outcome is not None
    assert outcome.tax == outcome.tax.quantize(1) / 100 * 100  # رقم، مش نص
    assert "1,400.00" in screen.rows[0]["tax"]
    assert "محسوب" in screen.rows[0]["status"]
    assert "المادة 3" in screen.legal.text()


def test_the_source_is_read_in_full_above_the_table_not_cut_in_a_cell(
    screen: TaxScreen,
) -> None:
    """المصدر القانوني كامل على الشاشة، مش مقصوص في خانة ٢٠٠ بكسل.

    عنوان زي «قرار وزير المالية رقم 405 لسنة 2018 بتحديد نسب الخصم تحت حساب
    الضريبة — الصفحة 2 من الوقائع المصرية العدد 195 تابع (ب)» في عمود أرضيته
    ٢٠٠ بكسل طلع «... 405 لسنة» على الشاشة: دليل مقصوص مش دليل. فالسطر اللي
    فوق الجدول بيحمله كامل بلف تلقائي، والعمود اتشال بدل ما يعيده ناقص.
    """
    screen.set_case("wht_contracting_and_supplies")
    screen.set_value("amount", "1000")
    screen.set_value("day", "2026-03-01")
    outcome = screen.compute()
    assert outcome is not None
    title = outcome.source.title_ar
    assert len(title) > 45  # العنوان اللي كان بيتقص
    assert "source" not in [column.key for column in screen.table.columns]
    assert title in screen.pack_line.text()
    assert screen.pack_line.wordWrap() is True
    assert outcome.pack in screen.pack_line.text()


def test_an_excluded_case_shows_no_figure_and_says_why(screen: TaxScreen) -> None:
    """DF-73 من الشاشة: التصرف المستبعد مابيعرضش صفر، بيعرض «مش محسوب»."""
    screen.set_case("real_estate")
    screen.set_value("amount", "1000000")
    screen.set_value("day", "2026-12-12")
    screen.set_value("disposal", "forced_sale")
    outcome = screen.compute()
    assert outcome is not None
    assert outcome.status == NOT_COMPUTED
    assert screen.rows[0]["tax"] == ""
    assert "مش محسوب" in screen.rows[0]["status"]
    assert "مش محسوب" in screen.notes.text() or "الحالة دي" in screen.notes.text()


def test_the_export_writes_the_report_with_its_evidence(screen: TaxScreen, tmp_path: Path) -> None:
    """التصدير بيكتب التقرير، وملف المدخلات، ونسخة المستند اللي النسبة منه."""
    screen.set_case("wht_services")
    screen.set_value("amount", "1000")
    screen.set_value("day", "2026-12-12")
    screen.compute()
    written = screen.export(tmp_path / "computation.docx")
    assert written is not None
    assert written.is_file()
    assert written.stat().st_size > 0
    names = {path.name for path in tmp_path.iterdir()}
    assert "computation-request.json" in names
    assert any(name.startswith("computation-evidence") for name in names)


def test_the_export_button_asks_for_a_path_and_writes_it(
    screen: TaxScreen, tmp_path: Path, monkeypatch: Any
) -> None:
    """الزرار بيسأل عن المكان ويكتب فيه — مفيش مسار مخفي."""
    target = tmp_path / "from-button.docx"
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", staticmethod(lambda *_args: (str(target), ""))
    )
    screen.set_case("wht_services")
    screen.set_value("amount", "1000")
    screen.set_value("day", "2026-12-12")
    screen.compute()
    assert screen.choose_export(".docx") == target
    assert target.is_file()


def test_an_export_without_a_computation_writes_nothing(screen: TaxScreen, tmp_path: Path) -> None:
    """مفيش حساب يعني مفيش ملف: التقرير مش بيتكتب من الذاكرة."""
    assert screen.export(tmp_path / "empty.docx") is None
    assert not (tmp_path / "empty.docx").exists()


def test_a_bad_amount_is_a_message_and_not_a_crash(screen: TaxScreen) -> None:
    """مبلغ مش رقم بيطلع رسالة على الشاشة، والجدول بيفضل فاضي."""
    screen.set_case("wht_services")
    screen.set_value("amount", "ألف")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is None
    assert screen.rows == []


def test_the_book_depreciation_screen_names_its_basis(window: Any) -> None:
    """DF-75: شاشة الإهلاك بتقول «دفتري» على العمود وعلى الكارت."""
    screen = window.shell.month_end
    columns = [column.title for column in screen._assets_table.columns]
    assert any("الأساس" in title for title in columns)
    assert "دفتري" in screen._assets_basis.text()
    assert "دفتري" in screen._assets_card.heading.text()


def test_changing_the_case_forgets_the_figure_it_was_computed_for(screen: TaxScreen) -> None:
    """نتيجة البند القديم مش بتفضل تحت عنوان بند جديد.

    dividend ثم اختيار vat_invoice من غير حساب كان بيسيب الملخص «الحساب جاهز:
    ضريبة توزيعات الأرباح — محسوب» والمادة والحزمة وصف الرقم على الشاشة، وكلهم
    تحت مدخلات بند تاني.
    """
    screen.set_case("vat_invoice")
    screen.set_value("value", "10000")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is not None
    assert screen.rows

    screen.set_case("dividend")
    assert screen.outcome is None
    assert screen.rows == []
    assert screen.legal.text() == ""
    assert screen.pack_line.text() == ""
    assert "الحساب" not in screen.summary.text() or "لسه" in screen.summary.text()


def test_export_refuses_a_figure_computed_for_another_case(
    screen: TaxScreen, tmp_path: Path
) -> None:
    """التصدير بيكتب الرقم اللي على الشاشة على المدخلات اللي أنتجته.

    بعد تغيير البند، التصدير بيمتنع ورسالة واضحة: تقرير فيه نتيجة بند على
    مدخلات بند تاني هو أسوأ من مفيش تقرير، وأي مراجع يعيد الحساب من الملف
    بيطلع رقم غير اللي على الورق.
    """
    screen.set_case("vat_invoice")
    screen.set_value("value", "1000")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is not None
    screen.set_case("dividend")
    # مفيش رقم يتصدّر بعد تبديل البند، فالتصدير بيمتنع — والملف مش بيتكتب.
    assert screen.export(tmp_path / "stale.docx") is None
    assert not (tmp_path / "stale.docx").exists()
    assert "مفيش حساب" in screen.notes.text()


def test_a_figure_shown_under_another_case_is_not_exported(
    screen: TaxScreen, tmp_path: Path
) -> None:
    """حتى لو الرقم وصل الشاشة من مسار تاني، مش بيتصدّر تحت بند مش بتاعه."""
    from omni.fiscal.taxcase import compute_case  # noqa: PLC0415 - the case is the point

    screen.set_case("vat_invoice")
    other = compute_case("dividend", {"amount": "5000", "day": "2026-12-12"}, root=ROOT)
    screen.show_outcome(other)
    assert screen.export(tmp_path / "crossed.docx") is None
    assert not (tmp_path / "crossed.docx").exists()
    assert "بند تاني" in screen.notes.text()


def test_the_exported_request_keeps_the_inputs_that_made_the_figure(
    screen: TaxScreen, tmp_path: Path
) -> None:
    """`-request.json` بيثبت المدخلات اللي اتولد منها الرقم، مش اللي على الشاشة دلوقتي."""
    import json  # noqa: PLC0415 - local to the check

    screen.set_case("vat_invoice")
    screen.set_value("value", "2000")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is not None
    written = screen.export(tmp_path / "kept.docx")
    assert written is not None
    request = json.loads((tmp_path / "kept-request.json").read_text(encoding="utf-8"))
    assert request["case_id"] == "vat_invoice"
    assert request["inputs"]["value"] == "2000"
    # الملف بيثبت الرقم كله: الوعاء والنسبة والنتيجة والمادة، مش النتيجة لوحدها
    for field in ("base", "rate", "tax"):
        assert request[field], field
    assert request["citation"]
    assert request["source_sha256"]


def test_a_bad_amount_says_what_is_wrong_and_not_that_export_failed(screen: TaxScreen) -> None:
    """مبلغ «abc» رسالته عن المبلغ، مش «التصدير ماحصلش».

    المسار ده حساب مش تصدير: الرسالة القديمة كانت بتقول للمستخدم إن التصدير
    ماحصلش وهو لسه بيحسب، والمفتاحين المخصصين (`shell.tax.error_input` و
    `shell.tax.error_amount`) كانوا في الكتالوج ومش مستخدمين.
    """
    screen.set_case("vat_invoice")
    screen.set_value("value", "abc")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is None
    message = screen.summary.text()
    assert "التصدير" not in message
    assert "المبلغ" in message


def test_a_case_the_program_does_not_compute_does_not_say_the_figure_is_ready(
    screen: TaxScreen,
) -> None:
    """«الحساب جاهز» على حالة مش محسوبة بتوعد برقم مش موجود.

    الحالة الوحيدة اللي البرنامج بيرفض يحسبها (توزيعات لشخص طبيعي مقيم) كانت
    بتطلع بنفس سطر «الحساب جاهز: … — مش محسوب»، وده تناقض في سطر واحد.
    """
    screen.set_case("dividend")
    screen.set_value("amount", "1000000")
    screen.set_value("day", "2026-09-01")
    outcome = screen.compute()
    assert outcome is not None
    assert not outcome.computed
    message = screen.summary.text()
    assert "الحساب جاهز" not in message
    assert "مش محسوبة" in message


# ------------------------------------------------------- the figures must show
@pytest.mark.parametrize(("width", "height"), [(1366, 768), (1440, 900), (1920, 1080)])
def test_the_figures_have_width_and_a_number_at_every_screen_size(
    screen: TaxScreen, width: int, height: int
) -> None:
    """الأساس والنسبة والضريبة بيبانوا على 1366 و1440 و1920.

    الأعمدة التلاتة كانت `kind="text"` فأرضيتهم صفر، والتوزيع كان بيحصل مرة
    واحدة على viewport لسه 66 بكسل: على 1440×900 طلعوا [48, 200, 0, 0, 0, 200]
    في 6 تشغيلات من 6، يعني الأرقام مش على الشاشة أصلًا.
    """
    screen.resize(width, height)
    screen.show()
    for _ in range(4):
        QApplication.processEvents()
    screen.set_case("vat_invoice")
    screen.set_value("value", "10000")
    screen.set_value("day", "2026-12-12")
    outcome = screen.compute()
    assert outcome is not None
    for _ in range(4):
        QApplication.processEvents()
    header = screen.table.view.horizontalHeader()
    keys = [column.key for column in screen.table.columns]
    figures = ("base", "rate", "tax")
    sizes = {key: header.sectionSize(keys.index(key)) for key in figures}
    assert all(size > 0 for size in sizes.values()), sizes
    # الأرضية نفسها هي العيب: عمود نصي أرضيته صفر، فالعمود بيقدر ينزل لصفر بكسل.
    for key in figures:
        column = next(column for column in screen.table.columns if column.key == key)
        assert screen.table._number_floor(column) > 0, key
    row = screen.rows[0]
    for key in figures:
        assert any(character.isdigit() for character in row[key]), (key, row[key])
    screen.close()


def test_the_columns_are_reshared_when_the_viewport_changes(
    screen: TaxScreen, monkeypatch: pytest.MonkeyPatch
) -> None:
    """التوزيع بيتنادى على تغيّر الـviewport، مش على تغيّر الويدجت بس.

    `resizeEvent` على الويدجت مش بيتنادى لما الـviewport الداخلي هو اللي يكبر
    (تاب بيتفتح، layout بيستقر)، وده اللي كان بيسيب الأعمدة على تقسيمة
    viewport = 66 بكسل.
    """
    calls: list[int] = []
    monkeypatch.setattr(screen.table, "_fit_columns", lambda: calls.append(1))
    QApplication.sendEvent(screen.table.view.viewport(), QEvent(QEvent.Type.Resize))
    assert calls, "the viewport resize must re-share the columns"


def test_the_row_number_is_shown_once(screen: TaxScreen) -> None:
    """الصف الأول كان بيتقرا «1 1»: عمود الترقيم + ترقيم الـvertical header."""
    screen.set_case("vat_invoice")
    screen.set_value("value", "10000")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is not None
    assert screen.table.view.verticalHeader().isVisible() is False
    assert screen.table.model.data(screen.table.model.index(0, 0)) == "1"


def test_the_rate_cell_shows_the_rate_and_not_a_dash(screen: TaxScreen) -> None:
    """عمود النسبة كان بيطلع «—» على الشاشة والملف مكتوب فيه 14.0%.

    `_shown` في العمود الرقمي بتحوّل النص اللي مش رقم لشرطة، والنسبة بقت نص
    منسّق («14.0%») فكانت بتختفي. الخلية بقت تعرض النص زي ما هو.
    """
    screen.set_case("vat_invoice")
    screen.set_value("value", "10000")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is not None
    keys = [column.key for column in screen.table.columns]
    rate = keys.index("rate")
    shown = screen.table.model.data(screen.table.model.index(0, rate))
    assert shown == "14.0%", shown
    assert shown != "—"


def test_the_base_keeps_its_two_decimals_on_the_screen(screen: TaxScreen) -> None:
    """الأساس كان «1,000,000» والملف «1,000,000.00» في نفس الصف اللي فيه 25,000.00.

    السبب: الفلوس كانت بتتستنتج من عنوان العمود، و«أساس» مش في كلمات الفلوس.
    العمودين بقوا `money=True` و`unit="EGP"` صريح.
    """
    screen.set_case("real_estate")
    screen.set_value("amount", "1000000")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is not None
    model = screen.table.model
    keys = [column.key for column in screen.table.columns]
    shown = {key: model.data(model.index(0, keys.index(key))) for key in ("base", "tax")}
    assert shown["base"] == "1,000,000.00", shown
    assert shown["tax"] == "25,000.00", shown


def test_a_bad_amount_says_it_in_arabic_only(screen: TaxScreen) -> None:
    """الرسالة كانت مخلوطة: «…: amount is not a number: 'abc'»."""
    screen.set_case("vat_invoice")
    screen.set_value("value", "abc")
    screen.set_value("day", "2026-12-12")
    assert screen.compute() is None
    text = screen.summary.text()
    assert "المبلغ مش رقم" in text, text
    assert "is not a number" not in text, text
    assert "amount" not in text, text


def test_a_broken_pack_says_it_in_arabic_without_the_raw_error(
    screen: TaxScreen, monkeypatch: pytest.MonkeyPatch
) -> None:
    """حزمة تالفة: العنوان عربي والملاحظة كانت إنجليزي خام بمسار مطلق."""
    import omni.ui.shell.tax_screen as module  # noqa: PLC0415 - patching the module the screen uses

    def explode(*_args: object, **_kwargs: object) -> list[Any]:
        raise ValueError(
            "Expecting ',' delimiter: line 12 column 3 (char 289) at /home/someone/omni/data/x.json"
        )

    monkeypatch.setattr(module, "cases", explode)
    assert screen.reload_cases() == 0
    notes = screen.notes.text()
    assert "/home/someone" not in notes, notes
    assert "Expecting" not in notes, notes
    assert any("\u0600" <= character <= "\u06ff" for character in notes), notes


def test_a_broken_pack_card_names_the_pack_and_the_next_step(
    screen: TaxScreen, monkeypatch: pytest.MonkeyPatch
) -> None:
    """العنوان والملاحظة كانوا نفس الجملة بالحرف، فالمستخدم مش عارف السبب ولا الخطوة."""
    import omni.ui.shell.tax_screen as module  # noqa: PLC0415 - patching the module the screen uses

    def explode(*_args: object, **_kwargs: object) -> list[Any]:
        raise ValueError(
            "Expecting ',' delimiter in config/packs/eg-vat-2026.json: line 1 column 14"
        )

    monkeypatch.setattr(module, "cases", explode)
    assert screen.reload_cases() == 0
    title = screen.summary.text()
    notes = screen.notes.text()
    # اسم الحزمة نفسه لازم يبان في العنوان (مش كلمة عامة).
    assert "«eg-vat-2026.json»" in title, title
    assert notes != title, (title, notes)
    assert "الخطوة" in notes, notes
    # والتفاصيل الخام في لوج بمسار مكتوب.
    assert "التفاصيل الخام في:" in notes, notes


@pytest.mark.skipif(
    sys.platform == "win32",
    reason=(
        "المسار على ويندوز بيبدأ بحرف محرك (C:\\...) مش بشرطة، والعرض نفسه سليم: "
        "اللف بـLRE/PDF في tax_screen.py واحد على كل المنصات — التست بيفترض مسار POSIX"
    ),
)
def test_x4_a_path_on_screen_reads_left_to_right(
    screen: TaxScreen, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """X4: المسار في كارت عربي كان بيتعرض مقلوبًا، فاللي بيبعته بيبعته غلط.

    الكارت بيترسم من اليمين، فـ`/home/x/logs/tax-packs.log` كان بيظهر والشرطة
    الأولى في الآخر. الحل: المسار بيتلف بعلامتي LRE/PDF (U+202A/U+202C) فيتقري
    من الشمال لليمين زي ما هو مكتوب.
    """
    import omni.ui.shell.tax_screen as module  # noqa: PLC0415 - patching the module the screen uses

    def explode(*_args: object, **_kwargs: object) -> list[Any]:
        raise ValueError("Expecting ',' delimiter: line 12 column 3 (char 289)")

    monkeypatch.setattr(module, "cases", explode)
    monkeypatch.setattr(module, "state_root", lambda: tmp_path)
    assert screen.reload_cases() == 0
    notes = screen.notes.text()
    assert "\u202a" in notes, notes
    assert "\u202c" in notes, notes
    start = notes.index("\u202a") + 1
    end = notes.index("\u202c")
    shown = notes[start:end]
    assert shown.startswith("/"), shown
    assert shown.endswith("tax-packs.log"), shown
