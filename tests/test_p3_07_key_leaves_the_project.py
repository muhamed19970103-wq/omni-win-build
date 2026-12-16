"""DF-07 (أ): مفتاح المشروع بيتنقل لبروفايل المستخدم، ومش بيفضل جنب الداتا.

المرجع `tests/fixtures/project-v1-plainkey` اتعمل بالنسخة اللي قبل التغيير (الشكل
القديم: `keys/project.key` صريح جوه المجلد). التستات دي بتقيس الهجرة على نفس
الملف: بعد الفتح الأول المفتاح مش في المجلد، والمشروع لسه بيفتح، ومفتاح الاسترجاع
لسه مع المشروع، ومجلد منسوخ على «جهاز تاني» بيفشل برسالة تقول الطريق الصح.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from omni.storage.project import Project, profile_entry_path
from omni.storage.project import ProjectError as _ProjectError
from omni.storage.recovery import KeyRecoveryError
from private_files import owner_only

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "project-v1-plainkey"


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path / "profile"
    monkeypatch.setenv("OMNI_PROFILE_DIR", str(base))
    return base


def _copy(tmp_path: Path, name: str = "project") -> Path:
    target = tmp_path / name
    shutil.copytree(FIXTURE, target)
    return target


def test_the_key_leaves_the_project_folder_on_first_open(tmp_path: Path, profile: Path) -> None:
    _ = profile  # الـfixture بتضبط مجلد البروفايل على tmp_path
    root = _copy(tmp_path)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))

    opened = Project.open(root)
    try:
        assert not (root / "keys" / "project.key").exists(), "the key is still beside the data"
        entry = profile_entry_path(str(manifest["project_id"]))
        assert entry.exists(), "the key did not reach the user profile"
        locked, measured = owner_only(entry)
        assert locked, f"anyone on this machine can read the stored key: {measured}"

        assert opened.manifest["encryption"]["key_location"] == "profile"
        assert opened.manifest["encryption"]["key_protection"] in {"plain-v1", "dpapi-v1"}
        written = opened.store.put_bytes(b"after the move")
        assert opened.store.get_bytes(written.key) == b"after the move"
    finally:
        opened.close()


def test_the_recovery_entry_travels_with_the_project(tmp_path: Path, profile: Path) -> None:
    _ = profile  # الـfixture بتضبط مجلد البروفايل على tmp_path
    root = _copy(tmp_path)

    opened = Project.open(root)
    opened.close()

    assert (root / "keys" / "recovery.key").is_file(), (
        "the recovery entry left the project: a copied folder would have no way back"
    )
    assert json.loads((root / "manifest.json").read_text(encoding="utf-8"))["encryption"][
        "recovery"
    ]


def test_opening_twice_does_not_touch_the_stored_key(tmp_path: Path, profile: Path) -> None:
    _ = profile  # الـfixture بتضبط مجلد البروفايل على tmp_path
    root = _copy(tmp_path)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))

    first = Project.open(root)
    first.close()
    entry = profile_entry_path(str(manifest["project_id"]))
    before = entry.read_bytes()
    second = Project.open(root)
    second.close()

    assert entry.read_bytes() == before, "the second open rewrote the stored key"


def test_a_copied_folder_on_another_machine_names_the_recovery_key(
    tmp_path: Path, profile: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = profile
    root = _copy(tmp_path)
    opened = Project.open(root)
    opened.close()
    moved = tmp_path / "elsewhere" / "project"
    moved.parent.mkdir()
    shutil.copytree(root, moved)
    profile_empty = tmp_path / "empty-profile"
    # بـmonkeypatch مش بـos.environ: الكتابة المباشرة كانت بتسيب مجلد البروفايل
    # موجّه لمجلد tmp اتشال، فالتستات اللي بعدها كانت بتدور على المفتاح في مكان
    # غلط (تسريب حالة بين التستات، بان في السويت الكاملة على ويندوز).
    monkeypatch.setenv("OMNI_PROFILE_DIR", str(profile_empty))

    with pytest.raises(_ProjectError) as raised:
        Project.open(moved)

    assert raised.value.code == "OMNI-STORE-074"
    assert "recovery key" in raised.value.message


AFTER_MOVE = Path(__file__).resolve().parent / "fixtures" / "project-v1-profile-key"


def test_the_after_move_fixture_has_no_key_beside_the_data() -> None:
    """الشكل بعد (أ): المجلد فيه مفتاح الاسترجاع بس، ومفيش مفتاح خام."""
    manifest = json.loads((AFTER_MOVE / "manifest.json").read_text(encoding="utf-8"))

    assert not (AFTER_MOVE / "keys" / "project.key").exists()
    assert (AFTER_MOVE / "keys" / "recovery.key").is_file()
    assert manifest["encryption"]["key_location"] == "profile"
    assert manifest["format_version"] == 1


def test_the_after_move_fixture_needs_the_profile_or_the_recovery_key(
    tmp_path: Path, profile: Path
) -> None:
    _ = profile  # الـfixture بتخلي البروفايل فاضي، فالمفتاح مش موجود في أي مكان
    root = tmp_path / "project"
    shutil.copytree(AFTER_MOVE, root)

    with pytest.raises(_ProjectError) as raised:
        Project.open(root)

    assert raised.value.code == "OMNI-STORE-074"
    assert "recovery key" in raised.value.message


def test_the_note_after_the_move_describes_the_profile_not_the_folder(
    tmp_path: Path, profile: Path
) -> None:
    """الجملة اللي بيقراها المستخدم لازم تقول الحقيقة الجديدة، مش القديمة."""
    _ = profile
    root = _copy(tmp_path)

    opened = Project.open(root)
    try:
        note = str(opened.info()["protection_note_ar"])
    finally:
        opened.close()

    assert "بروفايل المستخدم" in note
    assert "أي حد يفتح مجلد المشروع يقدر يقراه" not in note, (
        "the note still describes a keyfile inside the project folder"
    )


def test_a_new_project_never_writes_a_keyfile_beside_the_data(
    tmp_path: Path, profile: Path
) -> None:
    """DF-07 (أ) في مسار الإنشاء: المفتاح بيتحفظ في البروفايل من الأول، مش جنب الداتا."""
    _ = profile
    root = tmp_path / "new"

    project = Project.create(root, "جديد", encrypt=True)
    try:
        assert not (root / "keys" / "project.key").exists(), (
            "a new project wrote its key beside the data"
        )
        entry = profile_entry_path(str(project.manifest["project_id"]))
        assert entry.exists()
        assert project.manifest["encryption"]["key_location"] == "profile"
        written = project.store.put_bytes(b"new project")
        assert project.store.get_bytes(written.key) == b"new project"
    finally:
        project.close()

    reopened = Project.open(root)
    try:
        assert reopened.store.key is not None
    finally:
        reopened.close()


def test_a_failed_recovery_proof_leaves_no_key_behind(tmp_path: Path, profile: Path) -> None:
    """لو المستخدم ماعادش كتابة مفتاح الاسترجاع، مفيش مشروع ومفيش مفتاح يتيم."""
    root = tmp_path / "refused"

    with pytest.raises(KeyRecoveryError, match="was not typed back correctly"):
        Project.create(root, "مرفوض", encrypt=True, recovery_proof=lambda _text: False)

    assert not root.exists()
    entries = list((profile / "projects").glob("*.json")) if (profile / "projects").exists() else []
    assert entries == [], f"a key was left for a project that was never created: {entries}"


def test_the_headline_is_short_and_comes_from_the_same_state(tmp_path: Path, profile: Path) -> None:
    """سطر الشريط قصير، لكنه من نفس الحالة اللي بيوصفها النص الطويل."""
    _ = profile
    root = _copy(tmp_path)

    opened = Project.open(root)
    try:
        info = opened.info()
    finally:
        opened.close()

    headline = str(info["protection_headline_ar"])
    assert len(headline) <= 90, f"the status bar line is too long: {len(headline)}"
    assert "بروفايل المستخدم" in headline, headline
    # السطر بيقول نفس حالة النص الطويل: مشفّر بمفتاح ملفوف بحساب ويندوز، أو مش
    # مشفّر خالص. التوكيد القديم كان بيفترض الحالة التانية بس (لينكس).
    if str(info["key_protection"]) == "plain-v1":
        assert "مش مشفّر" in headline, headline
    else:
        assert "ملفوف" in headline or "محمي" in headline, headline
    assert "بروفايل المستخدم" in str(info["protection_note_ar"])
