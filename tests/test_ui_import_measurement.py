"""زرار «ملف قياس» في شاشة الاستيراد: معاينة قبل الاستيراد، ورفض بالمصري.

الزرار بيقرا الملف كملف قياس وبيعرض القنوات والتحذيرات **قبل** أي استيراد، ولو
الملف اترفض بيبان الكود ورسالته — مش traceback، ومش جدول فيه نص نتيجة.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni.branding.catalog import t
from omni.core.exceptions import OmniError
from omni.imports.service import ImportRequest, preview_measurement
from omni.ui.app import create_app
from omni.ui.shell.import_screen import ImportScreen

RUN = """Time,Flow (m3/h),Pressure (bar)
2026-01-05 08:00:00,12.5,2.10
2026-01-05 08:00:30,12.7,
2026-01-05 08:01:00,12.6,2.14
"""

RELATIVE = """time;value (V)
0;1.10
1;1.20
"""


@pytest.fixture(scope="module", autouse=True)
def app():
    """تطبيق واحد للملف كله."""
    return create_app([])


def _screen() -> ImportScreen:
    """الشاشة زي ما الشل بيبنيها: بقارئ القياس مربوط عليها."""

    def previewer(path: str) -> dict[str, object]:
        request = ImportRequest(path=Path(path), table_name="measurement")
        return preview_measurement(request).as_dict()

    return ImportScreen(measurement_previewer=previewer)


def test_the_button_is_on_the_screen_and_says_what_it_reads() -> None:
    """الزرار موجود واسمه من الكتالوج، مش نص محطوط في الكود."""
    screen = _screen()
    assert screen.measurement_button.text() == t("shell.import.measurement")
    assert screen.measurement_button.isEnabled()


def test_a_measurement_file_shows_its_channels_before_any_import(tmp_path: Path) -> None:
    """قناتين، صف لكل واحدة، والأعمدة اللي القارئ رجّعها."""
    path = tmp_path / "run.csv"
    path.write_text(RUN, encoding="utf-8")
    screen = _screen()
    screen.path_field.setText(str(path))
    payload = screen.request_measurement_preview()
    assert payload is not None
    assert screen.table.rowCount() == 2
    assert screen.table.columnCount() == 8
    assert screen.table.item(0, 0).text() == "Flow"
    assert screen.table.item(0, 1).text() == "m3/h"
    assert screen.table.item(1, 1).text() == "bar"


def test_the_warnings_are_shown_before_the_user_agrees(tmp_path: Path) -> None:
    """التحذيرات (وحدة ناقصة، خلية فاضية) بتظهر في سطر الملاحظات قبل الاستيراد."""
    path = tmp_path / "run.csv"
    path.write_text(RUN, encoding="utf-8")
    screen = _screen()
    screen.path_field.setText(str(path))
    screen.request_measurement_preview()
    notes = screen.notes.text()
    assert "اتجاهلت" in notes
    assert "٣" in notes or "3" in notes


def test_a_relative_time_says_it_is_relative(tmp_path: Path) -> None:
    """الوقت النسبي بيتقال في الملاحظات، مش بيتسكت عنه."""
    path = tmp_path / "relative.csv"
    path.write_text(RELATIVE, encoding="utf-8")
    screen = _screen()
    screen.path_field.setText(str(path))
    screen.request_measurement_preview()
    assert "نسبي" in screen.notes.text()


def test_a_refused_file_shows_the_code_and_the_words_not_a_traceback(tmp_path: Path) -> None:
    """ملف بلا عمود وقت: الكود ورسالته في الحالة، والجدول فاضي."""
    path = tmp_path / "no_time.csv"
    path.write_text("Flow,Pressure\n12.5,2.1\n12.7,2.2\n", encoding="utf-8")
    screen = _screen()
    screen.path_field.setText(str(path))
    payload = screen.request_measurement_preview()
    assert payload is None
    assert screen.preview is None
    assert screen.table.rowCount() == 0
    assert screen.notes.text() == ""
    status = screen.status.text()
    # DF-283: الكود وسم في آخر السطر بعد فاصل، والجملة العربية كاملة قبله.
    visible = status.strip("\u200e\u200f\u202a\u202b\u202c\u2066\u2069\u00a0 ")
    assert visible.endswith("OMNI-RDR-077"), status
    assert "عمود وقت" in status
    assert "Traceback" not in status
    assert "OMNI-RDR-077" in screen.status.toolTip()
    assert screen.kind_badge.text() == t("shell.import.refused")


def test_the_refusal_is_shown_for_a_bare_exception_from_the_reader(tmp_path: Path) -> None:
    """أي `OmniError` من القارئ بيوصل للشاشة كرسالة، مش كاستثناء بيوقع التطبيق."""

    def refusing(_path: str) -> dict[str, object]:
        raise OmniError("الملف مش نص منسّق", code="OMNI-RDR-077")

    screen = ImportScreen(measurement_previewer=refusing)
    screen.path_field.setText(str(tmp_path / "anything.csv"))
    assert screen.request_measurement_preview() is None
    visible = screen.status.text().strip("\u200e\u200f\u202a\u202b\u202c\u2066\u2069\u00a0 ")
    assert visible.endswith("OMNI-RDR-077"), screen.status.text()
    assert "OMNI-RDR-077" in screen.status.toolTip()


def test_a_screen_without_the_reader_says_so_instead_of_crashing() -> None:
    """نسخة مفيهاش قارئ قياس: رسالة، مش زرار بيوقع الشاشة."""
    screen = ImportScreen()
    screen.path_field.setText("anything.csv")
    assert screen.request_measurement_preview() is None
    assert screen.status.text() == t("shell.import.measurement_off")


def test_an_empty_path_asks_for_one() -> None:
    """مفيش مسار: بيطلب مسار، مش بيقرا حاجة."""
    screen = _screen()
    assert screen.request_measurement_preview() is None
    assert screen.status.text() == t("shell.import.need_path")


def test_a_reader_that_blows_up_says_so_instead_of_escaping_the_button(tmp_path: Path) -> None:
    """استثناء مش `OmniError` من قارئ القياس: سطر عربي، مش traceback ومش شاشة واقعة."""

    def exploding(_path: str) -> dict[str, object]:
        raise RuntimeError("محرك القراءة وقع")

    screen = ImportScreen(measurement_previewer=exploding)
    screen.path_field.setText(str(tmp_path / "anything.csv"))
    assert screen.request_measurement_preview() is None
    status = screen.status.text()
    assert status == t("shell.import.preview_failed", reason="محرك القراءة وقع")
    assert "Traceback" not in status


def test_a_preview_that_blows_up_says_so_instead_of_escaping_the_button(tmp_path: Path) -> None:
    """زرار «معاينة» بنفس القاعدة: أي استثناء بيوصل رسالة، والشاشة بتفضل شغالة."""

    def exploding(_path: str) -> dict[str, object]:
        raise ValueError("الملف مقفول بكلمة سر")

    screen = ImportScreen(previewer=exploding)
    screen.path_field.setText(str(tmp_path / "anything.xlsx"))
    assert screen.request_preview() is None
    assert screen.status.text() == t("shell.import.preview_failed", reason="الملف مقفول بكلمة سر")


# --------------------------------------------------------------- DF-234


def test_the_button_reads_off_the_interface_thread(tmp_path: Path) -> None:
    """قراءة بطيئة: الزرار بيتقفل، مؤشر بيدور، والشاشة بتفضل تستقبل أحداث.

    قبل DF-234 القراءة كانت بتمشي على خيط الواجهة، فالنافذة كلها بتتجمّد من غير
    أي علامة لحد ما الملف يخلص. دلوقتي القراءة على خيط تاني، والنتيجة بتوصل عن
    طريق إشارة، فالشاشة عمرها ما بتستنى.
    """
    import time  # noqa: PLC0415 - inside the test on purpose

    path = tmp_path / "run.csv"
    path.write_text(RUN, encoding="utf-8")

    def slow(where: str) -> dict[str, object]:
        time.sleep(0.4)
        request = ImportRequest(path=Path(where), table_name="measurement")
        return preview_measurement(request).as_dict()

    screen = ImportScreen(measurement_previewer=slow)
    screen.path_field.setText(str(path))
    assert screen.start_measurement_preview() is True
    # طول ما هي شغالة: الزرارين مقفولين، والمؤشر ظاهر، والحالة بتقول بتقرا.
    assert not screen.measurement_button.isEnabled()
    assert not screen.preview_button.isEnabled()
    assert screen.busy.isVisibleTo(screen)
    assert screen.status.text() == t("shell.import.measurement_running")
    assert screen.start_measurement_preview() is False  # مش قراءتين ورا بعض
    assert screen._measurement_runner.wait(10)
    app = create_app([])
    app.processEvents()
    # وبعد ما خلصت: النتيجة على الشاشة والزرار رجع يتفتح والمؤشر اختفى.
    assert screen.preview is not None
    assert screen.measurement_button.isEnabled()
    assert not screen.busy.isVisibleTo(screen)


def test_a_refusal_from_the_threaded_reader_lands_as_a_message(tmp_path: Path) -> None:
    """نفس الرفض على الخيط التاني: الكود والرسالة، والزرار يرجع يتفتح."""

    def refusing(_path: str) -> dict[str, object]:
        raise OmniError("الملف مش نص منسّق", code="OMNI-RDR-077")

    screen = ImportScreen(measurement_previewer=refusing)
    screen.path_field.setText(str(tmp_path / "anything.csv"))
    assert screen.start_measurement_preview() is True
    assert screen._measurement_runner.wait(10)
    app = create_app([])
    app.processEvents()
    visible = screen.status.text().strip("\u200e\u200f\u202a\u202b\u202c\u2066\u2069\u00a0 ")
    assert visible.endswith("OMNI-RDR-077"), screen.status.text()
    assert "OMNI-RDR-077" in screen.status.toolTip()
    assert screen.kind_badge.text() == t("shell.import.refused")
    assert screen.measurement_button.isEnabled()
