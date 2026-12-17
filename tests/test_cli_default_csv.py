"""ملف `omni demo` التجريبي بيتلاقى من أي مجلد — ومن جوه الحزمة وقت التسطيب.

كان `Path("examples/sales.csv")` نسبةً لمجلد التشغيل، فالأمر كان بيفشل في أي
مجلد تاني، والملف مش بيتسطّب مع البرنامج أصلًا.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from omni.cli.main import default_csv

REPO = Path(__file__).resolve().parents[1]


def test_the_demo_csv_is_found_from_another_directory(tmp_path) -> None:
    """من مجلد تاني خالص، الملف بيتلاقى وبيتقري."""
    previous = Path.cwd()
    os.chdir(tmp_path)
    try:
        found = default_csv()
    finally:
        os.chdir(previous)
    assert found.is_file()
    assert found.name == "sales.csv"
    assert found.read_text(encoding="utf-8").strip()


def test_the_wheel_ships_the_demo_csv_inside_the_package() -> None:
    """الحزمة بتحط الملف جوه `omni/data`، وإلا التسطيب يطلع بلا بيانات تجريبية."""
    text = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    found = re.search(r"force-include\s*=\s*\{(.*?)\}", text, re.DOTALL)
    assert found is not None, "pyproject no longer has a force-include block"
    assert "examples/sales.csv" in found.group(1)
    assert "omni/data/sales.csv" in found.group(1)
