"""مفيش زرار ساكت: كل زرار في كل تاب، ضغطته بتعمل حاجة أو بتقول ليه مش شغالة.

العيب اللي الاختبار ده بيحرسه: محمد فتح «قرارات الصفوف»، الطابور فيه ٨ بنود
بأسبابها، وداس «قبول» و«رفض» — والطابور مااتغيّرش ولا ظهر أي كلام. الزرار كان
بيرجع بصمت: لا صف مختار، لا سبب مكتوب، ولا رسالة.

الاختبار بيمشي على النافذة الحقيقية مش على mock: بيبني نافذة كاملة بجدول فيه
بنود مراجعة، بيدور على كل زرار ظاهر ومفعّل في كل تاب، بيدوسه، وبيتأكد إن حاجة
حصلت: نوتِس، أو رسالة في شريط الحالة، أو تنقّل، أو حوار/قائمة اتفتحت، أو رقم
اتغيّر، أو الشاشة اتغيّرت بكسلات. ولو مفيش ولا واحدة، الاختبار بيسقط ويسمّي
الزرار والتاب.
"""

from __future__ import annotations

import os

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QEvent  # noqa: E402
from PySide6.QtWidgets import (  # noqa: E402
    QApplication,
    QDialog,
    QFileDialog,
    QInputDialog,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
)

from omni.ui.app import create_app, main_window  # noqa: E402
from omni.ui.grid import DuckTableModel  # noqa: E402

REASON = "الخلية فاضية في المصدر، والفاتورة الأصلية فيها القيمة"


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def _model() -> DuckTableModel:
    """جدول فيه بنود مراجعة (خلايا ناقصة ومبلغ شاذ) وأعمدة كفاية للمحرّكات."""
    frame = pd.DataFrame(
        {
            "finding": ["نقص مستندات", None, "   ", "مبلغ شاذ", None, "تاريخ خطأ", None, None],
            "amount": [1200.5, 350.0, None, 900.0, 10.0, 22.0, 1.0, 2.0],
            "date": ["2026-01-01"] * 8,
        }
    )
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


def _pump(rounds: int = 8) -> None:
    for _ in range(rounds):
        QApplication.processEvents()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@pytest.fixture
def window():
    """نافذة كاملة بالشِل، وشاشة القرارات مربوطة بالجدول."""
    win = main_window(_model(), dataset_label="اختبار الأزرار", with_shell=True)
    win.resize(1400, 950)
    win.show()
    _pump(20)
    if getattr(win.shell, "review_screen", None) is not None:
        win.shell.review_screen.set_model(win._model)
    _pump()
    yield win
    win.close()


def _effects(window) -> dict[str, object]:
    """كل اللي بيتغيّر لو زرار عمل حاجة: حوارات، نوتِس، تنقّل، أرقام، بكسل، نصوص."""
    shell = window.shell
    review = getattr(shell, "review_screen", None)
    return {
        # نسخة وقت القياس، مش نفس الليستة: الليستة المشتركة بتخلي الحالة
        # «قبل» و«بعد» واحد، فالاختبار مايشوفش أي حوار أو نوتِس.
        "dialogs": tuple(_DIALOGS),
        "menus": tuple(_MENUS),
        "notes": tuple(_NOTES),
        "tab": window.tabs.currentIndex(),
        "queue": len(review.items()) if review is not None else 0,
        "rows": window._model.rowCount(),
        "status": window.statusBar().currentMessage(),
        "pixels": bytes(window.grab().toImage().scaled(120, 80).constBits()),
        "texts": tuple(label.text() for label in window.findChildren(QLabel)),
        "focus": id(QApplication.focusWidget()),
        "popup": type(QApplication.activePopupWidget()).__name__
        if QApplication.activePopupWidget() is not None
        else "",
    }


_DIALOGS: list[str] = []
_MENUS: list[str] = []
_NOTES: list[str] = []


