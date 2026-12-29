"""العيّنة الكبيرة (١٠ ملايين صف) ليها مولّد في الشجرة (فجوة تغطية ٤-ب).

أربع تستات بتقيس الـvirtualization وزمن التحديث على `/tmp/viz-10m.parquet`،
والملف مش في الشجرة — فالحارس بيتخطى في كل رن. الحارس هنا على **المولّد**:
الشكل اللي التستات بتتوقعه، والبذرة اللي بتخلي القياس قابل للتكرار.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import make_viz_fixture as fixture  # noqa: E402


def test_the_fixture_has_the_columns_the_guards_read(tmp_path: Path) -> None:
    """نفس أعمدة التستات: x · y · v · region."""
    path = fixture.write(tmp_path / "small.parquet", 200)
    import polars as pl

    frame = pl.read_parquet(path)
    assert frame.columns == ["x", "y", "v", "region"]
    assert frame.height == 200
    assert frame["region"].min() >= 0
    assert frame["region"].max() < fixture.REGIONS


def test_the_same_seed_builds_the_same_rows() -> None:
    """البذرة ثابتة: نفس المدخلات بتدي نفس الأرقام، فالقياس بيتكرر."""
    first = fixture.frame(50)
    second = fixture.frame(50)
    assert first.equals(second)


def test_the_default_size_is_the_one_the_guards_expect() -> None:
    """الافتراضي ١٠ ملايين صف، و`test_ui_grid` بيفترض الرقم ده بالحرف."""
    assert fixture.ROWS == 10_000_000
    assert fixture.REGIONS == 4
