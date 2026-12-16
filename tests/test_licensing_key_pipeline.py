"""خط أنابيب المفتاح العام: الشحن، التدوير، الإلغاء — وباب مقفول للمستخدم.

المفتاح هنا **اختباري**: كل تست بيولّد مفتاحه بنفسه (`generate_keypair`) ومش
بيتشحن أي مفتاح إنتاج. اللي بيتقاس هو الأنبوب نفسه: البناء بيقرا المفتاح من
مجلداته، وبيقبل أكتر من مفتاح صالح، وبيرفض اللي في قائمة الإلغاء، ومش بياخد
مفتاح من جهاز المستخدم (DF-254).
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from omni.commercial import activation
from omni.commercial.activation import load_trusted_keys, trusted_key_count
from omni.licensing import (
    Edition,
    LicenceClaims,
    TrustedKeys,
    generate_keypair,
    mint,
    mint_revocation,
    read_revocation_file,
    verify_document,
)

TODAY = date(2026, 12, 13)


def _claims() -> LicenceClaims:
    return LicenceClaims(
        licence_id="LIC-1",
        holder="Test Only",
        edition=Edition.ENTERPRISE,
        issued=date(2026, 1, 1),
        expires=date(2027, 1, 1),
    )


def _build(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, keys: dict[str, bytes]) -> Path:
    """A build that carries `keys` inside it, the way a shipped build does."""
    builtin = tmp_path / "builtin"
    builtin.mkdir()
    for key_id, public in keys.items():
        (builtin / f"{key_id}.pub").write_bytes(public)
    monkeypatch.setattr(activation, "BUILTIN_KEYS", builtin)
    monkeypatch.delenv(activation.DEV_ENV, raising=False)
    return builtin


def test_a_shipped_key_is_the_one_that_is_trusted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _private, public = generate_keypair()
    _build(tmp_path, monkeypatch, {"vendor-2026": public})
    assert load_trusted_keys(tmp_path / "state").key_ids() == ("vendor-2026",)
    assert trusted_key_count() == 1


def test_rotation_trusts_the_old_key_and_the_new_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """التدوير: مفتاحين صالحين في نفس البناء، وترخيص موقّع بأي واحد منهم بيتقبل."""
    old_private, old_public = generate_keypair()
    new_private, new_public = generate_keypair()
    _build(tmp_path, monkeypatch, {"vendor-2025": old_public, "vendor-2026": new_public})
    trusted = load_trusted_keys(tmp_path / "state")
    assert trusted.key_ids() == ("vendor-2025", "vendor-2026")
    for private, key_id in ((old_private, "vendor-2025"), (new_private, "vendor-2026")):
        document = mint(_claims(), private, key_id=key_id)
        assert verify_document(document, trusted, now=TODAY).usable is True, key_id


def test_a_revoked_key_is_refused_even_though_it_still_ships(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الإلغاء: المفتاح لسه في البناء، وقائمة موقّعة بتقول إنه مرفوض."""
    private, public = generate_keypair()
    _build(tmp_path, monkeypatch, {"vendor-2026": public})
    trusted = load_trusted_keys(tmp_path / "state")
    listing = mint_revocation(
        revoked_keys={"vendor-2026"},
        revoked_licences=set(),
        issued=date(2026, 12, 1),
        next_update=date(2027, 1, 1),
        private_pem=private,
        key_id="vendor-2026",
    )
    listing_path = tmp_path / "revocation.json"
    listing_path.write_bytes(listing)
    check = read_revocation_file(listing_path, trusted, now=TODAY)
    assert check.revokes_key("vendor-2026") is True
    document = mint(_claims(), private, key_id="vendor-2026")
    refused = verify_document(document, trusted, now=TODAY, revocation=check)
    assert refused.usable is False
    assert refused.state.value == "revoked"


def test_a_key_in_the_users_state_folder_is_ignored(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الباب المقفول: مجلد `<state>/keys` بتاع المستخدم مش مصدر ثقة."""
    private, public = generate_keypair()
    builtin = tmp_path / "builtin"
    builtin.mkdir()
    monkeypatch.setattr(activation, "BUILTIN_KEYS", builtin)
    monkeypatch.delenv(activation.DEV_ENV, raising=False)
    state = tmp_path / "state"
    (state / "keys").mkdir(parents=True)
    (state / "keys" / "mine.pub").write_bytes(public)

    assert load_trusted_keys(state).key_ids() == ()
    document = mint(_claims(), private, key_id="mine")
    assert verify_document(document, TrustedKeys.empty(), now=TODAY).usable is False


def test_the_development_door_opens_only_with_the_dev_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """نفس المجلد بيتقبل في بناء تطوير بس، وبمتغير صريح."""
    _private, public = generate_keypair()
    builtin = tmp_path / "builtin"
    builtin.mkdir()
    monkeypatch.setattr(activation, "BUILTIN_KEYS", builtin)
    state = tmp_path / "state"
    (state / "keys").mkdir(parents=True)
    (state / "keys" / "mine.pub").write_bytes(public)

    monkeypatch.delenv(activation.DEV_ENV, raising=False)
    assert load_trusted_keys(state).key_ids() == ()
    monkeypatch.setenv(activation.DEV_ENV, "1")
    assert load_trusted_keys(state).key_ids() == ("mine",)


def test_no_shipped_key_means_no_licence_can_verify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """الحقيقة اللي في DF-254: بناء بلا مفتاح مشحون = الترخيص مقفول على الكل."""
    private, _public = generate_keypair()
    builtin = tmp_path / "builtin"
    builtin.mkdir()
    monkeypatch.setattr(activation, "BUILTIN_KEYS", builtin)
    monkeypatch.delenv(activation.DEV_ENV, raising=False)
    trusted = load_trusted_keys(tmp_path / "state")
    assert trusted.key_ids() == ()
    document = mint(_claims(), private, key_id="vendor-2026")
    check = verify_document(document, trusted, now=TODAY)
    assert check.usable is False
    assert check.state.value in ("untrusted_key", "untrusted")
