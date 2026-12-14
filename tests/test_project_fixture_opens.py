"""مشروع اتعمل بالنسخة الحالية قبل أي تغيير في الشكل لازم يفضل بيفتح.

الـfixture في `tests/fixtures/project-v1-plainkey` اتبنى بـ`scripts/make_project_fixture.py`
على `c45a50e` (format_version=1، والمفتاح `plain-v1` جنب الداتا). التست ده هو
المرجع اللي هجرة DF-07 (ب) هتتقاس عليه: بعد ما المفتاح يتنقل برّه مجلد المشروع،
نفس الـfixture لازم يفضل بيفتح وبيقرا اللي جواه.

بيتفتح على نسخة في `tmp_path` مش على الـfixture نفسه: الفتح بيصلّح وبيكتب في
الـjournal، والـfixture ملف متجمّد مش مساحة عمل.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from omni.storage.project import Project

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project-v1-plainkey"


def _copy(tmp_path: Path) -> Path:
    target = tmp_path / "project"
    shutil.copytree(FIXTURE, target)
    return target


def test_the_fixture_is_the_pre_migration_shape() -> None:
    manifest = json.loads((FIXTURE / "manifest.json").read_text(encoding="utf-8"))

    assert manifest["format_version"] == 1
    assert manifest["encryption"]["enabled"] is True
    assert manifest["encryption"]["key_protection"] == "plain-v1"
    assert (FIXTURE / "keys" / "project.key").is_file(), "the key sat beside the data"


def test_the_fixture_still_opens_and_its_store_round_trips(tmp_path: Path) -> None:
    root = _copy(tmp_path)

    opened = Project.open(root)
    try:
        assert opened.manifest["format_version"] == 1
        assert opened.store.key is not None, "the project opened without its key"
        written = opened.store.put_bytes(b"omni fixture round trip")
        assert opened.store.get_bytes(written.key) == b"omni fixture round trip"
    finally:
        opened.close()


def test_opening_the_fixture_twice_is_stable(tmp_path: Path) -> None:
    root = _copy(tmp_path)

    first = Project.open(root)
    first.close()
    second = Project.open(root)
    second.close()

    assert json.loads((root / "manifest.json").read_text(encoding="utf-8"))["state"] == "ready"
