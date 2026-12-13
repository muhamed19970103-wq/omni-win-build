"""التوثيق بيتكلم عن نفس الأرقام اللي في الشجرة، مش عن نسخة قديمة.

DF-179 وDF-180 وDF-185 كانوا تلات حالات لنفس الحاجة: الوثيقة بتقول رقم أو اسم
أداة، والشجرة بتقول حاجة تانية. اللي بيقرا الدليل بيركّب نسخة غير اللي الباقي
بيتكلم عنها، أو بيدوّر على مثبّت مش هو اللي بيتسلّم.
"""

from __future__ import annotations

import re
from pathlib import Path

from omni.branding import money

REPO = Path(__file__).resolve().parents[1]


def test_the_build_steps_name_the_pinned_pyinstaller() -> None:
    """DF-180: الدليل اليدوي كان بيقول 6.11.1 والبناء المثبّت 6.22.3."""
    pinned = re.search(
        r"pyinstaller==([0-9.]+)",
        (REPO / "packaging" / "requirements-win-build.txt").read_text(encoding="utf-8"),
    )
    steps = (REPO / "packaging" / "WINDOWS-BUILD-STEPS.md").read_text(encoding="utf-8")
    named = re.search(r"pip install pyinstaller==([0-9.]+)", steps)
    assert pinned is not None, "requirements-win-build.txt no longer pins pyinstaller"
    assert named is not None, "WINDOWS-BUILD-STEPS no longer names a pyinstaller version"
    assert named.group(1) == pinned.group(1), (
        f"WINDOWS-BUILD-STEPS says {named.group(1)} and the pinned set is {pinned.group(1)}"
    )


def test_the_guide_names_the_installer_it_actually_ships() -> None:
    """DF-179: `installer.nsi` سكربت NSIS، ومثبّت Inno بيتولّد في الـworkflow."""
    guide = (REPO / "docs" / "dev" / "guide.md").read_text(encoding="utf-8")
    row = next(line for line in guide.splitlines() if "`installer.nsi`" in line)
    assert "NSIS" in row, row
    assert "Inno" in row, row


def test_start_here_documents_the_second_line_of_version() -> None:
    """DF-185: `omni version` بيطبع سطرين، والوثيقة كانت بتذكر الأول بس."""
    printed = re.search(
        r'typer\.echo\("(نسخة بلا مفتاح ثقة[^"]*)"\)',
        (REPO / "src" / "omni" / "cli" / "main.py").read_text(encoding="utf-8"),
    )
    assert printed is not None, "the version command no longer prints the trust-key line"
    start = (REPO / "docs" / "START-HERE.md").read_text(encoding="utf-8")
    assert "سطرين" in start, "START-HERE still promises one line"
    assert printed.group(1) in start, "START-HERE does not carry the line the command prints"


def test_readme_does_not_promise_an_option_the_cli_does_not_have() -> None:
    """DF-175: `omni --version` مش موجود؛ الأمر `omni version`."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    assert "omni --version" not in readme
    assert "omni version" in readme


def test_the_build_readme_shows_both_lines_of_the_startup_check() -> None:
    """DF-174: `omni-desktop --check` بيطبع سطرين، والوثيقة كانت بتوعد بسطر."""
    build = (REPO / "README-BUILD.md").read_text(encoding="utf-8")
    assert "المتوقع سطرين" in build, "README-BUILD still promises one line"
    assert "commercial=False licence=open" in build


def test_the_dead_money_helper_stays_removed() -> None:
    """DF-88: حماية «-0.00» في `omni.format.numbers`، والدالة الميتة اتشالت."""
    assert not hasattr(money, "without_negative_zero")
    assert "without_negative_zero" not in money.__all__
