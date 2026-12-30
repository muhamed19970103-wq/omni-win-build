"""السهم اللي بيتكتب على الكانفس بيشاور في اتجاه القراءة (DF-37).

`tests/test_viz_arrow_direction.py` بيقيس الدالة (`shape`) والنصوص في الكود.
اللي ما كانش متقاس هو **اللي بيوصل للكانفس فعلًا**: تسمية عربية فيها سهم في
رسمة حقيقية. الحارس ده بيرسم شجرة ومخطط شمسي وبيقرا النص اللي اترسم.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import matplotlib
import matplotlib.axes
import pytest

matplotlib.use("Agg")

from omni.viz.models import Channel, ChartSpec, DataRef, FieldRef, MarkType
from omni.viz.render import render

ROWS = [
    {"الخدمة": "الإيرادات→الخدمات", "المبلغ": 100.0},
    {"الخدمة": "الإيرادات→الدعم", "المبلغ": 60.0},
    {"الخدمة": "المصروفات→الرواتب", "المبلغ": 40.0},
]


@pytest.fixture()
def drawn(monkeypatch) -> list[str]:
    """كل نص اترسم على أي محور أثناء التست."""
    seen: list[str] = []
    original = matplotlib.axes.Axes.text

    def spy(self, x, y, s, *args, **kwargs):  # type: ignore[no-untyped-def]
        seen.append(str(s))
        return original(self, x, y, s, *args, **kwargs)

    monkeypatch.setattr(matplotlib.axes.Axes, "text", spy)
    return seen


@pytest.mark.parametrize("mark", [MarkType.TREEMAP, MarkType.SUNBURST], ids=lambda m: m.value)
def test_an_arabic_hierarchy_label_is_drawn_with_the_forward_arrow(
    mark: MarkType, drawn: list[str], tmp_path: Path
) -> None:
    """«الإيرادات→الخدمات» بتترسم «الإيرادات←الخدمات»: السهم بيقدّم مش بيرجّع."""
    spec = ChartSpec(
        chart_id=f"df37-{mark.value}",
        title_ar="الإيرادات",
        title_en="revenue",
        mark=mark,
        data=DataRef(
            dataset_id="ds-df37",
            dataset_hash="0" * 64,
            row_count=len(ROWS),
            columns=["الخدمة", "المبلغ"],
        ),
        encoding={
            Channel.COLOR: FieldRef(field="الخدمة", dtype="text"),
            Channel.SIZE: FieldRef(field="المبلغ", dtype="money"),
        },
        created_at=datetime(2026, 12, 30, tzinfo=UTC),
        provenance_node_id="ds-df37",
    )
    render(spec, ROWS, tmp_path / f"df37-{mark.value}.png", strict=False)

    with_arrow = [text for text in drawn if "\u2192" in text or "\u2190" in text]
    assert with_arrow, "التسمية اللي فيها سهم ما اترسمتش أصلًا"
    assert not [text for text in with_arrow if "\u2192" in text], with_arrow
    assert all("\u2190" in text for text in with_arrow), with_arrow
