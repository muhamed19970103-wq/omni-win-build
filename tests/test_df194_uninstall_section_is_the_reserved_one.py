r"""DF-194: كود إزالة التثبيت لازم يكون في سكشن اسمه «Uninstall» بالحرف.

NSIS بيعرف كود الإزالة من اسم السكشن الحرفي `Uninstall`. الملف كان فيه
`Section "$(UNINSTALL_SECTION)"` — نص عربي — وNSIS شافه **سكشن تثبيت تاني**
فشغّله مع التثبيت: الأول نسخ الملفات، وبعدها السكشن ده مسح المجلد والسجل
والمختصرات. النتيجة: المثبّت بيرجع كود خروج 0، والمجلد موجود فاضي، والملف
التنفيذي مش موجود — ورنّين على ويندوز قالوا «not installed at C:\\Program Files\\OmniAnalyzer\\OmniAnalyzer.exe».

الحارس ده بيقرا الـ.nsi ويعدّ السكاشن: واحد بس للتثبيت، وواحد اسمه `Uninstall`.
"""

from __future__ import annotations

import re
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "packaging" / "installer.nsi"

_SECTION = re.compile(r"^Section\s+(?:\"([^\"]*)\"|(\S+))", re.M)


def _sections() -> list[str]:
    text = SCRIPT.read_text(encoding="utf-8")
    return [first or second for first, second in _SECTION.findall(text)]


def test_the_uninstaller_section_is_named_exactly_uninstall() -> None:
    names = _sections()
    assert "Uninstall" in names, f"مفيش سكشن اسمه Uninstall: {names}"


def test_there_is_exactly_one_install_section() -> None:
    names = _sections()
    install_sections = [name for name in names if name != "Uninstall"]
    assert len(install_sections) == 1, (
        f"عدد سكاشن التثبيت {len(install_sections)}: {install_sections} "
        "— أي سكشن زيادة بيتنفّذ وقت التثبيت"
    )
