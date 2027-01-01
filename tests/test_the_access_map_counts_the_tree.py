"""خريطة الوصول في `docs/access-map.md` بتقول أرقام الشجرة الحالية.

DF-169 (١٢ ديسمبر ٢٠٢٦): الملف كان بيقول ٣٩٣ موديول / ٣١٠ موصول / ٨٣ غير موصول،
والأداة نفسها على الشجرة بتطلع أرقام تانية. الخريطة دي القارئ بيبني عليها قرار
«إيه اللي شغال»، فمينفعش تفضل أرقام يوم ما اتكتبت.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_the_access_map_matches_the_tree() -> None:
    done = subprocess.run(  # noqa: S603 - our own script, our own interpreter
        [sys.executable, str(ROOT / "scripts" / "access_map.py"), "--root", ".", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 0, done.stdout + done.stderr
