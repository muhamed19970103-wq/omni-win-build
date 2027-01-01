"""فشل البدء لازم يوصل للمستخدم في نافذة، مش على stderr بس.

DF-158 (١٢ ديسمبر ٢٠٢٦): نسخة ويندوز بتتبني بلا كونسول، فالجملة العربية اللي كانت
بتتكتب على stderr مكانش فيه حد يشوفها — المستخدم بيدوس على ملف ومفيش أي حاجة
بتحصل. التست ده بيسأل السؤال اللي بيسأله المستخدم: النافذة طلعت؟ وفيها إيه؟
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
# النافذة في التست بتتعمل offscreen: الاختبار بيسأل «هل اتعرضت نافذة»، مش «هل فيه شاشة».
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni import desktop


def _broken_file(tmp_path: Path) -> Path:
    """ملف نصي بامتداد مصنف: القراءة بتفشل بخطأ مقصود بكود."""
    path = tmp_path / "broken.xlsx"
    path.write_text("this is not a spreadsheet\n", encoding="utf-8")
    return path


def test_a_failed_start_shows_a_window_with_the_reason(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shown: list[tuple[str, str]] = []
    def record(message: str, code: str) -> bool:
        shown.append((message, code))
        return True

    monkeypatch.setattr(desktop, "tell_the_user_failure", record)
    monkeypatch.setenv("OMNI_STARTUP_LOG", str(tmp_path / "startup.log"))
    code = desktop.main(["--file", str(_broken_file(tmp_path))])
    assert code == desktop.EXIT_FAILURE, f"الخروج كان {code} مش فشل"
    assert shown, "البرنامج وقف من غير ما يقول للمستخدم أي حاجة"
    message, failure_code = shown[0]
    assert message.strip(), "النافذة طلعت فاضية"
    assert failure_code.startswith("OMNI-"), f"مفيش كود في النافذة: {failure_code}"


def test_the_failure_is_in_the_log_as_well(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(desktop, "tell_the_user_failure", lambda *_args: True)
    log = tmp_path / "startup.log"
    monkeypatch.setenv("OMNI_STARTUP_LOG", str(log))
    desktop.main(["--file", str(_broken_file(tmp_path))])
    text = log.read_text(encoding="utf-8")
    assert desktop.FAILED_MARKER in text, "الفشل مش مسجّل في اللوج"
    assert "OMNI-" in text, "اللوج مفيهوش كود الخطأ"


def test_the_notice_uses_a_message_box_only_when_there_is_no_console(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """الصندوق للنسخة اللي بلا كونسول بس: `sys.stderr is None`.

    مسار فيه كونسول بيقرا الجملة من stderr وكود الخروج، وصندوق مودال عليه
    بيعلّق الرن — رن 0.1.57 التاني وقف ١٨٠ ثانية على MessageBoxW في السويت.
    """
    from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415

    seen: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *_args: seen.append(_args[-1]))

    # فيه كونسول: مفيش صندوق
    assert desktop.tell_the_user_failure("تعذّر قراءة المصنف", "OMNI-IO-010") is False
    assert seen == [], seen

    # بلا كونسول: صندوق، وفيه الكود
    monkeypatch.setattr(desktop.sys, "stderr", None)
    assert desktop.tell_the_user_failure("تعذّر قراءة المصنف", "OMNI-IO-010") is True
    assert seen, "مفيش صندوق رسالة اتعرض"
    assert "OMNI-IO-010" in seen[0], seen[0]


def test_the_environment_variable_stops_every_dialog(monkeypatch: pytest.MonkeyPatch) -> None:
    """`OMNI_NO_GUI_DIALOGS=1` بيقفل الصندوق حتى في نسخة بلا كونسول."""
    from PySide6.QtWidgets import QMessageBox  # noqa: PLC0415

    seen: list[str] = []
    monkeypatch.setattr(QMessageBox, "critical", lambda *_args: seen.append(_args[-1]))
    monkeypatch.setattr(desktop.sys, "stderr", None)
    monkeypatch.setenv("OMNI_NO_GUI_DIALOGS", "1")
    assert desktop.tell_the_user_failure("تعذّر قراءة المصنف", "OMNI-IO-010") is False
    assert seen == [], seen


def test_a_deliberate_failure_does_not_block_on_a_dialog(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الفشل المتعمّد بيرجع بكود الخروج فورًا، مش بيستنى حد يدوس OK."""
    from omni.core.exceptions import OmniError  # noqa: PLC0415

    def explode(_argv: list[str] | None = None) -> None:
        raise OmniError("تعذّر قراءة الملف", code="OMNI-IO-010")

    monkeypatch.setattr(desktop, "build_window", explode)
    monkeypatch.setenv("OMNI_STARTUP_LOG", str(tmp_path / "startup.log"))
    assert desktop.main(["--check"]) == desktop.EXIT_FAILURE
