"""خطوط التقرير: التطبيق بيرجّع الوش الصح، والتحويل بيروح للخط اللي إحنا عايزينه.

السبب (رن `50048612445`): الـPDF المصدَّر على ويندوز كان مستخرجه بيقول
«ال بنندة» بدل «البند» و«ةصففح» بدل «صفحة» — طبقة نص عربية مكرّرة الحروف.
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

import pytest

from omni.reporting import fonts, pdf


def test_the_report_asks_for_the_font_the_app_ships() -> None:
    """الخط المطلوب هو IBM Plex Sans Arabic، مش خط النظام."""
    assert (fonts.FONT_DIR / "IBMPlexSansArabic-Regular.ttf").exists(), (
        "خط التقرير مش في الحزمة، فالتقرير هيرجع لخط النظام"
    )
    assert fonts.report_font() == fonts.REPORT_FONT


def test_a_package_without_the_font_falls_back_instead_of_breaking(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """لو الخط مش موجود في الحزمة، التقرير بيكمل بخط احتياطي مش بيموت."""
    monkeypatch.setattr(fonts, "FONT_DIR", tmp_path)
    assert fonts.report_font() == fonts.FALLBACK_FONT


@pytest.mark.skipif(sys.platform == "win32", reason="بيمتحن سلوك غير ويندوز")
def test_installing_is_a_no_op_off_windows() -> None:
    """على لينكس مفيش تثبيت خطوط، والدالة بترجّع قايمة فاضية بلا استثناء."""
    assert fonts.ensure_report_fonts() == []


def test_installing_never_raises_when_the_font_dir_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """مفيش أي خط في أي مجلد: التثبيت بيرجّع قايمة فاضية ومبيرميش.

    الاتنين بيتظبّطوا: من DF-130 الخط بيتشحن جوّه الحزمة (`REPORT_FONT_DIR`)،
    فمجلد واحد ضايع مبقاش معناه «مفيش خط» — كان التست بيظبّط `FONT_DIR` بس
    ويفشل على ويندوز لأن الخط المشحون بيتسطّب فعلًا.
    """
    monkeypatch.setattr(fonts, "FONT_DIR", tmp_path / "nope")
    monkeypatch.setattr(fonts, "REPORT_FONT_DIR", tmp_path / "nope-either")
    assert fonts.ensure_report_fonts() == []


@pytest.mark.skipif(sys.platform != "win32", reason="التثبيت بيحصل على ويندوز بس")
def test_the_bundled_font_is_installed_even_when_the_legacy_dir_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الخط المشحون جوّه الحزمة بيتسطّب لوحده، من غير مجلد الخطوط القديم."""
    monkeypatch.setattr(fonts, "FONT_DIR", tmp_path / "nope")
    assert fonts.ensure_report_fonts() == ["NotoNaskhArabic-Regular"]


def test_the_export_installs_the_fonts_before_it_converts() -> None:
    """الترتيب: تثبيت الخطوط الأول، وبعدها التحويل."""
    source = inspect.getsource(pdf.to_pdf)
    install_at = source.find("ensure_report_fonts()")
    convert_at = source.find("find_converter(")
    assert install_at != -1, "to_pdf مبيندّيش ensure_report_fonts"
    assert convert_at != -1, "to_pdf مبيدوّرش على المحوّل"
    assert install_at < convert_at, "تثبيت الخطوط لازم يسبق اختيار المحوّل"
