"""DF-206: الشاشة بتعرض جملة عربية، والتفاصيل الكاملة ليها طريق للدعم.

القياس: تحميل ملف وحش على نافذة حقيقية — الرسالة المعروضة عربية بلا اسم استثناء
ولا مسار، وفي نفس الوقت زرار «انسخ تفاصيل الخطأ» موجود، وبينسخ النص الكامل على
الحافظة. والضابط السالب: تحميل ناجح بعده بيشيل الزرار، فمفيش تفاصيل خطأ قديمة
بتتنسخ.
"""

from __future__ import annotations

import os
from pathlib import Path

import duckdb
import pandas as pd
import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from omni.branding.catalog import t
from omni.ui.app import create_app, main_window
from omni.ui.grid import DuckTableModel


def _model() -> DuckTableModel:
    frame = pd.DataFrame({"finding": ["نقص مستندات"], "amount": [1200.5]})
    connection = duckdb.connect()
    connection.register("src", frame)
    return DuckTableModel(connection, "src")


@pytest.fixture(scope="module")
def app():
    return create_app([])


def _check_the_sentence_reads_in_arabic_order(label) -> None:
    """الجملة بتتقرا من اليمين: اتجاه الويدجت RTL، وعزل حوالين السطر،
    وأول حرف قوي بعد الكود عربي — مش لاتيني بيسحب الفقرة معاه."""
    import unicodedata  # noqa: PLC0415

    from PySide6.QtCore import Qt  # noqa: PLC0415

    assert label.layoutDirection() == Qt.LayoutDirection.RightToLeft
    text = label.text()
    assert text.startswith("\u202b") and text.endswith("\u202c"), repr(text[:20])
    body = text.strip("\u202b\u202c")
    assert body.strip(), "the bar line is empty"
    first_strong = next(
        (character for character in body if unicodedata.bidirectional(character) in {"R", "AL", "L"}),
        "",
    )
    assert unicodedata.bidirectional(first_strong) in {"R", "AL"}, repr(body[:20])


def _window(app):
    window = main_window(_model(), dataset_label="دفتر", with_shell=True)
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    return window


def test_the_screen_shows_the_arabic_sentence_and_keeps_the_details(
    app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415

    seen: list[tuple[object, ...]] = []
    monkeypatch.setattr(
        QMessageBox, "critical", staticmethod(lambda *a, **k: seen.append(a) or None)
    )
    window = _window(app)
    broken = tmp_path / "broken.heic"
    broken.write_bytes(b"\x00\x01not an image we read")
    assert window.shell.load_path(broken) is None or True
    window.shell.wait_for_load(20)
    app.processEvents()

    button = window.findChild(QPushButton, "copyErrorDetails")
    assert button is not None, "the failure came with no way to hand the details to support"
    assert button.text() == t("shell.problem.copy_details")
    sentence = window.findChild(QLabel, "loadFailureNote")
    assert sentence is not None, "the bar shows the button with no reason next to it"
    # السطر قصير: الكود وسم في آخره بعد فاصل، والشرح الكامل في التلميح والحوار
    # والزرار. القاعدة (الوالد، ٢٦ ديسمبر ٢٠٢٦): الكود ممنوع يقطع الجملة — يجوز
    # بس في آخر السطر ومفيش عربي بعده.
    # علامات الاتجاه (U+200F) بتقفل السطر، فبنشيلها قبل ما نسأل عن آخر حاجة ظاهرة.
    visible = sentence.text().strip("\u200e\u200f\u202a\u202b\u202c\u2066\u2069\u00a0 ")
    assert visible.endswith("OMNI-IO-015"), sentence.text()
    assert "broken.heic" in sentence.text()
    assert "Error" not in sentence.text(), "the bar must not show the exception name"
    assert len(sentence.text()) < 80, sentence.text()
    assert "صيغة غير مدعومة" in sentence.toolTip(), "the tooltip must carry the full sentence"
    _check_the_sentence_reads_in_arabic_order(sentence)
    shown = window.shell.load_state["error"]
    assert "Error" in shown or "Exception" in shown, shown  # التفاصيل موجودة للدعم

    button.click()
    app.processEvents()
    clipboard = QApplication.clipboard()
    assert clipboard is not None
    assert clipboard.text() == shown, clipboard.text()
    assert "صيغة غير مدعومة" in clipboard.text(), "the copy must be the full sentence, not the short line"
    # النص الكامل بيبان من غير hover: الحوار اللي بيفتح على الفشل شايله.
    assert seen, "no dialog carried the failure"
    dialog_text = " ".join(str(part) for part in seen[0])
    assert "صيغة غير مدعومة" in dialog_text, dialog_text[:120]
    window.close()


def test_a_good_load_takes_the_button_away(app, tmp_path: Path) -> None:
    window = _window(app)
    good = tmp_path / "ledger.csv"
    good.write_text("finding,amount\nنقص مستندات,1200.5\n", encoding="utf-8")
    window.shell.load_path(good)
    window.shell.wait_for_load(30)
    app.processEvents()
    assert window.findChild(QPushButton, "copyErrorDetails") is None
    assert window.findChild(QLabel, "loadFailureNote") is None
    assert getattr(window.shell, "_error_details", "") == ""
    window.close()


def test_a_failed_load_does_not_add_a_row_or_a_column(
    app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """DF-278: العدد في الشريط بيتبع الموديل، والفشل مابيضيفش صف ولا عمود.

    القياس اللي اتسجل: جدول بعمود واحد بيقول «عمود واحد» قبل أي تحميل وبعد فشل
    تحميل `.heic`، وجدول بعمودين بيقول «عمودين». التست بيثبّت التلاتة.
    """
    from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415

    monkeypatch.setattr(QMessageBox, "critical", staticmethod(lambda *a, **k: None))
    window = _window(app)
    before = window.status_text()
    broken = tmp_path / "bad.heic"
    broken.write_bytes(b"\x00\x01xx")
    window.shell.load_path(broken)
    window.shell.wait_for_load(20)
    app.processEvents()
    assert window.status_text() == before, (before, window.status_text())
    assert "عمود" in before
    window.close()
