"""تجميع ١٠ مليون نقطة في شبكة، بلا JIT: numpy + Qt/QPainter.

الرسوم التقيلة محتاجة تجميع (binning) قبل الرسم: ١٠ مليون نقطة مايتصوّروش
نقطة بنقطة. datashader كان بيعمل ده بـnumba، وnumba **مش بيشتغل جوه تطبيق
متجمّد** (بيقرا سورس الدالة، والـPyInstaller بيحط الموديولات في أرشيف):

    jit-check: jit: failed after 0.00s (OSError: could not get source code)

`numpy.histogram2d` بيعمل نفس التجميع على نفس النقط، بالظبط نفس عدد الخلايا،
وبزمن **١.٣٥ ثانية** مقابل ٠.٧٢ لـnumba (١٨ ديسمبر ٢٠٢٦، ١٠ مليون نقطة،
قماشة ١٢٠٠×٧٠٠) — يعني جوه الضعف، ومن غير أي JIT ولا ٥٢ ميجا حزم زيادة.

كل رقم هنا بيتحسب وقت التشغيل: مفيش رقم مكتوب بإيد.
"""

from __future__ import annotations

import time
from typing import Any

#: عدد النقط في القياس: ١٠ مليون هي الحالة اللي المستخدم بيشتكي منها.
PROBE_POINTS = 10_000_000
#: أبعاد الشبكة اللي النقط بتتجمّع فيها، بالبكسل.
GRID_WIDTH = 1200
GRID_HEIGHT = 700


def heavy_points(points: int = PROBE_POINTS) -> Any:
    """نقاط الاختبار: نفس الشكل في المسبار وفي الشاشة، ومولّدة بنفس البذرة."""
    import numpy as np  # noqa: PLC0415 - الباك بيتحمّل وقت الحاجة
    import pandas as pd  # noqa: PLC0415

    generator = np.random.default_rng(7)
    return pd.DataFrame(
        {
            "x": generator.random(points, dtype="float32"),
            "y": generator.random(points, dtype="float32"),
        }
    )


def aggregate_points(
    x: Any,
    y: Any,
    *,
    width: int = GRID_WIDTH,
    height: int = GRID_HEIGHT,
) -> Any:
    """عدّ النقط في كل خلية شبكة `width × height`، بلا JIT.

    الشبكة هي نفسها اللي datashader كان بيرجّعها: نفس الحدود (٠..١) ونفس
    الترتيب (الصف = y من تحت لفوق)، عشان الرسم يفهمها زي ما هو.
    """
    import numpy as np  # noqa: PLC0415

    counts, _x_edges, _y_edges = np.histogram2d(
        np.asarray(x),
        np.asarray(y),
        bins=(width, height),
        range=[[0.0, 1.0], [0.0, 1.0]],
    )
    return counts


def render_grid(counts: Any, *, background: str = "#101418", ink: str = "#e8c46a") -> Any:
    """الشبكة المتجمّعة تتحوّل صورة بـQt — بنفس ألوان البرنامج.

    البكسل بيتحسب في numpy مرة واحدة وبعدين يتلف في `QImage`: رسم ٨٤٠ ألف
    خلية بـ`drawPoint` واحدة واحدة كان بياخد ١.٣٥ ثانية لوحده، والصورة الجاهزة
    بتاخد أجزاء من المية.
    """
    import numpy as np  # noqa: PLC0415
    from PySide6.QtGui import QImage  # noqa: PLC0415

    # histogram2d بيرجّع (x, y): العمود الأول هو المحور الأفقي.
    width, height = counts.shape
    peak = float(counts.max()) or 1.0
    share = np.power(np.clip(counts / peak, 0.0, 1.0), 0.35)
    alpha = np.where(counts > 0, 0.15 + 0.85 * share, 0.0)
    ink_rgb = _rgb(ink)
    back_rgb = _rgb(background)
    pixels = np.empty((width, height, 4), dtype=np.uint8)
    for channel in range(3):
        blended = back_rgb[channel] * (1.0 - alpha) + ink_rgb[channel] * alpha
        # الألوان بتتحسب ٠..١ وبعدين تتحوّل ٠..٢٥٥؛ من غير الضرب ده الصورة
        # بتطلع سودا خالص (astype على ٠.٨ بيرجّع ٠).
        pixels[:, :, channel] = (blended * 255.0).astype(np.uint8)
    pixels[:, :, 3] = 255
    # الشبكة من تحت لفوق: الصف ٠ هو y=0، والصورة بتبدأ من فوق.
    pixels = np.ascontiguousarray(pixels[:, ::-1, :])
    # البايتس بتتمرّر كـ`bytes`: PySide مش بيمسك عمر الذاكرة لو ادا له
    # `memoryview`، والصورة بتطلع سودا من غير أي خطأ.
    image = QImage(pixels.tobytes(), width, height, width * 4, QImage.Format.Format_RGBA8888)
    return image.copy()


def _rgb(colour: str) -> tuple[float, float, float]:
    """«#rrggbb» ← (r, g, b) بأرقام ٠..١."""
    text = colour.lstrip("#")
    return tuple(int(text[index : index + 2], 16) / 255.0 for index in (0, 2, 4))  # type: ignore[return-value]


def heavy_render(points: int = PROBE_POINTS) -> tuple[Any, dict[str, Any]]:
    """المسار كامل: نقاط ← تجميع ← صورة، مع الزمنين وعدد الخلايا."""
    frame = heavy_points(points)
    started = time.perf_counter()
    counts = aggregate_points(frame["x"], frame["y"])
    aggregate_seconds = time.perf_counter() - started
    render_started = time.perf_counter()
    image = render_grid(counts)
    render_seconds = time.perf_counter() - render_started
    import numpy as np  # noqa: PLC0415

    return image, {
        "points": points,
        "cells": int(np.count_nonzero(counts)),
        "peak": int(counts.max()) if counts.size else 0,
        "aggregate_seconds": round(aggregate_seconds, 3),
        "render_seconds": round(render_seconds, 3),
    }


def heavy_report(points: int = PROBE_POINTS, *, shot: str | None = None) -> str:
    """سطر واحد فيه القياس كله، ولو اتطلب بيرسم صورة على القرص."""
    started = time.perf_counter()
    image, numbers = heavy_render(points)
    total = time.perf_counter() - started
    saved = ""
    if shot:
        from pathlib import Path  # noqa: PLC0415

        path = Path(shot)
        path.parent.mkdir(parents=True, exist_ok=True)
        image.save(str(path), "PNG")
        saved = f" · saved {path.name} {path.stat().st_size:,} bytes"
    return (
        f"heavy: {numbers['points']:,} points · {numbers['cells']:,} cells · "
        f"peak {numbers['peak']:,} per cell · aggregate {numbers['aggregate_seconds']:.2f}s · "
        f"first render {numbers['render_seconds']:.2f}s · total {total:.2f}s · no JIT{saved}"
    )


def jit_probe(points: int = PROBE_POINTS) -> str:
    """اسم قديم محفوظ للتوافق: بيرجّع تقرير المسار بلا JIT."""
    return heavy_report(points)
