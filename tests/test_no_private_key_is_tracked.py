"""مفيش مفتاح خاص متتبَّع في الشجرة — بالاسم وبالمحتوى.

DF-61: المفتاح **العام** بس هو اللي بيشحن جوه البناء. الخاص بيتولّد في مسار برّه
الشجرة، والسكربت بيرفض أي مسار جواها. الحارس ده بيمنع الحالة اللي ماكانش ليها
حارس: حد يحط ملف مفتاح في الشجرة ويضيفه بالغلط، أو `.gitignore` تتعدّل وتفتح
الباب من غير ما حد ياخد باله.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]

#: امتدادات ملفات المفاتيح.
KEY_NAME_SUFFIXES = (".key", ".pem", ".pfx", ".p12", ".secret")

#: علامات المفتاح الخاص جوه المحتوى. المفتاح العام مش منها.
PRIVATE_MARKERS = (
    b"BEGIN PRIVATE KEY",
    b"BEGIN RSA PRIVATE KEY",
    b"BEGIN OPENSSH PRIVATE KEY",
    b"BEGIN EC PRIVATE KEY",
)

#: كود ووثائق بتسمّي العلامات دي بالنص (سكربت التوليد، وتستات بتتأكد إن مفيش تسريب).
CODE_AND_DOCS = (".py", ".md")

#: تركيبات اختبار مصنوعة (JSON صغير، متأكد بالعين) للاختبارات اللي بتفتح مشروع مشفّر.
FIXTURES = "tests/fixtures/"


def _git(*args: str) -> str:
    return subprocess.run(  # noqa: S603 - git المحلي بأمر ثابت، مش input من برّه
        ["git", "-C", str(REPO), *args],  # noqa: S607 - git على PATH
        capture_output=True,
        text=True,
        check=False,
    ).stdout


def _tracked() -> list[str]:
    return [line for line in _git("ls-files").splitlines() if line]


def looks_private(name: str, blob: bytes) -> bool:
    """هل الملف ده مفتاح خاص؟ بالمحتوى الأول، وبعدين بالاسم."""
    if name.endswith(CODE_AND_DOCS):
        return False
    if any(marker in blob for marker in PRIVATE_MARKERS):
        return True
    if name.startswith(FIXTURES):
        return False
    base = Path(name).name
    return base.endswith(KEY_NAME_SUFFIXES) or "licence-key" in base or "licence_key" in base


def test_no_tracked_file_is_a_private_key() -> None:
    """كل ملف متتبَّع: محتواه مش محتوى مفتاح خاص، واسمه مش اسم مفتاح."""
    offenders = [name for name in _tracked() if looks_private(name, (REPO / name).read_bytes())]
    assert offenders == [], f"ملفات مفاتيح متتبَّعة: {offenders}"


def test_the_public_key_is_still_shipped() -> None:
    """الضابط المقابل: المفتاح العام لازم يفضل متتبَّع — الحارس مش بيمنع البناء."""
    name = "src/omni/commercial/trusted_keys/omni-licence-2026.pub"
    assert name in _tracked()
    assert not looks_private(name, (REPO / name).read_bytes())


def test_a_private_key_shaped_file_is_caught() -> None:
    """الضابط السالب: ملف بشكل مفتاح خاص لازم يتلقط، وإلا الحارس مش بيمنع حاجة."""
    pem = b"-----BEGIN PRIVATE KEY-----\nAAAA\n-----END PRIVATE KEY-----\n"
    assert looks_private("docs/leak.txt", pem)
    assert looks_private("keys/signing.key", b"{}")
    assert looks_private("omni-licence-key-2026.txt", b"{}")


def test_gitignore_keeps_key_files_out() -> None:
    """`git check-ignore` (مش قراية نص) بيتأكد إن المسارات دي بتتجاهَل فعلًا."""
    for path in ("secrets/omni-licence-key.txt", "keys/signing.key", "certs/omni.pem", "a/b/t.p12"):
        result = subprocess.run(  # noqa: S603 - git المحلي بأمر ثابت
            ["git", "-C", str(REPO), "check-ignore", path],  # noqa: S607 - git على PATH
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, f"{path} مش متجاهَل"


def test_the_key_script_refuses_a_path_inside_the_tree() -> None:
    """`new_licence_key.py` لسه بيرفض توليد مفتاح خاص جوه الشجرة."""
    sys.path.insert(0, str(REPO / "scripts"))
    try:
        import new_licence_key  # noqa: PLC0415 - محتاج مسار scripts
    finally:
        sys.path.pop(0)
    inside = REPO / "private-guard-test.key"
    with pytest.raises(SystemExit, match="جوه الشجرة"):
        new_licence_key.generate(key_id="guard-test", private_out=inside)
    assert not inside.exists(), "المفتاح اتكتب فعلًا جوه الشجرة"
