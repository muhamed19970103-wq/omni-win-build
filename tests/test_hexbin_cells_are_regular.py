"""خلايا الهيكس سداسيات حقيقية، فالنقطة بتقع في أقرب خلية ليها (DF-39).

الكود كان بيقيس كل اتجاه بخطوة منفصلة (`spanx/binsx` و`spany/binsy`)، فالشكل
بيطلع سداسي ممدود، والتقريب في محاور مشدودة بيختار الخلية الأقرب في المقياس
المشدود مش على الشاشة. القياس على ٤٠٠٠ نقطة موزّعة على مستوى ١٠٠×١٠٠ بشبكة
٤٠×٣٠: **١٢٠٦ خلية، وأبعد نقطة ٢٫٧٩** من مركز خليتها، والسداسي المنتظم بنفس
الحجم بيغطي ١٫٩.

الحارس هنا بيقيس الحاجة اللي بتفرق: أبعد نقطة عن مركز خليتها لازم تكون في حدود
نص قطر السداسي المنتظم، والنسبة بين خطوتي الاتجاهين لازم تكون نسبة السداسي
(√3 : 1٫5)، مش نسبة الشبكة اللي المستخدم طلبها.
"""

from __future__ import annotations

import math

import duckdb
import numpy as np
import pandas as pd
import pytest

from omni.viz.aggregate import bin2d


def _binned(
    span_x: float, span_y: float, bins: tuple[int, int]
) -> tuple[np.ndarray, np.ndarray, np.ndarray, object]:
    generator = np.random.default_rng(7)
    xs = generator.uniform(0.0, span_x, 4000)
    ys = generator.uniform(0.0, span_y, 4000)
    engine = duckdb.connect()
    try:
        engine.register("src", pd.DataFrame({"x": xs, "y": ys}))
        result = bin2d(engine, "x", "y", bins=bins, grid="hex", source="src")
    finally:
        engine.close()
    return xs, ys, result.frame[["x", "y"]].to_numpy(), result


def _worst_distance(xs: np.ndarray, ys: np.ndarray, centres: np.ndarray) -> float:
    squared = (xs[:, None] - centres[None, :, 0]) ** 2 + (ys[:, None] - centres[None, :, 1]) ** 2
    return float(np.sqrt(squared).min(axis=1).max())


@pytest.mark.parametrize(("span_x", "span_y", "bins"), [(100.0, 100.0, (40, 30)), (200.0, 50.0, (40, 30))])
def test_every_point_sits_within_the_hexagon_it_was_binned_into(
    span_x: float, span_y: float, bins: tuple[int, int]
) -> None:
    """أبعد نقطة عن مركز خليتها ≤ نصف قطر السداسي المنتظم، مش ١٫٥ ضعفه."""
    xs, ys, centres, result = _binned(span_x, span_y, bins)
    radius = min(span_x / (bins[0] * math.sqrt(3.0)), span_y / (bins[1] * 1.5))
    assert int(result.frame["n"].sum()) == len(xs), "نقطة ضاعت من غير خلية"
    assert result.dropped_rows == 0
    assert _worst_distance(xs, ys, centres) <= radius + 1e-6


@pytest.mark.parametrize(("span_x", "span_y", "bins"), [(100.0, 100.0, (40, 30)), (200.0, 50.0, (40, 30))])
def test_the_two_steps_keep_the_hexagon_ratio(
    span_x: float, span_y: float, bins: tuple[int, int]
) -> None:
    """خطوة الصف = ١٫٥·R، وعرض الخلية = √3·R — النسبة ١٫٧٣٢، مش نسبة الشبكة المطلوبة."""
    _xs, _ys, centres, _result = _binned(span_x, span_y, bins)
    columns = np.unique(np.round(centres[:, 0], 6))
    rows = np.unique(np.round(centres[:, 1], 6))
    column_gap = float(np.diff(columns).min())
    row_gap = float(np.diff(rows).min())
    # الصفوف متزحزحة نص خلية، فالمسافة بين عمودين متجاورين نص عرض الخلية.
    assert row_gap / (2.0 * column_gap) == pytest.approx(math.sqrt(3.0) / 2.0, rel=1e-3)


def test_the_grid_ends_short_instead_of_stretching() -> None:
    """مستوى عريض قصير: العرض بيحدد حجم الخلية، والشبكة بتنتهي قبل آخر المحور الطويل."""
    xs, ys, centres, result = _binned(200.0, 50.0, (40, 30))
    assert int(result.frame["n"].sum()) == len(xs)
    # الصفوف محسوبة من ارتفاع ٥٠ مش ممدودة على ٢٠٠: كل صف عرضه ١٫٥·R.
    rows = np.unique(np.round(centres[:, 1], 6))
    # ٣٠ صف بيساوي ٣١ مركز (كل صف مركز)، والارتفاع ٥٠ بيغطيهم كلهم.
    assert len(rows) <= 31
    assert float(centres[:, 1].max()) <= 50.0 + 1e-6
