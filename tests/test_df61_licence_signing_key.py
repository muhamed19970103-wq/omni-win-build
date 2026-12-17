"""DF-61: مفتاح توقيع التراخيص العام بيشحن جوه البرنامج، والخاص برّه الشجرة.

قرار محمد (أ): زوج مفاتيح Ed25519. قبل المفتاح ده البناء كان بيتشحن بمفاتيح صفر
(`trusted_key_count() == 0`)، يعني كل ترخيص بيتعمل لمحمد كان بيترفض على جهازه.
الاختبار ده بيقيس إن المفتاح وصل، وإنه هو اللي بيصدّق فعلًا، وإن السكربت بيرفض
يكتب المفتاح الخاص جوه الشجرة. (فحص إن مفيش مفتاح خاص في الشجرة موجود أصلًا في
`tests/test_licensing_key_hygiene.py`، فمش مكرر هنا.)
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import new_licence_key as keygen  # noqa: E402

from omni.commercial.activation import load_trusted_keys, trusted_key_count  # noqa: E402
from omni.commercial.signing import signature_matches  # noqa: E402
from omni.licensing.mint import generate_keypair, mint  # noqa: E402
from omni.licensing.models import Edition, LicenceClaims  # noqa: E402

KEY_ID = "omni-licence-2026"


def _claims() -> LicenceClaims:
    return LicenceClaims(
        licence_id="L-1",
        holder="محمد",
        edition=Edition.PROFESSIONAL,
        issued=date(2026, 12, 18),
        expires=date(2027, 12, 18),
    )


def test_the_build_carries_a_public_key() -> None:
    assert trusted_key_count() >= 1, "البناء بيتشحن بمفاتيح صفر — كل ترخيص هيترفض"
    assert KEY_ID in load_trusted_keys().key_ids()


def test_the_shipped_public_key_is_a_real_ed25519_key() -> None:
    raw = load_trusted_keys().key(KEY_ID)
    assert raw is not None
    assert len(raw) == 32


def test_a_licence_from_another_key_is_refused_by_the_shipped_one() -> None:
    """نفس معرّف المفتاح، بس توقيع بمفتاح تاني: لازم يترفض."""
    foreign_private, _foreign_public = generate_keypair()
    document = json.loads(mint(_claims(), foreign_private, key_id=KEY_ID))
    shipped = load_trusted_keys().key(KEY_ID)
    assert shipped is not None
    assert not signature_matches(document["payload"], document["signature"], shipped)


def test_the_generator_refuses_to_write_inside_the_tree() -> None:
    inside = ROOT / "src" / "omni" / "commercial" / "trusted_keys" / "leak.pem"
    with pytest.raises(SystemExit):
        keygen.generate(key_id="leak-key", private_out=inside)
    assert not inside.exists()


def test_the_generator_writes_the_public_half_and_keeps_the_private_out(tmp_path: Path) -> None:
    """الزوج بيتولّد، العام في الشجرة باسم المعرّف، والخاص برّه الشجرة."""
    public_dir = tmp_path / "trusted"
    private_out = tmp_path / "private" / "key.pem"
    original = keygen.PUBLIC_DIR
    try:
        keygen.PUBLIC_DIR = public_dir
        result = keygen.generate(key_id="test-key", private_out=private_out)
    finally:
        keygen.PUBLIC_DIR = original
    assert (public_dir / "test-key.pub").is_file()
    assert private_out.is_file()
    # صلاحية 600 معناها على لينكس/ماك. على ويندوز مفيش صلاحيات POSIX، فالملف
    # بيطلع 666 مهما عملنا — الحماية هناك هي إنه مبيتحطش في الريبو ولا بيتشحن،
    # وده اللي الحارس اللي في test_licensing_key_hygiene.py بيقيسه.
    if os.name != "nt":
        assert oct(private_out.stat().st_mode)[-3:] == "600"
    assert len(result["fingerprint"]) == 64
    assert "PRIVATE KEY" in private_out.read_text(encoding="utf-8")