@pytest.fixture(autouse=True)
def no_blocking_ui(monkeypatch):
    """الحوارات والقوايم ما توقفش الاختبار: تتسجّل وترجع فورًا."""
    _DIALOGS.clear()
    _MENUS.clear()
    _NOTES.clear()
    monkeypatch.setattr(QDialog, "exec", lambda self, *a, **k: _DIALOGS.append(type(self).__name__) or 0)
    monkeypatch.setattr(
        QMenu, "exec", lambda self, *a, **k: _MENUS.append(type(self).__name__) or None
    )
    monkeypatch.setattr(QMenu, "popup", lambda self, *a, **k: _MENUS.append("popup"))
    monkeypatch.setattr(QMenu, "show", lambda self, *a, **k: _MENUS.append("show"))
    for name in ("getOpenFileName", "getSaveFileName", "getExistingDirectory", "getOpenFileNames"):
        monkeypatch.setattr(
            QFileDialog,
            name,
            staticmethod(lambda *a, _n=name, **k: _DIALOGS.append(f"QFileDialog.{_n}") or ("", "")),
        )
    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(
            QMessageBox,
            name,
            staticmethod(
                lambda *a, _n=name, **k: _DIALOGS.append(f"QMessageBox.{_n}")
                or QMessageBox.StandardButton.Ok
            ),
        )
    monkeypatch.setattr(
        QInputDialog, "getText", staticmethod(lambda *a, **k: _DIALOGS.append("QInputDialog") or ("", False))
    )
    yield


@pytest.fixture
def record_notes(window, monkeypatch):
    """كل نوتِس بيدخل مركز التنبيهات بيتسجّل، عشان نعرف الزرار قال حاجة."""
    push = window.shell.notifications.push
    monkeypatch.setattr(
        window.shell.notifications, "push", lambda text, tone="info": _NOTES.append(str(text)) or push(text, tone)
    )
    return _NOTES


def _visible_buttons(page) -> list[QPushButton]:
    """الأزرار اللي المستخدم بيشوفها ويقدر يدوسها.

    الزرار اللي عليه قايمة (`setMenu`) مش داخل: قايمته بتتفتح من غير أي نداء
    Python نقددر نسجّله، وعشان كده بيتأكد إنه بيفتح حاجة في تست لوحده.
    """
    return [
        button
        for button in page.findChildren(QPushButton)
        if button.isVisible()
        and button.isEnabled()
        and button.text().strip()
        and button.menu() is None
        # زرارين في «المحرّكات» ليهم تستين مخصصين تحت: التصدير (بيقول سببه
        # لما مفيش نتيجة) وتحميل الكشف (بيفتح حوار اختيار ملف). الحوارات في
        # المسح العام بترجع فاضية، فبيتحسبوا ساكتين غلط.
        and button.objectName() not in {"exportEngineResult", "loadStatement"}
    ]


def test_no_button_in_any_tab_is_silent(window, record_notes) -> None:
    """كل زرار ظاهر ومفعّل: ضغطته بتغيّر حاجة أو بتقول سببها."""
    shell = window.shell
    silent: list[str] = []
    checked = 0
    for index in range(window.tabs.count()):
        page = window.tabs.widget(index)
        window.tabs.setCurrentIndex(index)
        _pump()
        for button in _visible_buttons(page):
            checked += 1
            _DIALOGS.clear()
            _MENUS.clear()
            _NOTES.clear()
            before = _effects(window)
            button.click()
            _pump(5)
            after = _effects(window)
            if after != before:
                continue
            silent.append(f"{window.tabs.tabText(index)} · «{button.text()}»")
    assert checked > 20, f"الاختبار مش بيلاقي أزرار (لقى {checked}) — مش بيقيس حاجة"
    assert silent == [], "أزرار ساكتة: " + " | ".join(silent)


def test_accept_without_a_row_says_pick_a_row(window, record_notes) -> None:
    """«قبول» بلا صف مختار: يقول اختار صف، ومابيسجّلش قرار على صف عشوائي."""
    review = window.shell.review_screen
    before = len(review.items())
    review._reason.edit.setText(REASON)
    review._accept.click()
    _pump()
    assert len(review.items()) == before, "القرار اتسجّل على صف مااختاروش المستخدم"
    assert review.reason_text() == REASON, "السبب اللي كتبه المستخدم اتمسح"
    assert _NOTES, "الزرار ماقالش للمستخدم إنه لازم يختار صف"


def test_reject_without_a_row_says_pick_a_row(window, record_notes) -> None:
    """«رفض» بلا صف مختار: نفس الرسالة، ومفيش قرار."""
    review = window.shell.review_screen
    before = len(review.items())
    review._reason.edit.setText(REASON)
    review._reject.click()
    _pump()
    assert len(review.items()) == before
    assert _NOTES, "الزرار ماقالش للمستخدم إنه لازم يختار صف"


