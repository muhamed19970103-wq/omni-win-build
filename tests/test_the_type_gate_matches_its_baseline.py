"""بوابة الأنواع (mypy) لازم تعدّي على البازلاين المسجّل.

`scripts/check_mypy_baseline.py` بيرجع 1 على أي دين جديد فوق
`docs/mypy-baseline.json`. الشجرة النهاردة فيها **٤٧ خطأ في ١٩ ملف** والبازلاين
**٤٤ في ١٦**، والزيادة في شاشات الشل (`controller.py` · `home.py` ·
`notifications.py`) وآخر تعديل فيهم كان 0.1.45. البند مسجّل DF-319، وده التست
اللي بيفتح عليه — **xfail لحد ما الدين ينزل للبازلاين**.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]


@pytest.mark.xfail(reason="DF-319: ٤٧ خطأ في ١٩ ملف والبازلاين ٤٤ في ١٦", strict=False)
def test_the_type_gate_passes_against_its_recorded_baseline() -> None:
    finished = subprocess.run(  # noqa: S603 - our own script, our own interpreter
        [sys.executable, str(REPO / "scripts" / "check_mypy_baseline.py")],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=600,
        check=False,
    )
    assert finished.returncode == 0, finished.stdout + finished.stderr
