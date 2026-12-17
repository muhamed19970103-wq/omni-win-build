"""DF-104: `psutil` اعتمادية معلنة، وحماية الذاكرة بتقرا الذاكرة فعلًا.

القياس اللي سجّل العيب: `import psutil` كان جوه `try` في `storage/budget.py` ومش موجود
في `pyproject.toml` ولا في `packaging/requirements-win-build.txt`. البديل `/proc/self/statm`
مش موجود على ويندوز، فـ`rss_probe()` بترجّع **0**، و`level()` بتعتبر 0 = `ok` — يعني
الميزة اللي بتتبيع (ملفات ضخمة على لابتوب عادي) مش شغالة على جهاز محمد.
"""

from __future__ import annotations

import re
from pathlib import Path

import psutil
import pytest

from omni.storage.budget import MemoryBudgetManager, rss_probe

ROOT = Path(__file__).resolve().parents[1]


def test_psutil_is_a_declared_dependency() -> None:
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    dependencies = re.search(r"^dependencies = \[(.*?)^\]", pyproject, re.S | re.M)
    assert dependencies is not None
    assert re.search(r'"psutil[><=]', dependencies.group(1)), "psutil مش في dependencies"


def test_the_windows_build_set_pins_it() -> None:
    pins = (ROOT / "packaging" / "requirements-win-build.txt").read_text(encoding="utf-8")
    assert re.search(r"^psutil==", pins, re.M), "psutil مش في حزمة بناء ويندوز"


def test_the_probe_reads_real_memory() -> None:
    """القراءة بترجّع رقم حقيقي، مش صفر."""
    assert psutil.__version__
    reading = rss_probe()
    assert reading > 0, "القراءة رجعت صفر — يعني الحماية مش حاسة بحاجة"


def test_the_level_follows_the_reading(monkeypatch: pytest.MonkeyPatch) -> None:
    """مستوى الضغط بيتحرك مع القراءة، مش ثابت على `ok`."""
    manager = MemoryBudgetManager(limit_bytes=100 * 1024 * 1024, probe=lambda: 95 * 1024 * 1024)
    assert manager.level() == "hard"
    calm = MemoryBudgetManager(limit_bytes=100 * 1024 * 1024, probe=lambda: 1024 * 1024)
    assert calm.level() == "ok"
