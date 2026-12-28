"""The installer authoring and the release tool, checked as files and as a program.

An MSI cannot be compiled on this machine (WiX refuses any ``Directory/@Name``
outside Windows), so what is checked here is everything that *can* be checked
here: that both authoring files parse, that each one installs where it says it
does, that neither of them can ever delete the user's data folder, that the build
script pins the WiX version it needs, and that the release tool produces a
manifest the product accepts and refuses one that was edited.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import pytest

ROOT = Path(__file__).resolve().parents[1]
WIX = ROOT / "packaging" / "wix"
NS = {"w": "http://wixtoolset.org/schemas/v4/wxs"}
MACHINE = WIX / "OmniAnalyzer.wxs"
PER_USER = WIX / "OmniAnalyzer-peruser.wxs"


def _tree(path: Path) -> ElementTree.Element:
    # The files are this repository's own authoring, not downloaded input.
    return ElementTree.parse(path).getroot()  # noqa: S314


def _package(path: Path) -> ElementTree.Element:
    package = _tree(path).find("w:Package", NS)
    assert package is not None
    return package


def test_both_authoring_files_are_well_formed_xml() -> None:
    for path in (MACHINE, PER_USER):
        assert _package(path).get("Name") is not None, path


def test_the_machine_wide_package_installs_under_program_files_and_registers_in_hklm() -> None:
    package = _package(MACHINE)
    assert package.get("Scope") == "perMachine"
    assert package.get("UpgradeCode") == "7f2b4c1e-9d3a-4b6e-8c5f-1a2b3c4d5e60"
    directories = [
        item.get("Id") for item in _tree(MACHINE).iter(f"{{{NS['w']}}}StandardDirectory")
    ]
    assert "ProgramFiles64Folder" in directories
    roots = {item.get("Root") for item in _tree(MACHINE).iter(f"{{{NS['w']}}}RegistryKey")}
    assert roots == {"HKLM"}
    searched = {item.get("Root") for item in _tree(MACHINE).iter(f"{{{NS['w']}}}RegistrySearch")}
    assert searched == {"HKCU"}  # the per-user copy this package refuses to sit beside


def test_the_per_user_package_installs_under_the_profile_and_registers_in_hkcu() -> None:
    package = _package(PER_USER)
    assert package.get("Scope") == "perUser"
    assert package.get("UpgradeCode") == "7f2b4c1e-9d3a-4b6e-8c5f-1a2b3c4d5e61"
    directories = [
        item.get("Id") for item in _tree(PER_USER).iter(f"{{{NS['w']}}}StandardDirectory")
    ]
    assert "LocalAppDataFolder" in directories
    roots = {item.get("Root") for item in _tree(PER_USER).iter(f"{{{NS['w']}}}RegistryKey")}
    assert roots == {"HKCU"}
    searched = {item.get("Root") for item in _tree(PER_USER).iter(f"{{{NS['w']}}}RegistrySearch")}
    assert searched == {"HKLM"}  # the machine-wide copy this package refuses to sit beside


def test_the_two_packages_are_different_products_and_cannot_upgrade_each_other() -> None:
    assert _package(MACHINE).get("UpgradeCode") != _package(PER_USER).get("UpgradeCode")


def test_a_newer_version_replaces_the_old_one_instead_of_stacking_beside_it() -> None:
    for path in (MACHINE, PER_USER):
        upgrade = _tree(path).find("w:Package/w:MajorUpgrade", NS)
        assert upgrade is not None, path
        assert upgrade.get("Schedule") == "afterInstallValidate"
        assert upgrade.get("AllowSameVersionUpgrades") == "yes"
        assert upgrade.get("DowngradeErrorMessage")


def test_neither_package_can_delete_the_users_data_folder() -> None:
    r"""The licence, the projects and the update history live in %LOCALAPPDATA%\OmniAnalyzer.

    An installer that names that folder in a component or a RemoveFolder would
    delete a customer's work on uninstall. It must appear nowhere in either file.
    """
    for path in (MACHINE, PER_USER):
        text = path.read_text(encoding="utf-8")
        assert "LocalAppDataFolder\\OmniAnalyzer" not in text
        assert "APPDATA}\\OmniAnalyzer" not in text
        for remove in _tree(path).iter(f"{{{NS['w']}}}RemoveFolder"):
            assert remove.get("Directory") != "OmniAnalyzer"


def test_the_uninstall_removes_the_install_folder_and_the_shortcut_folder() -> None:
    for path in (MACHINE, PER_USER):
        removals = {item.get("Id") for item in _tree(path).iter(f"{{{NS['w']}}}RemoveFolder")}
        assert "RemoveINSTALLFOLDER" in removals
        assert "RemoveProgramMenuDir" in removals


def test_every_file_of_the_build_is_harvested_from_the_pyinstaller_folder() -> None:
    for path in (MACHINE, PER_USER):
        files = list(_tree(path).iter(f"{{{NS['w']}}}Files"))
        assert len(files) == 1
        assert files[0].get("Include") == "!(bindpath.app)\\**"


def test_the_version_comes_from_the_build_not_from_the_file() -> None:
    for path in (MACHINE, PER_USER):
        assert _package(path).get("Version") == "$(var.Version)"


def test_the_installer_speaks_arabic_and_english() -> None:
    """P18-02: the shipped installer is the NSIS one, and it offers both languages.

    Arabic is declared first, so it is what an Arabic Windows opens with; the
    language screen lets an English user switch. Every string this file adds has
    to exist in both languages, or NSIS fails the build on the missing one.
    """
    script = (ROOT / "packaging" / "installer.nsi").read_text(encoding="utf-8")
    languages = re.findall(r'!insertmacro MUI_LANGUAGE "(\w+)"', script)
    assert languages == ["Arabic", "English"], languages

    custom = set(re.findall(r"LangString (\w+) \$\{LANG_", script))
    assert custom, "no custom strings found at all"
    for name in sorted(custom):
        for language in ("ARABIC", "ENGLISH"):
            assert re.search(rf"LangString {name} \$\{{LANG_{language}\}}", script), (
                f"{name} has no {language} text"
            )

    # وكل LangString لازم تكون **بعد** تحميل اللغة: makensis بيرفض لغة لسه ما
    # اتحمّلتش، بيرجّع تحذير 7025، ويحط النص على الإنجليزية (1033). 0.1.45 طلع
    # كده: المثبت اتكتب والجوب أخضر والنص العربي مكانش في الملف أصلًا.
    loaded_at = script.index('!insertmacro MUI_LANGUAGE "Arabic"')
    # وشاشة اختيار اللغة كمان: makensis بيبني قايمة اللغات في الماكرو ده، ولو
    # `.onInit` اتعرف قبله بتطلع بقايمة فاضية (رن 52277533084).
    on_init = script.find("Function .onInit")
    if on_init >= 0:
        assert on_init > loaded_at, ".onInit (MUI_LANGDLL_DISPLAY) comes before the languages load"
    for match in re.finditer(r"^LangString (\w+) \$\{LANG_(\w+)\}", script, re.MULTILINE):
        assert match.start() > loaded_at, (
            f"LangString {match.group(1)} ({match.group(2)}) comes before the language is loaded"
        )

    # و/LANG= لازم السكربت يقراه بنفسه: NSIS ماعندهوش خيار لغة أصلي (الرسمي /S
    # و/NCRC و/D بس)، فالتثبيت الصامت بياخد لغة ويندوز. من غير القراية دي مفيش
    # طريقة نثبت بيها إن النص العربي اتنفّذ فعلًا — رن 52334415844 طلب
    # /LANG=1025 وطلع الوصف إنجليزي لأن NSIS ماشافش الخيار أصلًا.
    assert '!include "FileFunc.nsh"' in script, "no FileFunc.nsh: /LANG= cannot be read"
    assert '${GetOptions} $R0 "/LANG=" $R1' in script, "the installer never reads /LANG="
    assert "StrCpy $LANGUAGE 1025" in script, "no Arabic language id for /LANG="
    assert "StrCpy $LANGUAGE 1033" in script, "no English language id for /LANG="
    # وقراية الخيار بعد شاشة اللغة، عشان الاختيار من السطر يغلب الشاشة.
    assert script.index('${GetOptions} $R0 "/LANG="') > on_init, "/LANG= is read before .onInit"


def test_the_licence_page_is_a_real_rtf_file() -> None:
    rtf = WIX / "license.rtf"
    assert rtf.is_file()
    text = rtf.read_text(encoding="ascii")
    assert text.startswith("{\\rtf1")
    assert text.rstrip().endswith("}")
    assert "OmniAnalyzer" in text


def test_the_build_script_pins_wix_and_validates_what_it_produces() -> None:
    script = (ROOT / "packaging" / "build-msi.ps1").read_text(encoding="utf-8")
    assert '$WixVersion = "5.0.2"' in script
    assert "OmniAnalyzer.wxs" in script
    assert "OmniAnalyzer-peruser.wxs" in script
    assert "wix msi validate" in script
    assert "-SmokeTest" in script or "$SmokeTest" in script
    assert "Get-FileHash" in script


def test_the_release_tool_signs_a_manifest_the_product_accepts(tmp_path: Path) -> None:
    tool = ROOT / "packaging" / "tools" / "make_update_manifest.py"
    archive = tmp_path / "OmniAnalyzer-0.2.0.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("OmniAnalyzer.exe", b"MZ fake")
    keys = tmp_path / "keys"
    manifest = tmp_path / "update.json"

    def run(*arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(  # noqa: S603 - the interpreter running the tests, fixed arguments
            [sys.executable, str(tool), *arguments],
            capture_output=True,
            text=True,
            check=False,
        )

    made = run("keygen", "--key-id", "OMNI-TEST", "--out", str(keys))
    assert made.returncode == 0, made.stderr
    assert (keys / "OMNI-TEST.pub").is_file()
    assert (keys / "OMNI-TEST.private.pem").is_file()

    signed = run(
        "sign",
        "--archive",
        str(archive),
        "--version",
        "0.2.0",
        "--url",
        "https://updates.example.invalid/OmniAnalyzer-0.2.0.zip",
        "--notes",
        "إصلاح الطباعة",
        "--key-id",
        "OMNI-TEST",
        "--private-key",
        str(keys / "OMNI-TEST.private.pem"),
        "--out",
        str(manifest),
    )
    assert signed.returncode == 0, signed.stderr

    accepted = run("verify", str(manifest), "--keys", str(keys), "--current", "0.1.0")
    assert accepted.returncode == 0
    assert json.loads(accepted.stdout)["state"] == "available"

    document = json.loads(manifest.read_text(encoding="utf-8"))
    document["payload"]["url"] = "https://evil.example.invalid/OmniAnalyzer-0.2.0.zip"
    manifest.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    refused = run("verify", str(manifest), "--keys", str(keys), "--current", "0.1.0")
    assert refused.returncode == 1
    assert json.loads(refused.stdout)["state"] == "bad_signature"


def test_the_release_tool_refuses_a_digest_that_does_not_match_the_archive(tmp_path: Path) -> None:
    tool = ROOT / "packaging" / "tools" / "make_update_manifest.py"
    archive = tmp_path / "app.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("a.txt", b"a")
    keys = tmp_path / "keys"
    subprocess.run(  # noqa: S603 - fixed arguments
        [sys.executable, str(tool), "keygen", "--key-id", "OMNI-TEST", "--out", str(keys)],
        check=True,
        capture_output=True,
    )
    result = subprocess.run(  # noqa: S603 - fixed arguments
        [
            sys.executable,
            str(tool),
            "sign",
            "--archive",
            str(archive),
            "--version",
            "0.2.0",
            "--url",
            "https://updates.example.invalid/app.zip",
            "--key-id",
            "OMNI-TEST",
            "--private-key",
            str(keys / "OMNI-TEST.private.pem"),
            "--sha256",
            "0" * 64,
            "--out",
            str(tmp_path / "update.json"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert "does not match" in result.stdout


@pytest.mark.parametrize("name", ["OmniAnalyzer.wxs", "OmniAnalyzer-peruser.wxs"])
def test_each_package_names_the_binary_it_launches(name: str) -> None:
    text = (WIX / name).read_text(encoding="utf-8")
    assert "[INSTALLFOLDER]OmniAnalyzer.exe" in text


@pytest.mark.parametrize("path", [MACHINE, PER_USER], ids=["machine", "per-user"])
def test_each_package_declares_the_utf8_codepage_for_the_arabic_strings(path: Path) -> None:
    """Without Codepage 65001 the Arabic summary and names are stored as mojibake."""
    assert _package(path).get("Codepage") == "65001"


@pytest.mark.parametrize("path", [MACHINE, PER_USER], ids=["machine", "per-user"])
def test_arp_no_modify_is_not_declared_twice(path: Path) -> None:
    """The WixUI dialog set owns ARPNOMODIFY; a second declaration is WIX0091."""
    properties = [
        item.get("Id") for item in _package(path).findall("w:Property", NS) if item.get("Id")
    ]
    assert "ARPNOMODIFY" not in properties
    assert len(properties) == len(set(properties))
