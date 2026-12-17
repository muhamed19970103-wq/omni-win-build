"""خريطة المشروع: كل رقم فيها متحسب من الشجرة، والوصل بيتقاس بالاستيراد مش بالاسم."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("project_map", REPO / "scripts" / "project_map.py")
assert SPEC is not None
assert SPEC.loader is not None
MAP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MAP)


def test_the_map_names_the_head_it_was_built_on() -> None:
    """الرأس اللي في الخريطة هو رأس الشجرة فعلًا."""
    head = MAP._git("rev-parse", "--short", "HEAD")
    assert f"`{head}`" in MAP.build()


def test_the_package_count_matches_the_tree() -> None:
    """عدد الباكّات وملفاتها زي الشجرة، مش رقم مكتوب."""
    names = MAP.packages()
    assert names
    text = MAP.build()
    assert f"{sum(MAP.files_in(name) for name in names)} في {len(names)} باك" in text


def test_a_pack_that_is_only_a_status_card_is_not_wired() -> None:
    """`omni.batch` و`omni.notebook` كروت حالة بس — لازم يطلعوا «لأ»."""
    assert MAP.wired("batch") is False
    assert MAP.wired("notebook") is False
    assert MAP.wired("service") is False


def test_a_pack_with_a_working_engine_is_wired() -> None:
    """الباكّات اللي ليها محرك شغال أو استيراد من الواجهة بتطلع «أيوه»."""
    for name in ("bank", "datasci", "business", "security"):
        assert MAP.wired(name) is True, name


def test_the_open_defect_count_matches_the_register() -> None:
    """عدد العيوب المفتوحة في الخريطة = اللي في `OPEN-DEFECTS.md`."""
    opened, with_test = MAP.open_defects()
    assert opened > 0
    assert 0 <= with_test <= opened
    assert f"العيوب المفتوحة: {opened}" in MAP.build()


def test_writing_the_map_makes_a_file(tmp_path) -> None:
    """`--out` بيكتب ملف فيه نفس النص."""
    target = tmp_path / "خريطة.md"
    assert MAP.main(["--out", str(target)]) == 0
    assert target.is_file()
    assert target.read_text(encoding="utf-8").startswith("# خريطة المشروع")
