r"""يولّد زوج مفاتيح توقيع التراخيص مرة واحدة: العام في الشجرة، والخاص برّه (DF-61).

قرار محمد (أ): زوج مفاتيح Ed25519. المفتاح **العام** بيتشحن جوه البرنامج في
`src/omni/commercial/trusted_keys/` باسم معرّفه، والمفتاح **الخاص** عمره ما يدخل
الشجرة ولا الريبو ولا أي كوميت — بيتكتب في مسار برّه الشجرة (وبعدها يترفع على
درايف محمد في فولدر Omni). السكربت بيرفض أي مسار جوه الشجرة، وبيرفض يستبدل
مفتاح موجود من غير `--force`، لأن استبدال مفتاح بيبطل كل ترخيص موقّع بيه.

    scripts/new_licence_key.py --key-id omni-licence-2026 \
        --private-out ~/omni-keys/omni-licence-2026.private.pem
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DIR = ROOT / "src" / "omni" / "commercial" / "trusted_keys"


def _inside_repo(path: Path) -> bool:
    """هل المسار جوه الشجرة؟ (المفتاح الخاص ممنوع يدخلها بأي شكل)."""
    resolved = path.resolve()
    return resolved == ROOT.resolve() or ROOT.resolve() in resolved.parents


def generate(*, key_id: str, private_out: Path, force: bool = False) -> dict[str, str]:
    """ولّد الزوج، اكتب العام في الشجرة والخاص برّه، وارجع البصمات."""
    if not key_id or "." in key_id or "/" in key_id:
        raise SystemExit("معرّف المفتاح لازم يكون كلمة واحدة من غير نقط أو شرطة مايلة")
    if _inside_repo(private_out):
        raise SystemExit(f"المفتاح الخاص ممنوع جوه الشجرة: {private_out}")
    public_path = PUBLIC_DIR / f"{key_id}.pub"
    if public_path.exists() and not force:
        raise SystemExit(f"فيه مفتاح بالمعرّف ده في الشجرة: {public_path} (استخدم --force لو متأكد)")
    if private_out.exists() and not force:
        raise SystemExit(f"فيه ملف خاص موجود بالفعل: {private_out} (استخدم --force لو متأكد)")

    private_key = Ed25519PrivateKey.generate()
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    raw = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw
    )

    private_out.parent.mkdir(parents=True, exist_ok=True)
    private_out.write_bytes(private_pem)
    private_out.chmod(0o600)
    PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    public_path.write_text(public_pem.decode("utf-8"), encoding="utf-8")

    return {
        "key_id": key_id,
        "public_path": str(public_path),
        "private_path": str(private_out),
        "public_b64": base64.b64encode(raw).decode("ascii"),
        "fingerprint": hashlib.sha256(raw).hexdigest(),
    }


def main(argv: list[str] | None = None) -> int:
    """نقطة الدخول: اقرا المسارات، ولّد، واطبع البصمة."""
    parser = argparse.ArgumentParser(description="زوج مفاتيح توقيع التراخيص")
    parser.add_argument("--key-id", required=True)
    parser.add_argument("--private-out", required=True, type=Path)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    result = generate(
        key_id=args.key_id, private_out=args.private_out.expanduser(), force=args.force
    )
    print(f"key id: {result['key_id']}")
    print(f"public: {result['public_path']}")
    print(f"private: {result['private_path']} (برّه الشجرة)")
    print(f"public b64: {result['public_b64']}")
    print(f"sha256 fingerprint: {result['fingerprint']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
