"""DF-277: مفتاح المشروع بيتلفّ بعبارة المستخدم، والسطر بيقول الحقيقة قبل وبعد.

الضابط قبل/بعد هو جوهر التست ده: نفس المشروع، ونفس السطر — قبل الحماية بيقول
«مش مشفّر» ومفيش ملف ملح، وبعدها بيقول «محمي بعبارة» والبيان بيتغيّر. والحماية
اللي مش بتتقفل تاني مالهاش لازمة، فالتستات بتفتح المشروع بالعبارة الصح وبترفض
الغلط، وبتثبت إن المفتاح الخام مش مكتوب في أي مكان.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import pytest

from omni.storage.keyprotect import (
    NOTE_HEADLINE_AR_PASSPHRASE,
    SCHEME_PASSPHRASE,
    SCHEME_PLAIN,
    active_scheme,
)
from omni.storage.project import Project, profile_entry_path
from omni.ui.shell.protection import protection_headline_for


@pytest.fixture
def profile(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = tmp_path / "profile"
    monkeypatch.setenv("OMNI_PROFILE_DIR", str(base))
    return base


def _encrypted(tmp_path: Path) -> Project:
    return Project.create(tmp_path / "proj", "مشروع تجريبي", encrypt=True)


def test_the_line_and_the_disk_change_together(tmp_path: Path, profile: Path) -> None:
    """الضابط قبل/بعد: قبل الحماية «مش مشفّر» وبلا ملح، وبعدها «محمي بعبارة»."""
    project = _encrypted(tmp_path)
    before = protection_headline_for(tmp_path / "proj" / "manifest.json")
    # النص بيفرق بالمنصة: على ويندوز المفتاح ملفوف بـDPAPI (سطر «ملفوف بحساب
    # ويندوز»)، وعلى لينكس سطر «مش مشفّر». التست بيسأل المنصة نفسها بدل ما
    # يثبّت نص واحدة منهم.
    from omni.storage.keyprotect import (  # noqa: PLC0415 - داخل التست بقصد
        NOTE_HEADLINE_AR_PROFILE_DPAPI,
        NOTE_HEADLINE_AR_PROFILE_PLAIN,
        active_scheme,
    )

    expected = (
        NOTE_HEADLINE_AR_PROFILE_DPAPI
        if active_scheme() == "dpapi-v1"
        else NOTE_HEADLINE_AR_PROFILE_PLAIN
    )
    assert before == expected
    assert not (tmp_path / "proj" / "kdf.json").exists()
    # المخطط الافتراضي بيفرق بالمنصة: DPAPI على ويندوز، plain على لينكس.
    # التست بيسأل المنصة بدل ما يثبّت واحدة منهم (الغلط اللي فات).
    assert project.manifest["encryption"]["key_protection"] == active_scheme()

    scheme = project.protect_key_with_passphrase("عبارة-قوية-للمشروع")
    project.close()

    assert scheme == SCHEME_PASSPHRASE
    salt = json.loads((tmp_path / "proj" / "kdf.json").read_text(encoding="utf-8"))
    assert salt["kdf"] == "scrypt"
    assert len(bytes.fromhex(salt["salt"])) >= 16
    after = protection_headline_for(tmp_path / "proj" / "manifest.json")
    assert after == NOTE_HEADLINE_AR_PASSPHRASE
    assert "محمي بعبارة" in after
    manifest = json.loads((tmp_path / "proj" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["encryption"]["key_protection"] == SCHEME_PASSPHRASE
    assert manifest["encryption"]["key_location"] == "profile"


def test_the_passphrase_opens_the_project_and_the_wrong_one_is_refused(
    tmp_path: Path, profile: Path
) -> None:
    project = _encrypted(tmp_path)
    key_id = project.store.key.key_id if project.store.key else ""
    project.store.put_bytes(b"invoice 1234.50")
    project.protect_key_with_passphrase("عبارة-قوية-للمشروع")
    project.close()

    with pytest.raises(Exception) as without:
        Project.open(tmp_path / "proj")
    assert getattr(without.value, "code", "") == "OMNI-STORE-078", without.value

    with pytest.raises(Exception) as wrong:
        Project.open(tmp_path / "proj", passphrase="عبارة-غلط-تمامًا")
    assert getattr(wrong.value, "code", "") == "OMNI-STORE-080", wrong.value

    reopened = Project.open(tmp_path / "proj", passphrase="عبارة-قوية-للمشروع")
    assert reopened.store.key is not None
    assert reopened.store.key.key_id == key_id
    reopened.close()


def test_the_raw_key_is_not_written_anywhere(tmp_path: Path, profile: Path) -> None:
    """الحماية بعبارة مالهاش معنى لو المفتاح الخام مكتوب جنبها."""
    project = _encrypted(tmp_path)
    raw = project.store.key.raw if project.store.key else b""
    assert raw
    project.protect_key_with_passphrase("عبارة-قوية-للمشروع")
    project.close()

    entry = profile_entry_path(json.loads((tmp_path / "proj" / "manifest.json").read_text())["project_id"])
    text = entry.read_text(encoding="utf-8")
    assert base64.b64encode(raw).decode("ascii") not in text
    assert raw.hex() not in text
    for path in (tmp_path / "proj").rglob("*"):
        if path.is_file() and path.suffix in {".json", ".key", ".jsonl"}:
            body = path.read_bytes()
            assert raw not in body, path
            assert base64.b64encode(raw) not in body, path


def test_a_project_that_is_not_encrypted_refuses_to_pretend(tmp_path: Path, profile: Path) -> None:
    """مفيش مفتاح يتلفّ في مشروع مش مشفّر: رفض بسبب مكتوب، مش نجاح كدب."""
    project = Project.create(tmp_path / "plain", "عادي")
    with pytest.raises(Exception) as caught:
        project.protect_key_with_passphrase("عبارة-قوية-للمشروع")
    assert getattr(caught.value, "code", "") == "OMNI-STORE-081", caught.value
    project.close()


def test_a_short_passphrase_is_refused(tmp_path: Path, profile: Path) -> None:
    """أقل من ٨ حروف مابتحميش حاجة، والرفض جاي من طبقة التشفير نفسها."""
    project = _encrypted(tmp_path)
    with pytest.raises(Exception) as caught:
        project.protect_key_with_passphrase("قصير")
    assert "OMNI-STORE-012" == getattr(caught.value, "code", ""), caught.value
    project.close()


def test_the_cli_can_do_it_too(tmp_path: Path, profile: Path) -> None:
    """اللي في المكتبة لازم يكون له أمر: `omni project protect` بعبارة من stdin."""
    from typer.testing import CliRunner  # noqa: PLC0415

    from omni.cli.main import app  # noqa: PLC0415

    project = Project.create(tmp_path / "proj", "مشروع", encrypt=True)
    project.close()

    result = CliRunner().invoke(
        app, ["project", "protect", str(tmp_path / "proj"), "--passphrase-stdin"],
        input="عبارة-قوية-للمشروع\n",
    )
    assert result.exit_code == 0, result.output
    assert SCHEME_PASSPHRASE in result.output
    manifest = json.loads((tmp_path / "proj" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["encryption"]["key_protection"] == SCHEME_PASSPHRASE
    reopened = Project.open(tmp_path / "proj", passphrase="عبارة-قوية-للمشروع")
    reopened.close()

    wrong = CliRunner().invoke(
        app, ["project", "protect", str(tmp_path / "plain"), "--passphrase-stdin"], input="عبارة-قوية\n"
    )
    assert wrong.exit_code == 1, "a project that is not encrypted must not claim to be protected"
