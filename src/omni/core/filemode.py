"""قفل ملف على حساب المستخدم الحالي، بالوسيلة اللي كل منصة بتفهمها فعلًا.

`chmod 0o600` مش بيمنع حد على ويندوز: NTFS مش بيقرا بتات POSIX، فكل ملف بيرجّع
`0o666` والملف بيفضل مقروء لكل المستخدمين على الجهاز. الحماية الحقيقية هناك
ACL، وده اللي بيتكتب هنا: الملف بيتقفل على الحساب الحالي، والوراثة بتتشال عشان
ميرجعش ياخد صلاحيات المجلد اللي حواليه.

على POSIX مفيش أغلب من بتات الصلاحيات، فالـ`0o600` هو الإجابة الصح.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import Final

#: ويندوز بيشتغل بالـACL؛ باقي المنصات ببتات الصلاحيات.
WINDOWS: Final[bool] = sys.platform == "win32"
#: الوضع اللي بيسيب الملف لصاحبه بس على POSIX.
OWNER_ONLY_MODE: Final[int] = 0o600
#: أقصى وقت لـ`icacls`: أداة نظام محلية، لو علّقت ففيه حاجة غلط.
ICACLS_TIMEOUT_S: Final[float] = 30.0


def current_account() -> str | None:
    r"""اسم حساب ويندوز اللي البرنامج شغال عليه (`DOMAIN\user`)، أو `None`."""
    if not WINDOWS:
        return None
    user = os.environ.get("USERNAME", "").strip()
    if not user:
        return None
    domain = os.environ.get("USERDOMAIN", "").strip()
    return f"{domain}\\{user}" if domain else user


def restrict_to_current_user(path: Path) -> str:
    """يقفل الملف على الحساب الحالي ويرجّع اسم الوسيلة اللي استخدمت.

    بيرمي `OSError` لو القفل فشل: مفتاح مقروء لكل المستخدمين أسوأ من فشل ظاهر.
    """
    if not WINDOWS:
        path.chmod(OWNER_ONLY_MODE)
        return "posix-mode"
    account = current_account()
    if account is None:
        raise OSError("could not name the current Windows account to lock the file to")
    finished = subprocess.run(  # noqa: S603 - a fixed system tool, one path argument
        [  # noqa: S607 - icacls is a system tool, found on PATH by name
            "icacls",
            str(path),
            "/inheritance:r",
            "/grant:r",
            f"{account}:(F)",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=ICACLS_TIMEOUT_S,
        check=False,
    )
    if finished.returncode != 0:
        detail = (finished.stdout + finished.stderr).strip().replace("\n", " ")
        raise OSError(
            f"icacls could not lock {path.name} to {account}: "
            f"exit {finished.returncode}: {detail[:200]}"
        )
    return "windows-acl"


__all__ = [
    "ICACLS_TIMEOUT_S",
    "OWNER_ONLY_MODE",
    "WINDOWS",
    "current_account",
    "restrict_to_current_user",
]
