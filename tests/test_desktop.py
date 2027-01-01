"""The desktop entry point: it builds a real window from real data."""

from __future__ import annotations

import atexit
import os
import shutil

import pytest
from scripts.capture_shell import THEMES

pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from omni import __version__, desktop
from omni.branding.catalog import t
from omni.desktop import EXIT_OK, build_window, main


def test_check_builds_the_window_and_exits_cleanly(capsys) -> None:
    code = main(["--check"])
    assert code == EXIT_OK
    printed = capsys.readouterr().out
    assert __version__ in printed
    assert "دفتر أستاذ تجريبي" in printed


def test_tax_check_computes_one_known_case_from_the_bundled_packs(capsys) -> None:
    """The tax packs are data files: a build that dropped them still opens.

    ``--tax-check`` is the only question that proves the built app can read them,
    so it prints the figure and fails when it is not the one the stored pack
    gives: one million of profit at 22.5% is 225,000.00.
    """
    code = main(["--tax-check"])
    printed = capsys.readouterr().out
    assert code == EXIT_OK
    assert "tax case: corporate" in printed
    assert "tax=225000.00" in printed


def test_the_window_holds_the_sample_rows_and_tabs() -> None:
    _app, window, facts = build_window(["--check"])
    assert facts["rows"] == 36
    assert facts["columns"] == 6
    assert facts["tabs"] >= 4
    assert window.shell is not None
    assert window.shell.templates is not None
    assert window.shell.import_screen is not None
    window.close()


def test_it_opens_a_file_it_is_given(tmp_path) -> None:
    target = tmp_path / "ledger.csv"
    target.write_text("البند,المبلغ\nإيجار,12000\nرواتب,85000\n", encoding="utf-8")
    _app, window, facts = build_window(["--check", "--file", str(target)])
    assert facts["rows"] == 2
    assert facts["dataset"] == "ledger.csv"
    window.close()


def test_a_missing_file_is_refused(tmp_path) -> None:
    with pytest.raises(SystemExit, match="الملف غير موجود"):
        build_window(["--check", "--file", str(tmp_path / "ghost.csv")])


def test_an_unknown_sample_is_refused() -> None:
    with pytest.raises(SystemExit, match="مشروع نموذجي غير معروف"):
        build_window(["--check", "--sample", "لا-يوجد"])


def test_the_third_palette_is_refused_in_arabic() -> None:
    """الثيم التالت مش جاهز: السطر بيقولها بالعربي مش بيموت في design.check_mode.

    الثيم ده بيقع `--check` لأن مكتبة المكوّنات بترسم وضعين، وثيم بيوقع أسوأ من
    ثيم مش موجود. التوكنز بتاعته باقية في الشجرة لشغل تصميم بعدين.
    """
    with pytest.raises(SystemExit) as stopped:
        build_window(["--theme", "high_contrast", "--check"])
    assert "مش جاهز" in str(stopped.value)


def test_the_capture_shoots_every_drawable_theme() -> None:
    """التصوير بيصوّر كل وضع الشاشات بترسمه — التلاتة، مش اتنين (DF-120)."""
    assert THEMES == ("light", "dark", "high_contrast")


def test_a_file_named_on_the_command_line_reaches_every_screen(tmp_path) -> None:
    """ملف من سطر الأوامر يوصل للتحليل والمراجعة والفحص، مش الجدول بس.

    المسار ده هو اللي بيستخدمه اختصار ويندوز و«افتح بـ»، وكان بيبني النافذة
    مباشرة من غير ما ينادي خطوة ما بعد التحميل، فالتلات شاشات كانت بتقول
    «لا جدول مفتوح بعد» على ملف مفتوح.
    """
    path = tmp_path / "قيود.csv"
    path.write_text("العميل,المبلغ\nشركة النور,1250\nشركة النور,-900\n", encoding="utf-8")
    _app, window, _facts = build_window(["--file", str(path), "--check"])
    shell = window.shell
    assert shell.analysis.rows(), "التحليل لسه فاضي على ملف مفتوح"
    assert shell.analysis._summary_label.text() != t("shell.analysis.empty")
    assert shell.assurance._source is not None, "الفحص لسه من غير مصدر"
    assert shell.review_screen._model is not None, "المراجعة لسه من غير موديل"


def test_the_sample_folder_is_removed_when_the_program_exits(monkeypatch) -> None:
    """DF-116: `mkdtemp` لوحده كان بيسيب مجلد في Temp مع كل تشغيل."""
    registered: list[tuple[object, tuple[object, ...], dict[str, object]]] = []
    monkeypatch.setattr(
        atexit, "register", lambda fn, *args, **kwargs: registered.append((fn, args, kwargs))
    )
    directory = desktop._sample_directory()
    try:
        assert directory.is_dir()
        assert registered, "the sample folder is not registered for cleanup"
        function, args, kwargs = registered[0]
        assert function is shutil.rmtree
        assert args[0] == directory
        assert kwargs == {"ignore_errors": True}
    finally:
        shutil.rmtree(directory, ignore_errors=True)


def test_the_selftest_reports_ok_and_says_what_it_checked() -> None:
    """`--selftest` هو اللي الـworkflow بيسأله على الـexe المبني والمثبت."""
    assert desktop.report_selftest() == 0


def test_an_unexpected_failure_says_what_stopped_and_what_to_do(tmp_path, monkeypatch) -> None:
    """الرسالة العامة بتقول العملية والسبب ومكان السجل والخطوة اللي بعدها.

    «حصل خطأ غير متوقع، والتفاصيل في ملف السجل» كانت بتسيب المستخدم ماعنده
    أي فكرة عن اللي وقف ولا يعمل إيه (2026-12-20).
    """
    log = tmp_path / "startup.log"
    monkeypatch.setenv("OMNI_STARTUP_LOG", str(log))
    message = desktop.unexpected_message("حفظ التقرير")
    assert "حفظ التقرير" in message, "اسم العملية اللي وقفت"
    assert str(log) in message, "مكان السجل اللي فيه السبب"
    assert "ابعت" in message, "الخطوة اللي بعدها"
    assert "خطأ غير متوقع" not in message
