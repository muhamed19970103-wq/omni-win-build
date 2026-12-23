"""بوّابة ما قبل الرن بترفض الإصدار المتأخر، والكونترول السالب بيحرسها.

السبب: تلات رنات ويندوز ورا بعض سقطوا على أرقام نسخة مش متزامنة، وآخرها كوميت
(ترقية 0.1.23) ما اتصدّرش لريبو البناء أصلاً فاتبنى رقم قديم بوثائق جديدة.
البوّابة دي بتتشغّل **قبل** أي dispatch، والتست ده بيتأكد إنها بترفض الحالات
اللي الرنات سقطت فيها فعلاً.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest
from scripts.preflight_release import (
    NUMBER_CHECKS,
    PreflightError,
    check_changelog,
    check_docs,
    check_package_agrees_with_build_record,
    check_trees_match,
    version_of,
)

VERSION = "9.9.9"


def _tree(
    root: Path, *, pyproject: str = VERSION, package: str = VERSION, nsi: str = VERSION
) -> Path:
    """شجرة بناء صغيرة: الملفات التلاتة + الوثائق + CHANGELOG."""
    (root / "src" / "omni").mkdir(parents=True, exist_ok=True)
    (root / "packaging").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "dev").mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(f'[project]\nversion = "{pyproject}"\n', encoding="utf-8")
    (root / "src" / "omni" / "__init__.py").write_text(
        f'__version__ = "{package}"\n', encoding="utf-8"
    )
    (root / "packaging" / "installer.nsi").write_text(
        f'!define VERSION "{nsi}"\n', encoding="utf-8"
    )
    for relative in ("docs/START-HERE.md", "docs/dev/guide.md"):
        (root / relative).write_text(f"`omni {VERSION} (engine 0.1.0)`\n", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(f"# CHANGELOG\n\n## {VERSION} — شيء\n", encoding="utf-8")
    return root


def test_a_consistent_tree_passes(tmp_path: Path) -> None:
    """شجرة متساوية: البوّابة بتقرا الرقم وتعدّي."""
    root = _tree(tmp_path / "build")
    assert version_of(root) == VERSION
    check_docs(root, VERSION)
    check_changelog(root, VERSION)


def test_the_installer_version_that_is_not_the_program_version_is_refused(
    tmp_path: Path,
) -> None:
    """اللي حصل فعلًا: installer.nsi كان 0.1.21 والبرنامج 0.1.22."""
    root = _tree(tmp_path / "build", nsi="0.1.21")
    with pytest.raises(PreflightError) as raised:
        version_of(root)
    assert "مش متساوية" in str(raised.value)
    assert "0.1.21" in str(raised.value)


def test_a_document_that_names_another_version_is_refused(tmp_path: Path) -> None:
    """الوثيقة بتقول رقم غير الرقم الفعلي: البوّابة بترفض."""
    root = _tree(tmp_path / "build")
    (root / "docs" / "START-HERE.md").write_text("`omni 0.1.22 (engine 0.1.0)`\n", encoding="utf-8")
    with pytest.raises(PreflightError) as raised:
        check_docs(root, VERSION)
    assert "START-HERE.md" in str(raised.value)


def test_a_changelog_without_the_section_is_refused(tmp_path: Path) -> None:
    """مفيش قسم للرقم في CHANGELOG: مفيش رن."""
    root = _tree(tmp_path / "build")
    (root / "CHANGELOG.md").write_text("# CHANGELOG\n\n## 1.0.0 — قديم\n", encoding="utf-8")
    with pytest.raises(PreflightError) as raised:
        check_changelog(root, VERSION)
    assert VERSION in str(raised.value)


def _repo(path: Path, files: dict[str, str]) -> Path:
    """ريبو git صغير فيه كوميت واحد بالملفات المطلوبة."""
    path.mkdir(parents=True, exist_ok=True)
    for relative, text in files.items():
        target = path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    for command in (
        ["git", "init", "-q"],
        ["git", "add", "-A"],
        ["git", "-c", "user.email=a@b.c", "-c", "user.name=t", "commit", "-q", "-m", "c"],
    ):
        subprocess.run(command, cwd=path, check=True, capture_output=True)  # noqa: S603
    return path


def test_a_commit_that_never_reached_the_build_repo_is_refused(tmp_path: Path) -> None:
    """اللي ضاع `58de1b8`: ملف في شجرة العمل مش موجود في شجرة البناء."""
    work = _repo(tmp_path / "work", {"a.py": "1\n", "new_module.py": "2\n"})
    build = _repo(tmp_path / "build", {"a.py": "1\n"})
    with pytest.raises(PreflightError) as raised:
        check_trees_match(work, build)
    assert "new_module.py" in str(raised.value)


def test_the_build_record_file_does_not_fail_the_comparison(tmp_path: Path) -> None:
    """BUILD-RECORD.md بيتولّد في جوب النشر، فوجوده في البناء مش اختلاف."""
    work = _repo(tmp_path / "work", {"a.py": "1\n"})
    build = _repo(tmp_path / "build", {"a.py": "1\n", "BUILD-RECORD.md": "record\n"})
    check_trees_match(work, build)


def _package(
    root: Path, *, installer_size: str, sha256: str, md5: str, version: str = "0.1.26"
) -> Path:
    """حزمة صغيرة: BUILD-RECORD + اقرأني + MD5.txt، زي اللي بتترفع على درايف."""
    root.mkdir(parents=True, exist_ok=True)
    record = (
        f"version: {version}\n"
        "sha: d8529eda6e24231e37ef6ce83001aa057eb8a274\n\n"
        "the release asset:\n"
        f"  OmniAnalyzer-Setup-{version}.exe, {installer_size} bytes,\n"
        f"  sha256 {sha256}\n"
        f"  md5 {md5}\n"
    )
    (root / "BUILD-RECORD - d8529ed.md").write_text(record, encoding="utf-8")
    return root


def _readme(root: Path, *, version: str, size: str, sha256: str, md5: str) -> None:
    """«اقرأني» بالأرقام اللي بتتقال للمستخدم."""
    text = (
        f"الاستعادة الكاملة — OmniAnalyzer {version}\n\n"
        f"المثبت الجاهز (OmniAnalyzer-Setup-{version}.exe)\n"
        f"  الحجم: {size} بايت\n"
        f"  SHA-256: {sha256}\n"
        f"  MD5:     {md5}\n"
    )
    (root / "اقرأني - الاستعادة.txt").write_text(text, encoding="utf-8")


SHA = "1a5a494e8d4ac41ac805fd166ba7492bb61dda5007d5b8f095a66520d874c5de"
MD5 = "5948865b70d81bc507bbe0f364d993b6"


def test_a_package_whose_numbers_agree_passes(tmp_path: Path) -> None:
    """الكونترول الموجب: اقرأني بيقول نفس أرقام السجل."""
    root = _package(tmp_path / "pkg", installer_size="205,386,657", sha256=SHA, md5=MD5)
    _readme(root, version="0.1.26", size="205,386,657", sha256=SHA, md5=MD5)
    check_package_agrees_with_build_record(root)


def test_a_readme_with_the_previous_versions_fingerprints_is_refused(tmp_path: Path) -> None:
    """اللي حصل فعلًا في 0.1.23: اقرأني نسخة من 0.1.21 — حجم وبصمة إصدار تاني."""
    root = _package(tmp_path / "pkg", installer_size="205,386,657", sha256=SHA, md5=MD5)
    _readme(
        root,
        version="0.1.26",
        size="205,362,847",
        sha256="d41845cb76c0e0b8a1196b25febd896ccab4bf8b36461cc12e244889082dd48a",
        md5="699dbdb3ce079c1436ba66158ccb2d5b",
    )
    with pytest.raises(PreflightError) as raised:
        check_package_agrees_with_build_record(root)
    assert "حجم المثبت" in str(raised.value)
    assert "sha256" in str(raised.value)


def test_a_readme_that_names_another_version_is_refused(tmp_path: Path) -> None:
    """«اقرأني» بيقول نسخة والسجل بيقول غيرها."""
    root = _package(tmp_path / "pkg", installer_size="205,386,657", sha256=SHA, md5=MD5)
    _readme(root, version="0.1.21", size="205,386,657", sha256=SHA, md5=MD5)
    with pytest.raises(PreflightError) as raised:
        check_package_agrees_with_build_record(root)
    assert "نسخة 0.1.21" in str(raised.value)


def test_an_md5_list_that_disagrees_with_the_files_is_refused(tmp_path: Path) -> None:
    """MD5.txt بيشيل بصمة قديمة للملف اللي جنبه."""
    root = _package(tmp_path / "pkg", installer_size="205,386,657", sha256=SHA, md5=MD5)
    _readme(root, version="0.1.26", size="205,386,657", sha256=SHA, md5=MD5)
    (root / "bundle.bin").write_bytes(b"real bytes\n")
    (root / "MD5.txt").write_text(
        "00000000000000000000000000000000  bundle.bin\n", encoding="utf-8"
    )
    with pytest.raises(PreflightError) as raised:
        check_package_agrees_with_build_record(root)
    assert "MD5.txt" in str(raised.value)


def test_the_gate_refuses_a_stale_defect_citation() -> None:
    """حارس إشارات العيوب جزء من البوابة، مش حاجة السويت تكتشفها بعد الرن.

    الفشل الحقيقي: اسم تست اتغيّر، وسجل العيوب فضل بيشاور على الاسم القديم،
    والبوابة عدّت والرن الأحمر جه من السويت.
    """
    commands = [" ".join(command) for command in NUMBER_CHECKS]
    assert any("check_open_defects_cite_real_tests.py" in command for command in commands), commands
