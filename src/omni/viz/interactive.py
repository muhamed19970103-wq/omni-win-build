"""Interactive figures, drawn with Plotly on top of the aggregation this tree has.

قرار 15 ديسمبر 2026: **Plotly يدخل، وDatashader يخرج.** التخفيض مش مكتبة جديدة —
`aggregate.downsample_series` (LTTB) هو اللي بيقلّل النقط قبل الرسم، وPlotly بيرسم
بالـWebGL (`Scattergl`). المتقاس إن مليون نقطة بتتقلل لـ٢٠٬٠٠٠ قبل ما توصل للرسم
(`tests/test_viz_interactive.py`) — يعني اللي بيوصل للمتصفح عشرين ألف نقطة، مش مليون.
أي رسم هنا بيقول بالتخفيض اللي حصل، عشان القارئ مايفتكرش إنه شايف كل نقطة.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from omni.viz.aggregate import downsample_series
from omni.viz.models import Downsampling

if TYPE_CHECKING:  # pragma: no cover - الأنواع بس
    import plotly.graph_objects as go

#: الـextra اللي بيجيب Plotly. المكتبة **مش** في بناء ويندوز (قرار ١٥ ديسمبر
#: ٢٠٢٦): الرسم التفاعلي مش موصّل بشاشة، فمفيش سبب ندفع ٣٨٫٦ ميجا في حجم النسخة.
PLOTLY_EXTRA = "viz-interactive"


def _graph_objects() -> Any:
    """موديول Plotly، أو ImportError بيقول اسم الـextra اللي بيجيبه."""
    try:
        import plotly.graph_objects as go  # noqa: PLC0415 - الاستيراد مؤجّل عن قصد
    except ImportError as error:  # الباكدج مش منصّب: ده مسار متوقع، مش عطل
        raise ImportError(
            f"الرسم التفاعلي محتاج plotly: نصّب `pip install -e .[{PLOTLY_EXTRA}]`"
        ) from error
    return go


#: سقف النقط اللي بتوصل للرسم. فوقه LTTB بيقلّل، والرسم بيقول إنه قلّل.
DEFAULT_TARGET_POINTS = 20_000


@dataclass(frozen=True)
class InteractiveFigure:
    """شكل تفاعلي جاهز للعرض، ومعه بيان التخفيض اللي حصل."""

    figure: go.Figure
    downsampling: Downsampling

    def to_json(self) -> dict[str, Any]:
        """الـJSON اللي بيتسلّم لعارض الويب."""
        return cast("dict[str, Any]", self.figure.to_plotly_json())


def line_figure(
    x: Sequence[float],
    y: Sequence[float],
    *,
    target: int = DEFAULT_TARGET_POINTS,
    title: str = "",
    x_title: str = "",
    y_title: str = "",
) -> InteractiveFigure:
    """رسم خط تفاعلي لسلسلة، بعد تخفيض LTTB لو كانت أطول من ``target``.

    ``Scattergl`` مش اختيار تجميلي: هو مسار WebGL في Plotly، والمسار العادي
    (SVG) بيموت على عشرات الآلاف من النقط.
    """
    go = _graph_objects()
    xs, ys, downsampling = downsample_series(x, y, target)
    figure = go.Figure(
        go.Scattergl(
            x=xs.tolist(),
            y=ys.tolist(),
            mode="lines",
            name=title or "series",
        )
    )
    figure.update_layout(
        title=title or None,
        xaxis_title=x_title or None,
        yaxis_title=y_title or None,
        margin={"l": 48, "r": 16, "t": 40 if title else 16, "b": 40},
        template="plotly_white",
    )
    if downsampling.source_points > downsampling.target_points:
        figure.update_layout(
            annotations=[
                {
                    "text": (
                        f"معروض {downsampling.target_points:,} من "
                        f"{downsampling.source_points:,} نقطة ({downsampling.method.upper()})"
                    ),
                    "xref": "paper",
                    "yref": "paper",
                    "x": 0,
                    "y": 1.02,
                    "showarrow": False,
                    "font": {"size": 11},
                }
            ]
        )
    return InteractiveFigure(figure=figure, downsampling=downsampling)
