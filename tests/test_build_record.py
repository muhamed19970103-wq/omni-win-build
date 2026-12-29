"""سجل البناء بيتولّد من أرقام البناء: مفيش رقم مكتوب بالإيد ومفيش قيمة افتراضية."""

from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "build_record", Path(__file__).resolve().parents[1] / "scripts" / "build_record.py"
)
assert _SPEC is not None
assert _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
build_record = _MODULE.build_record
main = _MODULE.main


def _values(**overrides: str) -> dict[str, str]:
    values = {
        "version": "0.1.11",
        "sha": "abc1234",
        "run": "50063487935",
        "asset": "OmniAnalyzer-Setup-0.1.11.exe",
        "bytes": "220928949",
        "sha256": "85f3c5bcd5340580b513ba54d0fb589fd83b69fe9e6e05639cfc10db3ece409e",
    }
    values.update(overrides)
    return values


def test_the_record_carries_the_numbers_it_was_given(tmp_path) -> None:
    """الرأس ورقم التشغيل والبصمة اللي البناء شافهم هما اللي في السجل."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("# CHANGELOG\n\n## 0.1.11 — إصلاحات\n\n- بند\n", encoding="utf-8")
    text = build_record(_values(), when=date(2026, 12, 17), changelog=changelog)
    assert "sha: abc1234" in text
    assert "run 50063487935 on abc1234" in text
    assert "220,928,949 bytes" in text
    assert "85f3c5bc" in text
    assert "0.1.11 — إصلاحات" in text
    assert "2026-12-17" in text


@pytest.mark.parametrize("missing", ["sha", "run", "asset", "bytes", "sha256", "version"])
def test_a_missing_build_number_stops_the_record(missing: str, tmp_path) -> None:
    """أي رقم ناقص بيوقف التوليد — مفيش سجل بمكان رقمه مخترع."""
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("", encoding="utf-8")
    with pytest.raises(SystemExit) as caught:
        build_record(_values(**{missing: ""}), when=date(2026, 12, 17), changelog=changelog)
    assert missing in str(caught.value)


def test_the_command_reads_the_size_from_the_installer_itself(tmp_path) -> None:
    """الحجم والبصمة بيتقروا من ملف المثبت، مش من رقم مكتوب في الأمر."""
    asset = tmp_path / "OmniAnalyzer-Setup-0.1.11.exe"
    asset.write_bytes(b"x" * 4096)
    out = tmp_path / "BUILD-RECORD.md"
    code = main(
        [
            "--version",
            "0.1.11",
            "--sha",
            "abc1234",
            "--run",
            "42",
            "--asset",
            asset.name,
            "--asset-path",
            str(asset),
            "--sha256",
            "0" * 64,
            "--changelog",
            str(tmp_path / "CHANGELOG.md"),
            "--out",
            str(out),
        ]
    )
    assert code == 0
    text = out.read_text(encoding="utf-8")
    assert "4,096 bytes" in text
    # MD5 محسوب من الملف نفسه (4096 بايت من 'x').
    assert "md5 " in text


def test_a_missing_installer_fails_loudly(tmp_path) -> None:
    """ملف المثبت مش موجود: السكربت بيفشل بكود 2 بدل ما يكتب سجل فاضي."""
    code = main(
        [
            "--version",
            "0.1.11",
            "--sha",
            "abc1234",
            "--run",
            "42",
            "--asset",
            "x.exe",
            "--asset-path",
            str(tmp_path / "nope.exe"),
            "--sha256",
            "0" * 64,
            "--out",
            str(tmp_path / "out.md"),
        ]
    )
    assert code == 2
    assert not (tmp_path / "out.md").exists()


def test_a_commit_after_the_tag_is_explained_in_the_record(tmp_path: Path) -> None:
    """السجل لازم يفسّر أي كوميت بعد الـtag، وإلا الحزمة تبان ناقصة (٢٩ ديسمبر ٢٠٢٦)."""
    from scripts.build_record import build_record

    installer = tmp_path / "OmniAnalyzer-Setup-0.1.49.exe"
    installer.write_bytes(b"MZ" + b"\0" * 64)
    changelog = tmp_path / "CHANGELOG.md"
    changelog.write_text("## 0.1.49 — عنوان\n", encoding="utf-8")
    text = build_record(
        {
            "version": "0.1.49",
            "sha": "49f5df28",
            "run": "52426706621",
            "asset": installer.name,
            "bytes": str(installer.stat().st_size),
            "sha256": "ab" * 32,
            "suite": "1 passed",
            "after_tag": ["e9697c8f:adds a weekly schedule for the PDF tests, CI only"],
        },
        when=date(2026, 12, 29),
        changelog=changelog,
    )
    assert "after the tag (not in this package):" in text
    assert "e9697c8f — adds a weekly schedule" in text

    plain = build_record(
        {
            "version": "0.1.49",
            "sha": "49f5df28",
            "run": "52426706621",
            "asset": installer.name,
            "bytes": str(installer.stat().st_size),
            "sha256": "ab" * 32,
        },
        when=date(2026, 12, 29),
        changelog=changelog,
    )
    assert "after the tag" not in plain