def test_accept_needs_no_reason_at_all(window, record_notes) -> None:
    """القبول بصف مختار وبلا سبب: ينفّذ فورًا — المحاسب بيقبل ٨ صفوف من ٨."""
    review = window.shell.review_screen
    before = len(review.items())
    review._reason.edit.clear()
    review._table.view.setCurrentIndex(review._table.view.model().index(0, 0))
    _pump()
    review._accept.click()
    _pump()
    assert len(review.items()) == before - 1, "القبول محتاج سبب لسه — ده الاحتكاك اللي محمد شكا منه"
    assert review.log()[-1].reason, "القرار اتسجّل بلا أي نص في السجل"


def test_reject_needs_a_reason_and_says_so(window, record_notes) -> None:
    """الرفض بلا سبب: يرفض التنفيذ ويقول اكتب سبب الرفض، ويوديه على الحقل."""
    review = window.shell.review_screen
    before = len(review.items())
    review._reason.edit.clear()
    review._table.view.setCurrentIndex(review._table.view.model().index(0, 0))
    _pump()
    review._reject.click()
    _pump()
    assert len(review.items()) == before, "اترفض بند من غير سبب مكتوب"
    assert _NOTES, "الزرار ماقالش للمستخدم إن الرفض محتاج سبب"


def test_accept_with_a_row_takes_it_out_and_counts_down(window, record_notes) -> None:
    """«قبول» على صف مختار: البند يتشال، العدد ينقص، والقرار يتسجّل."""
    review = window.shell.review_screen
    before = len(review.items())
    chosen = review.items()[0]
    review._table.view.setCurrentIndex(review._table.view.model().index(0, 0))
    review._reason.edit.setText(REASON)
    _pump()
    review._accept.click()
    _pump()
    assert len(review.items()) == before - 1, "البند ماتشالش من الطابور"
    # رقم الصف اللي بيتسجّل هو رقم الصف في الجدول (يبدأ من 1)، مش ترتيبه في
    # الطابور: البند الأول في الطابور ممكن يكون صف ٢ في الملف.
    assert review.last_decided_row() == chosen.row + 1, "الصف اللي اتقرر عليه مش هو المختار"
    assert _NOTES, "مفيش تأكيد للمستخدم إن القرار اتسجّل"


def test_reject_works_the_same_way(window, record_notes) -> None:
    """«رفض» على صف مختار: البند يتشال برضه، والقرار يتسجّل كرفض."""
    review = window.shell.review_screen
    before = len(review.items())
    review._table.view.setCurrentIndex(review._table.view.model().index(0, 0))
    review._reason.edit.setText(REASON)
    _pump()
    review._reject.click()
    _pump()
    assert len(review.items()) == before - 1


def test_the_ribbon_accept_button_decides_on_the_same_queue(window, record_notes) -> None:
    """زرار «قبول» في الشريط بيقرر على نفس الطابور، مش على قايمة تانية."""
    shell = window.shell
    review = shell.review_screen
    review._table.view.setCurrentIndex(review._table.view.model().index(0, 0))
    review._reason.edit.setText(REASON)
    _pump()
    before = len(review.items())
    shell._on_ribbon_command("accept")
    _pump()
    assert len(review.items()) == before - 1, "زرار الشريط مالمسش طابور الشاشة"


def test_a_menu_button_opens_a_real_menu(window) -> None:
    """الزرار اللي عليه قايمة: القايمة موجودة وفيها أوامر، مش زرار بلا وظيفة."""
    menus = [
        button
        for index in range(window.tabs.count())
        for button in window.tabs.widget(index).findChildren(QPushButton)
        if button.menu() is not None
    ]
    assert menus, "مفيش زرار بقايمة — الاختبار مش بيقيس حاجة"
    for button in menus:
        assert button.menu().actions(), f"«{button.text()}» قايمته فاضية"


def test_engine_export_without_a_result_says_why(window, record_notes) -> None:
    """«حمّل كشف» قبل أي تشغيل: يقول شغّل محرّك الأول، مش يسكت."""
    engines = window.engines
    if engines._result is not None:
        pytest.skip("فيه نتيجة جاهزة في النافذة دي")
    engines.export_result()
    _pump()
    assert _NOTES, "زرار التصدير سكت بدل ما يقول إن مفيش نتيجة"


def test_the_statement_button_asks_for_a_file(window, record_notes) -> None:
    """«حمّل كشف» في المحرّكات بيفتح حوار اختيار ملف، مش زرار ساكت."""
    _DIALOGS.clear()
    window.engines.load_statement()
    _pump()
    assert any("QFileDialog" in name for name in _DIALOGS), f"مفيش حوار ملف: {_DIALOGS}"
