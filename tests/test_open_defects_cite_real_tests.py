"""سكربت مطابقة سجل العيوب: كل عيب مفتوح بيشاور على تست موجود فعلًا."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "open_defects_check", REPO / "scripts" / "check_open_defects_cite_real_tests.py"
)
assert SPEC is not None
assert SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_the_entries_are_split_by_heading() -> None:
    """كل مدخل بيتقرا لوحده، والنص بتاعه ما بيسرقش نص اللي بعده."""
    text = "## DF-1 — أول\nالحالة: مفتوح\n\n## DF-2 — تاني\nالحالة: اتصلح\n"
    found = MODULE.entries(text)
    assert [name for name, _ in found] == ["DF-1", "DF-2"]
    assert "اتصلح" not in found[0][1]


def test_a_citation_to_a_missing_test_is_caught(tmp_path, monkeypatch) -> None:
    """عيب مفتوح بيشاور على تست مش موجود: السكربت بيرجع 1 ويسمّي العيب."""
    defects = tmp_path / "OPEN-DEFECTS.md"
    defects.write_text(
        "## DF-9 — عيب\nالحالة: مفتوح\n\n**التست:** `tests/test_does_not_exist.py`\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(MODULE, "DEFECTS", defects)
    monkeypatch.setattr(MODULE, "REPO", tmp_path)
    assert MODULE.check() == 1


def test_a_citation_to_a_real_test_passes(tmp_path, monkeypatch) -> None:
    """عيب مفتوح بيشاور على تست موجود واسمه موجود: السكربت بيرجع 0."""
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_real.py").write_text("def test_it_works():\n    pass\n", encoding="utf-8")
    defects = tmp_path / "OPEN-DEFECTS.md"
    defects.write_text(
        "## DF-9 — عيب\nالحالة: مفتوح\n\n**التست:** `tests/test_real.py::test_it_works`\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(MODULE, "DEFECTS", defects)
    monkeypatch.setattr(MODULE, "REPO", tmp_path)
    assert MODULE.check() == 0


def test_a_wrong_test_name_inside_a_real_file_is_caught(tmp_path, monkeypatch) -> None:
    """الملف موجود والاسم غلط: ده نفس الغلط، والسكربت لازم يقفه."""
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_real.py").write_text("def test_other():\n    pass\n", encoding="utf-8")
    defects = tmp_path / "OPEN-DEFECTS.md"
    defects.write_text(
        "## DF-9 — عيب\nالحالة: مفتوح\n\n**التست:** `tests/test_real.py::test_it_works`\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(MODULE, "DEFECTS", defects)
    monkeypatch.setattr(MODULE, "REPO", tmp_path)
    assert MODULE.check() == 1


def test_the_real_file_has_no_broken_citation() -> None:
    """السجل الحقيقي في الريبو: مفيش إشارة تست مكسورة، والعدّاد بيطبع أرقامه."""
    assert MODULE.check() == 0


@pytest.mark.parametrize("line", ["الحالة: مفتوح"])
def test_the_open_marker_is_the_one_the_file_uses(line: str) -> None:
    """العلامة اللي السكربت بيدوّر عليها هي اللي في الملف فعلًا."""
    text = (REPO / "docs" / "OPEN-DEFECTS.md").read_text(encoding="utf-8")
    assert line in text
