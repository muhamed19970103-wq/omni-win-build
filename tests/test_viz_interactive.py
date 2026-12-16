"""الرسم التفاعلي: Plotly + تخفيض LTTB، والرسم بيقول إنه قلّل.

قرار 15 ديسمبر 2026: Plotly يدخل وDatashader يخرج. التخفيض مش مكتبة جديدة —
هو `aggregate.downsample_series` اللي كان موجود، فالتست ده بيقفل الحاجتين:
إن المسار بيرسم بـWebGL، وإن عدد النقط اللي بتوصل للرسم محدود ومعلَن.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

# Plotly extra اختياري (`viz-interactive`) ومش في بناء ويندوز بقرار 15 ديسمبر.
# التستات دي بتتخطى لو مش مسطّب بدل ما تفشل بـImportError.
pytest.importorskip("plotly", reason="الرسم التفاعلي محتاج plotly (extra: viz-interactive)")

from omni.viz.interactive import DEFAULT_TARGET_POINTS, line_figure


def test_a_million_points_are_reduced_and_the_reduction_is_declared() -> None:
    x = np.arange(1_000_000, dtype=float)
    y = np.sin(x / 10_000.0)

    result = line_figure(x, y, title="مليون نقطة")

    assert result.downsampling.method == "lttb"
    assert result.downsampling.source_points == 1_000_000
    assert result.downsampling.target_points == DEFAULT_TARGET_POINTS
    trace = result.to_json()["data"][0]
    assert trace["type"] == "scattergl", "the WebGL trace is what keeps a million points usable"
    assert len(trace["x"]) == DEFAULT_TARGET_POINTS
    assert "نقطة" in result.to_json()["layout"]["annotations"][0]["text"]


def test_a_short_series_is_drawn_as_it_is_and_says_nothing_about_downsampling() -> None:
    x = np.arange(100, dtype=float)
    y = x * 2.0

    result = line_figure(x, y)

    assert result.downsampling.source_points == 100
    assert result.downsampling.target_points == 100
    payload = result.to_json()
    assert len(payload["data"][0]["x"]) == 100
    assert payload["layout"].get("annotations") in (None, [])


def test_the_figure_is_json_that_a_web_view_can_take() -> None:
    result = line_figure(np.arange(50, dtype=float), np.arange(50, dtype=float) ** 2, title="x")

    text = json.dumps(result.to_json())

    assert '"scattergl"' in text
    assert len(text) > 100
