"""A crash leaves a file a person can send, not only a line in the startup log.

The startup log records that something failed. A hard crash (a segfault, an
aborted native call) never reaches the interpreter, so the log stays empty and
the person has nothing to attach. ``faulthandler`` writes the stack of every
thread when the process dies, and an unhandled exception writes one small text
file beside the log.

Nothing here starts the application: the module is called directly, and the
excepthook that uses it is checked by its own behaviour, not by running the app.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.security import crashdump
from omni.security.retention import ArtifactKind


def test_a_dump_carries_the_traceback_and_the_machine(tmp_path: Path) -> None:
    """الملف فيه التتبّع وإصدار بايثون والنظام — ده اللي بيتشحن لخدمة العملاء."""

    def fail() -> None:
        raise ValueError("قيمة غلط في اختبار")

    try:
        fail()
    except ValueError as error:
        written = crashdump.write_dump(ValueError, error, error.__traceback__, directory=tmp_path)
    assert written is not None
    assert written.is_file()
    text = written.read_text(encoding="utf-8")
    assert "ValueError" in text
    assert "قيمة غلط في اختبار" in text
    assert "python:" in text
    assert "platform:" in text
    assert written.name.startswith(crashdump.DUMP_PREFIX)


def test_a_dump_that_cannot_be_written_does_not_replace_the_error(tmp_path: Path) -> None:
    """لو المجلد مش قابل للكتابة، بترجع None ومابترميش — الخطأ الأصلي هو اللي بيظهر."""
    blocked = tmp_path / "blocked"
    blocked.write_text("not a folder", encoding="utf-8")
    assert crashdump.write_dump("SystemExit", None, None, directory=blocked) is None


def test_installing_the_fault_handler_returns_where_it_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Faulthandler بيتفعّل على ملف، والنداء التاني ما بيعملش حاجة."""
    # الحالة عالمية في الموديول: أي تست تاني نادى `desktop.main` قبله بيسيب
    # `_installed = True`، فالنداء الأول هنا بيرجّع None والسويت الكاملة تسقط
    # والتست لوحده بيعدّي (رن 53161920383، ١ يناير ٢٠٢٧).
    monkeypatch.setattr(crashdump, "_installed", False)
    monkeypatch.setattr(crashdump, "_handle", None)
    first = crashdump.install(tmp_path)
    assert first is not None
    assert first.name == "faulthandler.log"
    assert crashdump.install(tmp_path) is None


def test_the_fault_handler_file_is_closed_when_the_process_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """المقبض بيتسجّل للإغلاق عند الخروج، مش بيسيب الملف مفتوح.

    الرن الخامس على 0.1.57 (`53185293431`): ٨٧٥١ تست عدّوا، صفر فشل، والعملية
    رجعت بكود خروج غير صفر — `ResourceWarning` على `faulthandler.log` وقت
    الإغلاق، وpytest حوّله لخطأ في الجلسة لأن `filterwarnings = error`. الحارس
    ده بيثبت إن التسجيل موجود، فلو اتشال الرن بيرجع يسقط من غير سبب ظاهر.
    """
    registered: list[tuple[object, tuple[object, ...]]] = []

    def spy(function: object, *args: object) -> object:
        registered.append((function, args))
        return function

    monkeypatch.setattr(crashdump, "_installed", False)
    monkeypatch.setattr(crashdump, "_handle", None)
    monkeypatch.setattr(crashdump.atexit, "register", spy)
    assert crashdump.install(tmp_path) is not None
    assert [function for function, _args in registered] == [crashdump._close_at_exit]
    handle = registered[0][1][0]
    crashdump._close_at_exit(handle)
    assert handle.closed


def test_a_dump_without_an_exception_still_names_the_kind(tmp_path: Path) -> None:
    """انهيار من غير استثناء بايثون (إشارة) بيتكتب بنوعه، مش ملف فاضي."""
    written = crashdump.write_dump("SIGSEGV", None, None, directory=tmp_path)
    assert written is not None
    assert "kind: SIGSEGV" in written.read_text(encoding="utf-8")


@pytest.mark.parametrize("kind", ["SIGABRT", "SIGSEGV"])
def test_the_retention_policy_already_knows_this_artifact(kind: str, tmp_path: Path) -> None:
    """نوع الأثر موجود في سياسة الاحتفاظ، فالملفات دي مالهاش عمر لا نهائي."""
    assert ArtifactKind.CRASH_DUMP.value == "crash_dump"
    assert crashdump.write_dump(kind, None, None, directory=tmp_path) is not None
