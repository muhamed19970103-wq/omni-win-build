"""المثبّت اللي بيتبنى فعلاً بيتكلم عربي (DF-194).

`build-win.ps1` بينادي `packaging/installer.nsi`، والملف ده كان بيستخدم
`Page directory` و`Page instfiles` الخام — نصوص NSIS الافتراضية إنجليزي،
فالعميل بيعدي على «Next / Install / Cancel» قبل ما يفتح برنامج عربي.
"""

from __future__ import annotations

from pathlib import Path

PACKAGING = Path(__file__).resolve().parents[1] / "packaging"


def _installer() -> str:
    return (PACKAGING / "installer.nsi").read_text(encoding="utf-8")


def test_the_installer_loads_the_arabic_language() -> None:
    text = _installer()
    assert '!insertmacro MUI_LANGUAGE "Arabic"' in text, "المثبّت مابيحمّلش اللغة العربية"


def test_the_pages_are_the_localised_mui_pages() -> None:
    text = _installer()
    for page in ("MUI_PAGE_DIRECTORY", "MUI_PAGE_INSTFILES", "MUI_UNPAGE_CONFIRM"):
        assert f"!insertmacro {page}" in text, page
    # الصفحات الخام بتكتب نصوصها إنجليزي دايمًا.
    for raw in ("\nPage directory", "\nPage instfiles", "\nUninstPage "):
        assert raw not in text, raw


def test_the_sections_and_the_add_remove_entry_are_arabic() -> None:
    text = _installer()
    assert "$(INSTALL_SECTION)" in text
    assert "$(UNINSTALL_SECTION)" in text
    assert "${LANG_ARABIC}" in text
    assert '"Comments" "$(APP_DESCRIPTION)"' in text


def test_the_build_script_still_builds_this_installer() -> None:
    script = (PACKAGING / "build-win.ps1").read_text(encoding="utf-8")
    assert "packaging\\installer.nsi" in script
    assert "makensis" in script


def test_the_compiler_is_told_the_script_is_utf8() -> None:
    """makensis بيقرا الملف بكوپة ويندوز لو مفيش BOM ولا /INPUTCHARSET.

    الملف محفوظ UTF-8 بلا BOM، فمن غير الخيار ده كل حرف عربي بيتحول لبايتاته
    مقروءة غلط: رن 52357485091 طبع الوصف العربي في «البرامج والمميزات» على
    شكل Ø/Ù بدل الحروف. التحذيرات كانت صفر — يعني البوابة الحالية مابتمسكش ده.
    """
    script = (PACKAGING / "build-win.ps1").read_text(encoding="utf-8")
    assert '"/INPUTCHARSET"' in script and '"UTF8"' in script, (
        "build-win.ps1 بتبني المثبّت من غير /INPUTCHARSET UTF8"
    )
    workflow = (
        Path(__file__).resolve().parents[1] / ".github" / "workflows" / "public-build.yml"
    ).read_text(encoding="utf-8")
    assert "/INPUTCHARSET UTF8" in workflow, (
        "الوركفلو بينادي makensis من غير /INPUTCHARSET UTF8"
    )


def test_the_script_is_utf8_without_a_bom() -> None:
    """الملف لازم يفضل UTF-8 بلا BOM: ده اللي بيخلي /INPUTCHARSET UTF8 ضروري."""
    raw = (PACKAGING / "installer.nsi").read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "installer.nsi بقى فيه BOM — راجع سبب /INPUTCHARSET"
    raw.decode("utf-8")
