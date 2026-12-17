r"""المحوّل اللي المنتج بينده عليه: `.exe` على ويندوز، مش شيم `.COM`.

رن `50010839419`: التحويل في الـCI هنج لحد `subprocess.TimeoutExpired ... after 180
seconds` والمسار اللي اتلقى كان `C:\\Program Files\\LibreOffice\\program\\soffice.COM`.
`shutil.which("soffice")` بيرجّع `.COM` على ويندوز لأن `.COM` قبل `.EXE` في
`PATHEXT`، والـ`.COM` شيم بيفتح العملية الحقيقية ويستنى عليها بدل ما يشغّلها.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omni.reporting import pdf

ROOT = Path(__file__).resolve().parents[1]
EXE = r"C:\Program Files\LibreOffice\program\soffice.exe"
COM = r"C:\Program Files\LibreOffice\program\soffice.COM"


def _fake_which(available: dict[str, str], asked: list[str]) -> object:
    def which(name: str) -> str | None:
        asked.append(name)
        return available.get(name)

    return which


def test_windows_takes_the_exe_and_asks_for_it_first(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    monkeypatch.setattr(
        pdf.shutil, "which", _fake_which({"soffice.exe": EXE, "soffice": COM}, asked)
    )
    assert pdf.find_converter("win32") == EXE
    assert asked[0] == "soffice.exe", asked


def test_windows_falls_back_to_whatever_else_is_there(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    monkeypatch.setattr(pdf.shutil, "which", _fake_which({"soffice": COM}, asked))
    assert pdf.find_converter("win32") == COM
    assert "soffice.exe" in asked, asked
    assert "libreoffice.exe" in asked, asked


def test_elsewhere_the_plain_name_is_enough(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    monkeypatch.setattr(pdf.shutil, "which", _fake_which({"soffice": "/usr/bin/soffice"}, asked))
    assert pdf.find_converter("linux") == "/usr/bin/soffice"
    assert asked[0] == "soffice", asked


def test_a_machine_without_a_converter_says_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pdf.shutil, "which", _fake_which({}, []))
    assert pdf.find_converter("win32") is None
    assert pdf.find_converter("linux") is None


def test_the_export_path_asks_the_one_helper() -> None:
    """مكان واحد بيقرر: `to_pdf` والواجهة، مش `shutil.which` مكرّر في كل ملف."""
    source = (ROOT / "src" / "omni" / "reporting" / "pdf.py").read_text(encoding="utf-8")
    assert "converter = find_converter()" in source, source[:200]
    assert "converter = shutil.which" not in source
    controller = (ROOT / "src" / "omni" / "ui" / "shell" / "controller.py").read_text(
        encoding="utf-8"
    )
    assert "return find_converter() is not None" in controller
    assert 'return shutil.which("soffice")' not in controller


def test_no_test_picks_the_converter_for_itself() -> None:
    """التست بيجرّب قرار المنتج، مش قرار تاني.

    `shutil.which("soffice")` على ويندوز بيرجّع `soffice.COM`، فالتست اللي بيختار
    المحوّل بنفسه بيعلّق ١٨٠ ثانية بينما المنتج ماشي على `.exe` — والفرق ده هو
    نفسه اللي خلّانا نلاقي المشكلة (رن `50028886251`).
    """
    # الأنماط مبنية بالتقسيط عشان الحارس ما يمسكش سطره هو.
    shim_call = "which(" + '"soffice") or'
    module_level = "SOFFICE = " + "shutil.which"
    offenders: list[str] = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.strip()
            if shim_call in stripped or stripped.startswith(module_level):
                offenders.append(f"{path.name}:{number}: {stripped}")
    assert not offenders, offenders
