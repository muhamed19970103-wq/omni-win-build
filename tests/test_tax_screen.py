"""شاشة الضريبة موصولة بالنافذة: تاب، ومدخل، وناتج، وتصدير بملفاته.

الاختبارات دي بتقيس اللي محمد بيشوفه ويلمسه، مش الدالة لوحدها: النافذة الحقيقية
بتفتح، «الضرائب» في الشريط الجانبي بتوصل للتاب، والحساب بيتعرض على الجدول،
والزرار بيكتب ملف وورد فيه الرقم — والحالة اللي البرنامج مش بيحسبها بتظهر
«مش محسوب — محتاج قرار» من غير رقم.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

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
